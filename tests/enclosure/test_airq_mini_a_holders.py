"""airq-mini-a-holders (enclosure/src/airq_mini_a_holders.py): mini A revision 1's holder test print, cut from a
full-size A case built with A's own parameters and A's own feature functions: the base's rear-left board corner
(`post`: the RL guide with its ledge, crush bump and lead-ins), the floor round both tongue grooves and their crush
ribs (`tongue`), the front-right corner of the SEN66 cradle at full rib height (`cradle`), all floor down as the
base, and the left snap (`snap_base`: the beam with its root, slits, pocket and release face, floor down;
`snap_hood`: the left wall's strip with the catch, front face down as the hood). The fast tests read the command
script; the SolidCraft tests skip without solidcraft-cli."""
import pytest

import airq_mini_a as M
import airq_mini_a_holders as H
import encbuild

S = H.build()
V = S.v
A = M.build()
VOLUME_MAX = 7000.0                   # mm3, the five pieces: a stand-in for "about 50 minutes, one plate"
PREFIXES = ("Board post RL", "Board bump RL", "Board ledge RL", "Tongue ", "Cradle ")
PIECES = {"post": "Holders post piece", "tongue": "Holders tongue piece", "cradle": "Holders cradle piece",
          "snap_base": "Holders snap_base piece", "snap_hood": "Holders snap_hood piece"}
BODIES = ["snap_hood", "snap_base", "post", "tongue", "cradle"]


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


def _inside(b, piece, tol=1e-6):
    return all(piece[i] - tol <= b[i] and b[i + 3] <= piece[i + 3] + tol for i in range(3))


def _meets(a, b, eps=1e-6):
    return all(a[i] < b[i + 3] - eps and b[i] < a[i + 3] - eps for i in range(3))


def test_registered():
    assert encbuild.DESIGNS["airq-mini-a-holders"] == "airq_mini_a_holders"
    assert H.DESIGN == "airq-mini-a-holders" and H.OUTPUT == "airq-mini-a-holders.sc"


def test_bodies_and_print_turns():
    assert S.bodies == BODIES
    # floor down as the base; the snap's hood strip front face down as the hood
    assert H.PRINT_PARTS == {"snap_hood": {"turns": [("x", 90)]}, **{p: {"turns": []} for p in BODIES[1:]}}
    assert H.EXPORTS == [f"export/airq-mini-a-holders-{p}.{e}" for p in BODIES for e in ("3mf", "step")]


def test_uses_a_values():
    """The same holding features as A's build, command for command (A's feature functions on A's parameters), and
    every parameter they read with A's value."""
    hf, af = _features(S), _features(A)
    mine = [n for n in af if n.startswith(PREFIXES)]
    assert mine and [n for n in hf if n.startswith(PREFIXES)] == mine
    for n in mine:
        assert hf[n]["command"] == af[n]["command"] and hf[n]["params"] == af[n]["params"], n
    for n in A.params:
        if n in S.params:
            assert V(n) == pytest.approx(A.v(n)), n
    for n in ("wall", "clr_align", "bp_rib_i", "tg_rib_i", "crib_h", "hd_m", "lock_at_l", "lock_slit"):
        assert n in S.params, n
    # the left snap: A's own features, command for command (none of the right snap's)
    left = [n for n in af if n.startswith("Lock ") and " left" in n]
    assert "Lock beam left" in left and [n for n in hf if n.startswith("Lock ")] == left
    for n in left:
        assert hf[n]["command"] == af[n]["command"] and hf[n]["params"] == af[n]["params"], n


