"""FastAPI facade. Optional: the test suite does not need it; the worker runs a smoke script.

Integration points are named in README (S2-IAM authorize, S2-CRM sync, S2 settlement hook).
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from refattr import Engine, Policy
from refattr.errors import EngineError, UnauthorizedError

app = FastAPI(title="Member-space referral settlement", version="1.0.0")
_engines: dict[str, Engine] = {}


def engine_for(org_id: str, site_id: str) -> Engine:
    return _engines.setdefault(f"{org_id}/{site_id}", Engine(org_id, site_id))


class PolicyIn(BaseModel):
    rate_bp: int = Field(ge=0, le=5000)
    fixed: int = Field(ge=0)
    cap_fen: int = Field(ge=0)


class ReportIn(BaseModel):
    referral_id: str
    partner_id: str
    customer_id: str
    reported_at: datetime
    source: str = "api"


class ContactPreferred(BaseModel):
    rate_bp: int


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "currency": "fen", "module": "refattr"}


@app.post("/orgs/{org_id}/sites/{site_id}/partners/{partner_id}/policy")
def set_policy(org_id: str, site_id: str, partner_id: str, body: PolicyIn) -> dict:
    eng = engine_for(org_id, site_id)
    eng.register_partner(partner_id, Policy(body.rate_bp, body.fixed, body.cap_fen))
    return {"partner_id": partner_id, "rate_bp": body.rate_bp, "cap_fen": body.cap_fen}


@app.post("/orgs/{org_id}/sites/{site_id}/attribution/reports")
def report(org_id: str, site_id: str, body: ReportIn) -> dict:
    eng = engine_for(org_id, site_id)
    try:
        r = eng.report(body.partner_id, body.customer_id, body.reported_at, body.source)
    except (EngineError, UnauthorizedError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    attr = eng.attribution_of(body.customer_id)
    return {"referral_id": r.referral_id, "state": r.state,
            "winner_id": attr.winner_id if attr else None,
            "accepted_count": eng.attribution.accepted_count(org_id, site_id, body.customer_id)}


@app.get("/orgs/{org_id}/sites/{site_id}/attribution/{customer_id}")
def attribution(org_id: str, site_id: str, customer_id: str) -> dict:
    eng = engine_for(org_id, site_id)
    attr = eng.attribution_of(customer_id)
    if attr is None:
        raise HTTPException(status_code=404, detail="no referral")
    return {"customer_id": customer_id, "winner_id": attr.winner_id,
            "rejected": attr.rejected,
            "accepted_count": 1 if attr.winner_id else 0}
