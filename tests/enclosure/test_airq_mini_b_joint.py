"""airq-mini-b-joint (enclosure/src/airq_mini_b_joint.py): the joint test print, cut from a full-size mini B revision 1
case: the hood's back-right corner (side wall, frame, groove, one locking snap) and the matching corner of the L-base
(floor, rim, back-wall edge tongue, catch pocket, release slot) with 15 mm of the board's back-wall guide, and a coupon
of B's floor with the board's grip (its sprung lip, detent and reaction wall: Task 4 fix 1). The fast tests read the command script; the SolidCraft tests skip without solidcraft-cli."""
import json

import pytest

import airq_mini_b_joint as J
import encbuild
import hood_base as HB
import shape_layout_b1 as L1
import shape_study as SS
from sclib import Script

S = J.build()
V = S.v
LAY = L1.layout_b1()
# every value the joint shares with model B (B is rebuilt in Task 4, which adds the same test against B's build)
SHARED = ("wall", "groove_d", "groove_play", "frame_lip", "lock_d", "lock_h", "snap_len", "snap_arm", "slot_gap", "detent_h",
          "grip_w", "grip_wall_t")
LIMIT = (30.0, 30.0, 25.0)            # each piece's box (x, y, z), spec "Joint test print": about 30 minutes
VOLUME_MAX = 6000.0                   # mm3, both pieces: about 30 minutes on the P1S


def _ref() -> Script:
    """The values hood_base's param helpers give, as model B takes them."""
    s = Script("joint-ref")
    SS.form_params(s)
    HB.hood_params(s)
    HB.channel_params(s)
    s.param("board_y1", LAY.board_at[1], "the layout's")
    HB.grip_params(s)
    return s


def _features(s):
    return {c["params"]["name"]: c for c in s.commands if c["command"] != "parameters.add" and "name" in c["params"]}


# --- numbers ---------------------------------------------------------------------------------------

def test_joint_uses_b_values():
    ref = _ref()
    for n in SHARED:
        assert V(n) == pytest.approx(ref.v(n)), n
    # the rest of the joint's and the channel's sizes too (one source with B)
    for n in ("r_plan", "r_top", "groove_lip", "groove_w", "frame_t", "lock_gap", "release_w", "release_t", "rim_h",
              "reveal", "clr_snap", "clr_align", "board_t", "slot_t", "slot_grip", "detent_arm", "detent_w", "detent_slit"):
        assert V(n) == pytest.approx(ref.v(n)), n
    assert V("frame_lip") == L1.FORM["frame_lip"] and V("r_plan") == L1.FORM["r_plan"] and V("r_top") == L1.FORM["r_top"]
    # the full-size B case and the board's place come from Task 1's layout
    assert (V("case_w"), V("case_d"), V("case_h")) == pytest.approx((LAY.W, LAY.D, LAY.H), abs=1e-4)
    assert V("board_x0") == pytest.approx(LAY.board_at[0], abs=1e-4)
    assert V("board_y1") == pytest.approx(LAY.board_at[1], abs=1e-4)
    assert tuple(V(e) for e in HB.panel_exprs()) == pytest.approx(L1.panel(LAY), abs=1e-4)


def _piece(name):
    """A piece box clipped to the case: (x0, y0, z0, x1, y1, z1)."""
    p = _features(S)[name]["params"]
    x0, y0, z0 = (V(e) for e in p["corner"])
    x1, y1, z1 = x0 + V(p["length"]), y0 + V(p["width"]), z0 + V(p["height"])
    return max(x0, 0.0), max(y0, 0.0), max(z0, 0.0), min(x1, V("case_w")), min(y1, V("case_d")), min(z1, V("case_h"))


def test_joint_is_small():
    for name in ("Joint hood piece", "Joint base piece", "Joint grip floor"):
        x0, y0, z0, x1, y1, z1 = _piece(name)
        assert all(a <= b + 1e-9 for a, b in zip((x1 - x0, y1 - y0, z1 - z0), LIMIT)), name
    # the grip's coupon lies in front of the base piece (two separate prints, apart in the model too)
    assert _piece("Joint grip floor")[4] < _piece("Joint base piece")[1]
    # the hood's cut is 22 mm high over its skirt
    x0, y0, z0, x1, y1, z1 = _piece("Joint hood piece")
    assert z1 - V("reveal") == pytest.approx(22.0)


