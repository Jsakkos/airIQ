"""`snapfit`'s beam arithmetic, which the mini's shape studies (`hood_base`, `shape_study`, `airq_mini_b`) still use.

The fastener-free variants it was written for (airq-snap, airq-mini-snap) were retired on 2026-12-20
(docs/superpowers/specs/2026-12-20-airq-rework-design.md); their design tests went with them.
"""
import pytest

import snapfit


def test_beam_formulas():
    assert snapfit.strain(2.0, 0.5, 10.0) == pytest.approx(1.5 * 2.0 * 0.5 / 100)
    assert snapfit.beam_k(6, 2, 10) == pytest.approx(3 * 2000 * 6 * 8 / 12 / 1000)


def test_deflection_along_a_cantilever():
    """Deflection at x from the root, per unit deflection at the load point a: the cubic up to a, then
    straight on the slope at a (a free end past its load swings further)."""
    assert snapfit.defl_ratio(10.0, 10.0) == pytest.approx(1.0)
    assert snapfit.defl_ratio(5.0, 10.0) == pytest.approx(25 * 25 / 2000)
    assert snapfit.defl_ratio(12.0, 10.0) == pytest.approx(1.3)
