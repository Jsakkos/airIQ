"""The fastener-free variants (airq-snap, airq-mini-snap): docs/superpowers/specs/2026-12-15-fastener-free-enclosure-design.md.

Fast tests: the default builds are unchanged (golden hashes), the variants carry no screw feature,
and the joints' spring arithmetic (strain, finger force, the catches' draw and hold). SolidCraft
tests (skipped without solidcraft-cli) build and export the variants and run the check design on
them (no interference with the references, the air paths and the gaskets as the screwed design's).
"""
import hashlib
import json
import re

import pytest

import airq
import airq_mini

# sha256 of the default scripts at the commit before the variant (0675737): the flag must not change them
GOLDEN = {"airq": "fa9af47aaaf65fe91572679cb68b427a692bd44c20a68dec14148c1026ba551e",
          "airq_mini": "26ad062214583aad46cf03d6e7881fa7684fba7fe83920f6af35f6b981041f72"}
FORBIDDEN = re.compile(r"^(Insert boss|Insert hole|Rear insert|Screw hole|Screw head|Rear screw|Standoff \S+ pilot|"
                       r"Zone wall pilot|SFA40 screw|SFA40 hold-down \d+ pilot)")
MODS = [airq, airq_mini]


def script_hash(mod, **kw) -> str:
    return hashlib.sha256(json.dumps(mod.build(**kw).to_dict(), sort_keys=True).encode()).hexdigest()


def feature_names(s) -> list[str]:
    return [c["params"]["name"] for c in s.to_dict()["commands"] if isinstance(c.get("params"), dict) and "name" in c["params"]]


@pytest.mark.parametrize("mod", MODS, ids=lambda m: m.__name__)
def test_default_build_is_unchanged(mod):
    assert script_hash(mod) == GOLDEN[mod.__name__]


@pytest.mark.parametrize("mod", MODS, ids=lambda m: m.__name__)
def test_variant_has_no_screw_features(mod):
    s = mod.build(fastener_free=True)
    assert s.design == mod.DESIGN + "-snap"
    names = feature_names(s)
    assert not [n for n in names if FORBIDDEN.match(n)]
