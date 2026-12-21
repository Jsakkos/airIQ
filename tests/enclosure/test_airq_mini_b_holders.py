"""airq-mini-b-holders (enclosure/src/airq_mini_b_holders.py): mini B revision 2's holder test print, cut from a
full-size B case built with B's own parameters and B's own feature functions: a front-wall piece with both tongue
grooves, their stops and the crush rib (`tongue`), a roof piece with the board's rear locator (`roof`), both printed
front face down as the hood, and a floor piece with the SEN66 cradle (`cradle`), floor down. The fast tests read the command
script; the SolidCraft tests skip without solidcraft-cli."""
import pytest

import airq_mini_b as M
import airq_mini_b_holders as H
import encbuild

S = H.build()
V = S.v
B = M.build()
LIMIT = (35.0, 30.0, 25.0)            # each piece's box (x, y, z): the three about 30-45 minutes together
VOLUME_MAX = 9000.0                   # mm3, the three pieces
PREFIXES = ("Tongue ", "Board rear locator", "Cradle ")


def _features(s):
    return {c["params"]["name"]: c for c in s.commands if c["command"] != "parameters.add" and "name" in c["params"]}


def _box(s, c):
    p = c["params"]
    x, y, z = (s.v(e) for e in p["corner"])
    return x, y, z, x + s.v(p["length"]), y + s.v(p["width"]), z + s.v(p["height"])


def _piece(name):
    """A piece box clipped to the case: (x0, y0, z0, x1, y1, z1)."""
    x0, y0, z0, x1, y1, z1 = _box(S, _features(S)[name])
    return max(x0, 0.0), max(y0, 0.0), max(z0, 0.0), min(x1, V("case_w")), min(y1, V("case_d")), min(z1, V("case_h"))


def _rib_box(s):
    """The crush rib's box: its XZ section's (x, z) extent, extruded "negative" (+y) from y = -offset by its distance."""
    cmds = s.commands
    i = next(i for i, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"]["name"] == "Tongue rib right section")
    j = next(j for j in range(i, len(cmds)) if cmds[j]["command"] == "sketch.finish")
    pts = [(s.v(a), s.v(b)) for c in cmds[i:j] if c["command"] == "sketch.line" for a, b in c["params"]["points"]]
    ex = _features(s)["Tongue rib right"]["params"]
    assert ex["sketch"] == "Tongue rib right section" and ex["direction"] == "negative" and len(pts) >= 4
    y0 = -s.v(cmds[i]["params"]["offset"])
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), y0, min(zs), max(xs), y0 + s.v(ex["distance"]), max(zs)


def _inside(b, piece, tol=1e-6):
    return all(piece[i] - tol <= b[i] and b[i + 3] <= piece[i + 3] + tol for i in range(3))


def test_registered():
    assert encbuild.DESIGNS["airq-mini-b-holders"] == "airq_mini_b_holders"
    assert H.DESIGN == "airq-mini-b-holders" and H.OUTPUT == "airq-mini-b-holders.sc"


def test_bodies_and_print_turns():
    assert S.bodies == ["tongue", "roof", "cradle"]
    assert H.PRINT_PARTS == {"tongue": {"turns": [("x", 90)]}, "roof": {"turns": [("x", 90)]}, "cradle": {"turns": []}}
    assert H.EXPORTS == [f"export/airq-mini-b-holders-{p}.{e}" for p in ("tongue", "roof", "cradle") for e in ("3mf", "step")]


def test_holders_are_b_s_own_features():
    """The same features as B's build, command for command (B's feature functions on B's parameters), and every
    parameter they read with B's value."""
    hf, bf = _features(S), _features(B)
    mine = [n for n in bf if n.startswith(PREFIXES)]
    assert mine and [n for n in hf if n.startswith(PREFIXES)] == mine
    for n in mine:
        assert hf[n]["command"] == bf[n]["command"] and hf[n]["params"] == bf[n]["params"], n
    for n, p in B.params.items():
        if n in S.params:
            assert V(n) == pytest.approx(B.v(n)), n
    for n in ("plate_bevel", "wall", "clr_align", "tg_rib_i", "crib_h", "rl_fx0"):
        assert V(n) == pytest.approx(B.v(n)), n


def test_pieces_hold_the_features():
    """Each piece holds its features whole: the tongue piece the grooves, the front ledge, the stops and the rib (and
    the tongue's own place, with its open back), the roof piece the rear locator, the cradle piece every rib and rail."""
    f = _features(S)
    tongue, roof, cradle = _piece("Holders tongue piece"), _piece("Holders roof piece"), _piece("Holders cradle piece")
    for n in ("Tongue rail left", "Tongue rail right", "Tongue ledge front", "Tongue stop left", "Tongue stop right"):
        assert _inside(_box(S, f[n]), tongue), n
    rib = _rib_box(S)
    assert rib[4] - rib[1] > 0 and rib[3] - rib[0] > 0 and _inside(rib, tongue), rib
    assert _inside((V("tongue_x0"), V("tongue_y0"), V("tongue_pcb0"), V("tongue_x1"), V("tongue_y1"), V("tongue_top")), tongue)
    for n in (n for n in f if n.startswith("Cradle ") and "corner" in f[n]["params"]):
        assert _inside(_box(S, f[n]), cradle), n
    # the rear locator: its fin from the roof's line (rl_ya) and its arm's face (rl_x0), rl_d down the board
    assert roof[0] <= V("rl_x0") - 1.0 and roof[1] <= V("rl_ya") - 1.0 and roof[2] <= V("rl_z0") - 1.0
    assert roof[4] >= V("rl_y1") + 1.0 and roof[3] == pytest.approx(V("case_w")) and roof[5] == pytest.approx(V("case_h"))
    # the pieces' boxes don't meet (the hood's two are separate prints)
    assert tongue[3] < roof[0]


def test_holders_are_small():
    for name in ("Holders tongue piece", "Holders roof piece", "Holders cradle piece"):
        x0, y0, z0, x1, y1, z1 = _piece(name)
        assert all(a <= b + 1e-9 for a, b in zip((x1 - x0, y1 - y0, z1 - z0), LIMIT)), name


# --- SolidCraft ------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def built(cli):
    return encbuild.build("airq-mini-b-holders", cli, commit=False)


def test_exports(built):
    assert not built["warnings"], built["warnings"]
    assert sorted(built["bodies"]) == ["cradle", "roof", "tongue"]
    files = {e["file"].name for e in built["exports"]}
    assert files == {f"airq-mini-b-holders-{p}.{e}" for p in ("tongue", "roof", "cradle") for e in ("3mf", "step")}
    vol = 0.0
    for e in built["exports"]:
        if e["parts"] is not None:
            assert len(e["parts"]) == 1
        b = e["expected"]
        assert b["min"][2] == pytest.approx(0, abs=1e-6)          # on the bed
        if e["file"].suffix == ".3mf":
            vol += b["volume"]
    assert vol <= VOLUME_MAX
    for n, bb in built["bodies"].items():
        size = [bb["max"][i] - bb["min"][i] for i in range(3)]
        assert all(a <= l + 0.01 for a, l in zip(size, LIMIT)), (n, size)
