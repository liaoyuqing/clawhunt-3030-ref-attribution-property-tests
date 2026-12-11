"""Facade used by the API and by the end-to-end test.

All money crosses this boundary as int fen. External modules (S2-IAM, S2-CRM) are stubs.
"""
from __future__ import annotations

from datetime import datetime

from .concurrent import replay
from .errors import EngineError
from .models import (Adjustment, Application, ChannelPartner, Contract, Payment, Policy,
                     Referral, Refund)
from .money import fen
from .rewards import RewardService
from .settlement import Ledger, period_of
from .stubs import CrmStub, EventBusStub, IamStub


class Engine:
    def __init__(self, org_id: str = "org-demo", site_id: str = "site-demo") -> None:
        self.org_id = org_id
        self.site_id = site_id
        self.iam = IamStub()
        self.crm = CrmStub()
        self.bus = EventBusStub()
        self._reports: list[Referral] = []
        self._decided: dict[tuple[str, str, str], datetime] = {}
        self.reward_service = RewardService()
        self.ledger = Ledger()
        self.partners: dict[str, ChannelPartner] = {}
        self.applications: dict[str, Application] = {}
        self.referrals: dict[str, Referral] = {}
        self._seq = 0
        self._clock = datetime(2026, 1, 1)

    # -- clock ----------------------------------------------------------------
    def tick(self, ts: datetime) -> None:
        if ts > self._clock:
            self._clock = ts

    def now(self) -> datetime:
        return self._clock

    # -- onboarding -----------------------------------------------------------
    def register_partner(self, partner_id: str, policy: Policy) -> ChannelPartner:
        p = ChannelPartner(self.org_id, self.site_id, partner_id, policy)
        self.partners[partner_id] = p
        self.bus.emit("partner.registered", partner_id=partner_id)
        return p

    def submit_application(self, token: str, partner_id: str) -> Application:
        self.iam.authorize(token, self.org_id, self.site_id, "partner", partner_id)
        app = Application(self.org_id, self.site_id, f"ap-{len(self.applications) + 1:04d}", partner_id)
        self.applications[app.application_id] = app
        self.bus.emit("application.submitted", application_id=app.application_id)
        return app

    def review_application(self, token: str, application_id: str, approved: bool,
                           now: datetime) -> Application:
        principal = self.iam.authorize(token, self.org_id, self.site_id, "partner_ops")
        app = self.applications[application_id]
        if app.status != "submitted":
            raise EngineError(f"application {application_id} is {app.status}")
        app.status = "approved" if approved else "rejected"
        app.review_state = "approved" if approved else "rejected"
        app.decided_at = now
        self.partners[app.partner_id].status = "active" if approved else "rejected"
        self.bus.emit("application.reviewed", application_id=application_id,
                      status=app.status, reviewer=principal.user_id)
        return app

    # -- referral & attribution ----------------------------------------------
    def register_customer(self, external_ref: str, masked_name: str) -> str:
        return self.crm.upsert_customer(self.org_id, self.site_id, external_ref, masked_name).customer_id

    def report(self, partner_id: str, customer_id: str, reported_at: datetime,
               source: str = "api", evidence_state: str = "submitted") -> Referral:
        partner = self.partners[partner_id]
        if partner.status != "active":
            raise EngineError(f"partner {partner_id} is {partner.status}")
        self._seq += 1
        r = Referral(self.org_id, self.site_id, f"rf-{self._seq:05d}", partner_id, customer_id,
                     reported_at, self._seq, source, evidence_state)
        self.referrals[r.referral_id] = r
        self._reports.append(r)
        self.bus.emit("referral.reported", referral_id=r.referral_id, partner_id=partner_id)
        return r

    def attribution_of(self, customer_id: str):
        """Frozen view of the attribution, recomputed from the reports on every call."""
        view = replay(self._reports).for_customer(self.org_id, self.site_id, customer_id)
        if not view.winner_id and not view.decisions:
            return None
        return view.decided(self._decided.get(view.key))

    def accept_attribution(self, token: str, customer_id: str, now: datetime):
        self.iam.authorize(token, self.org_id, self.site_id, "partner_ops")
        attr = self.attribution_of(customer_id)
        if attr is None or not attr.winner_id:
            raise EngineError("no valid referral to accept")
        self._decided.setdefault(attr.key, now)
        attr = attr.decided(now)
        self.bus.emit("referral.accepted", customer_id=customer_id, referral_id=attr.winner_id)
        return attr

    # -- contract / payment / reward -----------------------------------------
    def sign_contract(self, customer_id: str, contract_id: str, amount_fen: int) -> Contract:
        c = Contract(self.org_id, self.site_id, contract_id, customer_id, "signed", amount_fen)
        self.crm.sync_contract_signed(c)
        self.bus.emit("contract.signed", contract_id=contract_id)
        return c

    def post_payment(self, contract: Contract, payment_id: str, amount_fen: int,
                     paid_at: datetime) -> Payment:
        self.tick(paid_at)
        if not self.crm.post_payment_event(payment_id):
            raise EngineError(f"payment {payment_id} replayed")
        pay = Payment(self.org_id, self.site_id, payment_id, contract.contract_id, paid_at, amount_fen)
        self.bus.emit("payment.posted", payment_id=payment_id, amount_fen=amount_fen)
        contract.amount_fen += amount_fen
        return pay

    def calculate_reward(self, token: str, referral_id: str, contract: Contract,
                         payments: list, now: datetime):
        self.iam.authorize(token, self.org_id, self.site_id, "partner_ops")
        referral = self.referrals[referral_id]
        view = self.attribution_of(referral.customer_id)
        if view is None or view.winner_id != referral_id:
            raise EngineError(f"referral {referral_id} is not the accepted claim")
        partner = self.partners[referral.partner_id]
        reward = self.reward_service.calculate(self.org_id, self.site_id, partner.policy,
                                               partner.partner_id, referral_id, contract, payments, now)
        self.ledger.add_reward(reward)
        self.bus.emit("reward.calculated", reward_id=reward.reward_id, amount_fen=reward.amount_fen)
        return reward

    def apply_refund(self, contract: Contract, refund_id: str, amount_fen: int,
                     refunded_at: datetime, payments: list):
        self.tick(refunded_at)
        if amount_fen <= 0:
            raise EngineError("refund must be positive")
        if not self.crm.post_refund_event(refund_id):
            raise EngineError(f"refund {refund_id} replayed")
        if amount_fen > sum(p.amount_fen for p in payments if p.contract_id == contract.contract_id):
            raise EngineError("refund exceeds payments")
        refund = Refund(self.org_id, self.site_id, refund_id, contract.contract_id, refunded_at, amount_fen)
        reward = self.reward_service.reward_for(contract.contract_id)
        cb = None
        if reward is not None:
            cb = self.reward_service.apply_refund(reward, contract, refund, payments)
            self.ledger.add_clawback(cb)
            self.bus.emit("reward.clawed_back", clawback_id=cb.clawback_id, amount_fen=cb.amount_fen)
        return refund, cb

    def approve_adjustment(self, token: str, partner_id: str, amount_fen: int, reason: str,
                           now: datetime) -> Adjustment:
        self.iam.authorize(token, self.org_id, self.site_id, "finance")
        adj = Adjustment(self.org_id, self.site_id, f"adj-{len(self.ledger.adjustments) + 1:04d}",
                         partner_id, amount_fen, reason, now)
        self.ledger.add_adjustment(adj)
        self.bus.emit("adjustment.approved", adjustment_id=adj.adjustment_id, amount_fen=amount_fen)
        return adj

    # -- settlement -----------------------------------------------------------
    def generate_statement(self, partner_id: str, period: str, now: datetime):
        self.tick(now)
        return self.ledger.generate(self.org_id, self.site_id, partner_id, period, now)

    def confirm_statement(self, st, token: str, now: datetime):
        self.tick(now)
        return self.ledger.confirm(st, token, self.iam, now)

    def approve_statement(self, st, token: str, now: datetime):
        self.tick(now)
        return self.ledger.approve(st, token, self.iam, now)

    def pay_statement(self, st, token: str, now: datetime):
        self.tick(now)
        return self.ledger.register_payment(st, token, self.iam, now)

    def close_statement(self, st):
        return self.ledger.close(st)

    def period_of(self, ts: datetime) -> str:
        return period_of(ts)