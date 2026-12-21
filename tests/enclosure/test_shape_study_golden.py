"""The airQ rework (docs/superpowers/specs/2026-12-20-airq-rework-design.md) must not change the mini's shape studies:
their scripts' hashes, and the values `shape_layout` reads from the retired `airq_mini` / `airq_mini_check` (its layout
sources), are pinned at the commit before the rework (49d524d); B's script at its revision 2 on the base branch (22e6e6d),
merged in, which this branch leaves as it is. A's script at its revision 1 (the mini A rework, PR #17), which the airQ
rework, merged in after it, builds identically."""
import hashlib
import json

import pytest

import airq_mini_a
import airq_mini_b
import airq_mini_b_joint
import shape_layout as SL

GOLDEN = {
    "airq_mini_a": "a62072fc56cb43851349ccd3f980c10b677ce262ae752509bc17d37085e1a3c0",     # revision 1 (PR #17)
    "airq_mini_b": "900ba6b0b853b52c15d0c27756ba5fa0b92ecac770994555bd409402434a1856",     # revision 2 (22e6e6d)
    "airq_mini_b_joint": "f2129d7c1fa85783398b8ac5eb9608ed5200e157c18a56b6c5f66d3fad41ad68",
}
GOLDEN_MINI = "7a9d340e038569f94a4078f9c4a275ea2df8a5bc2de710d280bce46bb797555e"
GOLDEN_ROTS = "90863669ad594bc4769035e1e0f3f34ff75cb3f2ba9583fc54f7da136fc09b6b"


def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


@pytest.mark.parametrize("mod", [airq_mini_a, airq_mini_b, airq_mini_b_joint], ids=lambda m: m.__name__)
def test_scripts_unchanged(mod):
    assert _hash(mod.build().to_dict()) == GOLDEN[mod.__name__]


def test_mini_layout_sources_unchanged():
    assert _hash(SL._mini()) == GOLDEN_MINI
    assert _hash(SL._mini_rots()) == GOLDEN_ROTS
