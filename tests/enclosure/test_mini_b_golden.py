"""Model B does not change in the mini A revision (docs/superpowers/specs/2026-12-20-mini-a-revision-design.md,
"Anti-goals"): the scripts of B and its two test prints are pinned (the `test_snapfit.script_hash` pattern). A script
that hashes the same builds the same `.sc` and exports."""
import hashlib
import json

import pytest

import encbuild

# sha256 of each script at b7ee56f (B revision 2), before the mini A revision
GOLDEN = {
    "airq-mini-b": "71832a5626a4c075ae1b1c77727da7604835b2b1a22e3fca2af9d0c64a05be8c",
    "airq-mini-b-joint": "f2129d7c1fa85783398b8ac5eb9608ed5200e157c18a56b6c5f66d3fad41ad68",
    "airq-mini-b-holders": "b0764a89c472e2fd0cc3d92942b6c432d524d5755919afdb62afeab2648e2082",
}


@pytest.mark.parametrize("name", sorted(GOLDEN))
def test_model_b_unchanged(name):
    s = encbuild.module(name).build()
    got = hashlib.sha256(json.dumps(s.to_dict(), sort_keys=True).encode()).hexdigest()
    assert got == GOLDEN[name]