def test_pieces_hold_the_snap_and_the_channel():
    """The tab (but the first of its root web's 45 deg run, which then lies on the plate), its pad and pocket, the
    release slot, and the whole channel lie inside the pieces; the pad keeps clr_snap off the hood's frame."""
    g = HB._lock("right", "jt_lock_at", "jt_lock_z")
    hx0, hy0, _, _, _, hz1 = _piece("Joint hood piece")
    bx0, by0, _, _, _, bz1 = _piece("Joint base piece")
    w = V("case_w")
    assert V(g["y_r"]) - hy0 >= V(g["w45"]) / 2          # the root and most of its web's run inside the piece
    assert V(g["z_t"]) + V("snap_len") <= hz1 and w - V(g["o_pf"]) - V("wall") >= bx0
    assert V(g["y_c"]) - V("clr_snap + wall") >= by0
    # the pad's far end against the frame's 45 deg inside at the pad's face (x = case_w - o_pf)
    x_pad = w - V(g["o_pf"])
    xf1 = V(HB._frame_extent()[1])
    y_frame = V("case_d - frame_t") - (x_pad - xf1)
    assert y_frame - (V(g["y_f"]) + V("clr_snap + wall")) == pytest.approx(V("clr_snap"))
    # the tab's catch stays clear of the frame too (it must flex)
    x_catch = w - V(f"({g['o_ti']}) + {g['hc']}")
    assert V(g["y_f"]) < V("case_d - frame_t") - (x_catch - xf1)
    c = HB._channel("board_x0", "board_y1", "board_z0", "jt_ch_z1", False)
    assert V(c["x_lip0"]) - V("wall") >= bx0 - 1e-9
    assert V(c["z1"]) <= bz1 and V(c["z1"]) - V(c["z0"]) == pytest.approx(15.0)
    # the grip whole on its coupon, its top under the piece's height
    g = HB._grip("board_x0", "board_z0")
    gx0, gy0, _, gx1, gy1, _ = _piece("Joint grip floor")
    assert gx0 < V(g["x_lip0"]) and V(g["x_wall1"]) < gx1 and gy0 < V("grip_y0") and V("grip_y1") < gy1
    assert V(g["z_top"]) <= bz1


def test_registered():
    assert encbuild.DESIGNS["airq-mini-b-joint"] == "airq_mini_b_joint"
    mod = encbuild.module("airq-mini-b-joint")
    assert mod.DESIGN == "airq-mini-b-joint" and mod.OUTPUT == "airq-mini-b-joint.sc"
    assert mod.PRINT_PARTS == {"hood": {"turns": [("x", 90)]}, "base": {"turns": []}, "grip": {"turns": []}}
    assert encbuild.exports_of("airq-mini-b-joint") == [f"export/airq-mini-b-joint-{p}.{e}" for p in ("hood", "base", "grip")
                                                         for e in ("3mf", "step")]


def test_bodies_and_names():
    assert S.bodies == ["hood", "base", "grip"]
    names = [c["params"]["name"] for c in S.commands if c["command"] != "parameters.add" and "name" in c["params"]]
    assert len(names) == len(set(names))
    for n in ("Lock tab right", "Lock catch right", "Lock pad right", "Lock pocket right", "Lock release right",
              "Board guide channel", "Board guide lip", "Board guide web", "Board grip pedestal", "Board grip wall",
              "Board grip lip", "Board grip detent"):
        assert n in names, n


# --- SolidCraft ------------------------------------------------------------------------------------

def _moved(name, body, dz):
    return {"command": "solid.move", "params": {"name": name, "bodies": [body], "translate": [0, 0, dz], "copy": True,
                                                "body_name": name}}


def _box(name, x0, y0, z0, x1, y1, z1):
    return {"command": "solid.box", "params": {"name": name, "body_name": name, "corner": [x0, y0, z0], "length": x1 - x0,
                                               "width": y1 - y0, "height": z1 - z0, "operation": "new"}}


RAISES = [0.25, 0.5, *range(1, 24)]     # the hood's way on: every mm up to past the base piece's top (22.6)


def _snap_region():
    """Where the catch rides over the pad on the way on: the catch's and the pad's extent, x y z."""
    g = HB._lock("right", "jt_lock_at", "jt_lock_z")
    w = V("case_w")
    x0, x1 = w - V(g["o_pf"]) - V("wall"), w - V(g["o_ti"]) + 0.01
    return x0, V(g["y_c"]) - 0.01, V("wall - 0.3"), x1, V(g["y_f"]) + 0.01, V("jt_lock_z + clr_snap + lock_h") + 0.01


def _stand_in():
    """The board's lower end over the grip's strip (and 1 mm past each side), pushed against the grip's parts-face
    wall (0.01 off it), on its seat (0.01 over it)."""
    c = HB._grip("board_x0", "board_z0")
    x1 = V(c["x_wall0"]) - 0.01
    return _box("board_edge", x1 - V("board_t"), V("grip_y0 - 1"), V("board_z0") + 0.01, x1, V("grip_y1 + 1"), V("board_z0 + 15"))


