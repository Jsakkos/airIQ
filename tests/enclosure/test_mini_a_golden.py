"""Model A does not change in the mini B revision: its script's hash is pinned (the `test_snapfit.script_hash` pattern;
not in `test_snapfit.MODS`, whose other tests call `build(fastener_free=True)`)."""
import hashlib
import json

import airq_mini_a

# sha256 of the airq_mini_a script at the commit before the mini B revision
GOLDEN_A = "2907388814df0706377acc6099676561161754d012eafa2e7231ed4844faa0a5"


def test_model_a_unchanged():
    got = hashlib.sha256(json.dumps(airq_mini_a.build().to_dict(), sort_keys=True).encode()).hexdigest()
    assert got == GOLDEN_A
