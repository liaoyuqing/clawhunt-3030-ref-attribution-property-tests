"""Mutation check: the invariant assertions must bite on broken implementations.

The five functions in tests/property/assertions.py are written against
protocol.AttributionEngine, never against the SUT stub internals. This module runs the
same batch of assertions twice per mutant: first on the reference stub (must pass), then
on a mutant that breaks exactly one invariant (must raise AssertionError). If an
assertion were a tautology of the stub design, the mutant would slip through - it does
not, for any of the five.
"""
from __future__ import annotations

import pytest

from refattr.mutants import MUTANTS
from refattr.protocol import AttributionEngine
from refattr.sut import ReferenceSut
from tests.conftest import write_json
from tests.property.assertions import run_all

_RESULTS: dict[str, str] = {}


def _record(mutant_id: str, outcome: str) -> None:
    _RESULTS[mutant_id] = outcome
    write_json("mutation-report.json", {
        "description": "same five invariant assertions: pass on the reference SUT stub, "
                       "must fail on every deliberately broken mutant",
        "reference_sut": _RESULTS.get("reference_sut", "not run yet"),
        "mutants": [{"mutant": key, "outcome": value}
                    for key, value in sorted(_RESULTS.items()) if key != "reference_sut"],
    })


@pytest.mark.parametrize("mutant_id,property_id,factory", MUTANTS,
                         ids=[row[0] for row in MUTANTS])
def test_mutant_is_caught_by_the_same_assertions(mutant_id, property_id, factory):
    reference = ReferenceSut()
    run_all(reference)
    _RESULTS["reference_sut"] = "passes all five invariant assertions"

    mutant = factory()
    assert isinstance(mutant, AttributionEngine), "mutant must satisfy the same protocol"
    with pytest.raises(AssertionError) as caught:
        run_all(mutant)

    message = str(caught.value).splitlines()[0] if str(caught.value) else "assertEquals"
    _record(mutant_id, f"caught ({property_id}): {message}")