@pytest.fixture(scope="module")
def run(cli):
    encbuild.BUILD_DIR.mkdir(parents=True, exist_ok=True)
    stem = "airq-mini-b-joint-check"
    path = encbuild.BUILD_DIR / f"{stem}.json"
    script = S.to_dict()
    ups = [_moved(f"hood_up_{i}", "hood", dz) for i, dz in enumerate(RAISES)]
    names = [u["params"]["body_name"] for u in ups]
    cmds, at = script["commands"], {}

    def add(key, *steps):
        cmds.extend(steps)
        if key:
            at[key] = len(cmds) - 1
    add("measure", {"command": "inspect.measure", "params": {"summary": True}})
    add("assembled", {"command": "inspect.interference", "params": {"bodies": ["hood", "base"], "budget_s": 300}})
    add(None, *ups)
    add("sweep", {"command": "inspect.interference", "params": {
        "bodies": ["base", *names], "budget_s": 600,
        "exclude_pairs": [[a, b] for i, a in enumerate(names) for b in names[i + 1:]]}})
    add(None, {"command": "timeline.delete", "params": {"features": names}}, _stand_in())
    add("board", {"command": "inspect.interference", "params": {"bodies": ["board_edge", "grip"], "budget_s": 120}})
    path.write_text(json.dumps(script, indent=1), encoding="utf-8")
    res = encbuild.run_script(path, cli, encbuild.BUILD_DIR / f"{stem}.results.json")
    encbuild.check_results(stem, cmds, res)
    return {k: res[i] for k, i in at.items()}


def test_joint_builds(run):
    bodies = {b["name"]: b for b in run["measure"]["bodies"]}
    assert set(bodies) == {"hood", "base", "grip"}
    assert all(b["closed"] for b in bodies.values())
    inter = run["assembled"]
    assert not inter.get("budget_exceeded") and not inter.get("truncated")
    assert [p for p in inter["interferences"] if p["volume_mm3"] > 1e-3] == []


def test_joint_way_on_is_clear(run):
    """Raised every mm up to past the base's top, the hood meets the base only where the catch rides over the pad,
    and no more there than the catch's lock_d bite along its length."""
    inter = run["sweep"]
    assert not inter.get("budget_exceeded") and not inter.get("truncated")
    region = _snap_region()
    ride = V("snap_len * lock_d * (lock_h + lock_d + clr_snap)") * 1.02
    rides = 0
    for p in inter["interferences"]:
        if p["volume_mm3"] <= 1e-3:
            continue
        bb = p["bbox"]
        inside = all(region[i] - 0.05 <= bb["min"][i] and bb["max"][i] <= region[i + 3] + 0.05 for i in range(3))
        assert inside and p["volume_mm3"] <= ride, p
        rides += 1
    assert rides > 0                     # the catch does ride over the pad on the way


def test_joint_is_small_built(run):
    bodies = {b["name"]: b for b in run["measure"]["bodies"]}
    for n, b in bodies.items():
        size = [b["bbox"]["max"][i] - b["bbox"]["min"][i] for i in range(3)]
        assert all(a <= l + 0.01 for a, l in zip(size, LIMIT)), (n, size)
    assert sum(b["volume_mm3"] for b in bodies.values()) <= VOLUME_MAX


def test_detent_grips_the_board(run):
    """The board's lower end, against the grip's parts-face wall, meets the grip only at the detent's bump: a 45 deg
    ridge detent_h (plus the 0.01 the board stands off the wall, toward the bump) into the board along the grip's
    width: the lip has to bend that much, the wall behind the board takes the reaction."""
    inter = run["board"]
    hits = [p for p in inter["interferences"] if p["volume_mm3"] > 1e-4]
    assert len(hits) == 1
    d = V("detent_h") + 0.01
    assert hits[0]["volume_mm3"] == pytest.approx(d * d * V("grip_w"), rel=0.05)
    c = HB._grip("board_x0", "board_z0")
    assert hits[0]["bbox"]["min"][2] == pytest.approx(V(c["z_bump"]) - d, abs=0.05)


@pytest.fixture(scope="module")
def built(cli):
    return encbuild.build("airq-mini-b-joint", cli, commit=False)


def test_exports(built):
    assert not built["warnings"], built["warnings"]
    assert sorted(built["bodies"]) == ["base", "grip", "hood"]
    files = {e["file"].name for e in built["exports"]}
    assert files == {f"airq-mini-b-joint-{p}.{e}" for p in ("hood", "base", "grip") for e in ("3mf", "step")}
    for e in built["exports"]:
        if e["parts"] is not None:
            assert len(e["parts"]) == 1
        b = e["expected"]
        assert b["min"][2] == pytest.approx(0, abs=1e-6)          # on the bed
