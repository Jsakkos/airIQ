"""Model B does not change in the mini A revision (docs/superpowers/specs/2026-12-20-mini-a-revision-design.md,
"Anti-goals"): the scripts of B and its two test prints are pinned (the `test_snapfit.script_hash` pattern). A script
that hashes the same builds the same `.sc` and exports."""
import hashlib
import json

import pytest

import encbuild

# sha256 of each script at 22e6e6d (B revision 2 after its fix rounds, merged into the mini A revision); the merged
# tree builds B identically to that base
GOLDEN = {
    "airq-mini-b": "900ba6b0b853b52c15d0c27756ba5fa0b92ecac770994555bd409402434a1856",
    "airq-mini-b-joint": "f2129d7c1fa85783398b8ac5eb9608ed5200e157c18a56b6c5f66d3fad41ad68",
    "airq-mini-b-holders": "466e169f225a30197b78a5796b20fb13db5aec1b2af376d1f4e248479f5e9925",
}


@pytest.mark.parametrize("name", sorted(GOLDEN))
def test_model_b_unchanged(name):
    s = encbuild.module(name).build()
    got = hashlib.sha256(json.dumps(s.to_dict(), sort_keys=True).encode()).hexdigest()
    assert got == GOLDEN[name]