def test_pieces():
    """Each piece holds its features whole, its floor hd_m round them (the cradle's hd_cm), and nothing of another
    piece's features: the post the RL guide's blocks, ledge and bump; the tongue piece both grooves, their ribs and the
    tongue's own place; the cradle piece the connector face's right rib and the right end's rib."""
    hold = S.hold
    post, tongue, cradle = (_piece(PIECES[p]) for p in ("post", "tongue", "cradle"))
    rl = {n: b for n, b in hold.items() if n.startswith(("Board post RL", "Board bump RL"))}
    assert rl
    for n, b in rl.items():
        assert _inside(b, post), n
    # its left cut inside the left snap's flex slot (between the beam and the RL guide: no floor there), so no sliver
    # of the beam comes with it
    bm = M.left_beam(S)
    assert V(bm["x_in"]) < post[0] < V(bm["x_room"]) and post[0] < min(b[0] for b in rl.values())
    assert post[1] <= min(b[1] for b in rl.values()) - V("hd_m") + 1e-6
    assert post[4] >= max(b[4] for b in rl.values()) + V("hd_m") - 1e-6
    assert post[5] >= max(b[5] for b in rl.values())
    tg = {n: b for n, b in hold.items() if n.startswith("Tongue ")}
    assert len(tg) == 7
    for n, b in tg.items():
        assert _inside(b, tongue), n
    assert _inside((V("tongue_x0"), V("tongue_y0"), V("tongue_z0"), V("tongue_x1"), V("tongue_y1"), V("tg_front_z1")), tongue)
    for n in ("Cradle conn right", "Cradle end right"):
        assert _inside(hold[n], cradle), n
    assert cradle[5] >= V("sen_z0 + crib_h")
    # the holders' boxes don't meet (the snap pieces are cut from the case as well, round the left wall: the slicer
    # lays every piece out side by side, so theirs may)
    for a, b in ((post, tongue), (post, cradle), (tongue, cradle)):
        assert not _meets(a, b)
    # no other corner guide comes into a piece (no slivers of the FR or FL guide's upper blocks)
    for n, b in hold.items():
        if n.startswith("Board ") and not n.startswith(("Board post RL", "Board bump RL", "Board post FL", "Board clamp")):
            for p in (post, tongue, cradle):
                assert not _meets(b, p), n


def test_snap_pieces():
    """snap_base: the beam whole (its U slot's outline), hd_m of floor in front of its root and behind its end slit, out
    to hd_m inside its flex room, up over the beam; snap_hood: the left wall's strip round the catch (the catch whole,
    hd_m along it), from under the hood's bottom to under the bands (WEB below their lowest hole edge), only the wall
    and what it carries (x to the catch's inside + hd_m)."""
    b = M.left_beam(S)
    v = lambda k: V(b[k])                                              # noqa: E731
    sb, sh = _piece(PIECES["snap_base"]), _piece(PIECES["snap_hood"])
    assert sb[0] == 0.0 and sb[3] == pytest.approx(v("x_room") + V("hd_m"))
    assert sb[1] == pytest.approx(v("y_r") - V("hd_m")) and sb[4] == pytest.approx(v("y_e") + V("lock_slit + hd_m"))
    assert sb[2] == 0.0 and sb[5] >= v("z_top")
    assert sh[0] == 0.0 and sh[3] == pytest.approx(V("wall") + v("hc") + V("hd_m"))
    assert sh[1] == pytest.approx(v("y_c") - V("hd_m")) and sh[4] >= v("y_f") + V("hd_m")
    assert sh[2] <= V("reveal") and sh[5] == pytest.approx(V("open_min - WEB"))
    assert sh[5] > v("z") and sh[4] <= v("y_e") + V("hd_m") + 1e-9


def test_print_time_budget():
    """About 45 minutes on one plate, stood in for by volume: each piece's floor (its box's plan, wall thick) and the
    holding features inside it, together <= VOLUME_MAX (the built pieces' own volumes are the SolidCraft test's)."""
    vol = 0.0
    for name in PIECES.values():
        p = _piece(name)
        vol += (p[3] - p[0]) * (p[4] - p[1]) * V("wall")
        for b in S.hold.values():
            c = [max(b[i], p[i]) for i in range(3)] + [min(b[i + 3], p[i + 3]) for i in range(3)]
            if all(c[i] < c[i + 3] for i in range(3)):
                vol += (c[3] - c[0]) * (c[4] - c[1]) * (c[5] - c[2])
    assert vol <= VOLUME_MAX


# --- SolidCraft ------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def built(cli):
    return encbuild.build("airq-mini-a-holders", cli, commit=False)


def test_exports(built):
    assert not built["warnings"], built["warnings"]
    assert sorted(built["bodies"]) == sorted(BODIES)
    files = {e["file"].name for e in built["exports"]}
    assert files == {f"airq-mini-a-holders-{p}.{e}" for p in BODIES for e in ("3mf", "step")}
    vol = 0.0
    for e in built["exports"]:
        if e["parts"] is not None:
            assert len(e["parts"]) == 1
        b = e["expected"]
        assert b["min"][2] == pytest.approx(0, abs=1e-6)          # on the bed
        if e["file"].suffix == ".3mf":
            vol += b["volume"]
    assert vol <= VOLUME_MAX
