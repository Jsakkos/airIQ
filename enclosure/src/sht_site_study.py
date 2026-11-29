"""Where could the SHT45 sit on the main board? (owner option A, 2026-11-29)

The simplification brief (docs/superpowers/specs/2026-11-29-airq-v3-simplification-brief.md) asks
whether the SHT45 can leave the sense tongue for an island on the main board: a corner cut free by a
1.0 mm milled slot, joined by a narrow neck, inside a printed pocket sealed from the electronics zone,
fed with room air. This study checks every main-board corner in both enclosures as built, against:

- the heat rule (spec 6.2, global constraint): the island >= 20 mm from U3 (module body) and U2 (buck);
- a room-air vent: a wall the pocket can reach at the board's height without crossing a cable or
  FFC keep-out, the panel, or the electronics zone's exhaust;
- the air below the board: what lies under the zone wall there (the intake stream, the outlet
  plenum, or the SEN66 itself), which decides whether the pocket could join the SEN66's intake.

Pure Python: the designs' parameters (airq.build(), airq_mini.build()), their check keep-outs,
interface.yaml (U3) and layout.yaml (U2). Nothing is built in SolidCraft.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import airq
import airq_check
import airq_mini
import airq_mini_check
import board_sources as B

HEAT_RULE = 20.0          # spec 6.2: the SHT45 >= 20 mm from U3 and U2
# The island with its slot at a corner: the tongue's island is 7 x 6 inside its slot; at a board
# corner the two outer sides need no slot arm. 6.5 deep keeps it clear of J_SEN66 (J2 body to
# layout y 23.38) at the front-left.
ISLAND_W, ISLAND_D = 7.5, 6.5
BOARD_W, BOARD_D = 60.0, 30.0

# The four corners, in the layout frame (origin top-left = rear-left, +Y toward the front edge).
CORNERS = {
    "front-left": ((0.0, BOARD_D - ISLAND_D), (ISLAND_W, BOARD_D)),
    "front-right": ((BOARD_W - ISLAND_W, BOARD_D - ISLAND_D), (BOARD_W, BOARD_D)),
    "rear-left": ((0.0, 0.0), (ISLAND_W, ISLAND_D)),
    "rear-right": ((BOARD_W - ISLAND_W, 0.0), (BOARD_W, ISLAND_D)),
}


@dataclass(frozen=True)
class Enclosure:
    name: str
    values: dict
    keepouts: list           # (name, (x0, x1), (y0, y1), (z0, z1)), boxes only, device frame

    def v(self, key: str) -> float:
        return self.values[key]

    def dev(self, X: float, Y: float) -> tuple[float, float]:
        """Layout (X, Y) -> device (x, y): device y grows toward the rear, the board's front edge
        (layout Y = 30) at board_y0."""
        return self.v("board_x0") + X, self.v("board_y0") + BOARD_D - Y

    def dev_box(self, lo, hi) -> tuple[tuple[float, float], tuple[float, float]]:
        (xa, ya), (xb, yb) = self.dev(*lo), self.dev(*hi)
        return (min(xa, xb), max(xa, xb)), (min(ya, yb), max(ya, yb))


def _boxes(script, items) -> list:
    out = []
    for it in items:
        if it["command"] != "solid.box":
            continue
        p = it["params"]
        x, y, z = (script.v(c) for c in p["corner"])
        out.append((p["name"], (x, x + script.v(p["length"])), (y, y + script.v(p["width"])), (z, z + script.v(p["height"]))))
    return out


def enclosures() -> list[Enclosure]:
    out = []
    for name, mod, chk in (("airq", airq, airq_check), ("mini", airq_mini, airq_mini_check)):
        s = mod.build()
        out.append(Enclosure(name, s.values(), _boxes(s, chk.keepouts(s))))
    return out


def _gap2(a, b) -> float:
    """Plan-view gap between two boxes ((x0, x1), (y0, y1)); 0 if they overlap."""
    return math.hypot(*(max(0.0, lo2 - hi1, lo1 - hi2) for (lo1, hi1), (lo2, hi2) in zip(a, b)))


def heat_sources(e: Enclosure) -> dict:
    mod = B.MAIN["antenna"]["module_body"]
    (ux0, uy0), (ux1, uy1) = B.layout_part("U2")["box"]
    return {"U3": e.dev_box(mod[0], mod[1]), "U2": e.dev_box((ux0, uy0), (ux1, uy1))}


def _overlaps(a, b) -> bool:
    return all(lo1 < hi2 and lo2 < hi1 for (lo1, hi1), (lo2, hi2) in zip(a, b))


def vents(e: Enclosure, island) -> dict:
    """For each wall the pocket could vent through at the board's height (z board_z0 .. +6): the
    run from the island to the wall's inner face, and what blocks it (keep-outs, the panel, the
    face stack in front of the board, the exhaust)."""
    (x0, x1), (y0, y1) = island
    z = (e.v("board_z0"), e.v("board_z0") + e.v("board_t") + 6.0)
    inner_x = e.v("W") / 2 - e.v("wall")
    bx0, by0 = e.v("board_x0"), e.v("board_y0")
    board = ((bx0, bx0 + BOARD_W), (by0, by0 + BOARD_D))
    eps = 0.01

    def crosses_board(run) -> bool:
        """A duct along `run` would cross the board's own area past the island: it would run
        through the electronics zone, over U3, U2 or the other parts."""
        shrunk = ((run[0][0] + eps, run[0][1] - eps), (run[1][0] + eps, run[1][1] - eps))
        isl = ((x0 - eps, x1 + eps), (y0 - eps, y1 + eps))
        over = [(max(a0, b0), min(a1, b1)) for (a0, a1), (b0, b1) in zip(shrunk, board)]
        if any(lo >= hi for lo, hi in over):
            return False
        return not all(i0 <= lo and hi <= i1 for (lo, hi), (i0, i1) in zip(over, isl))

    out = {}
    for side, run in (("left", ((-inner_x, x0), (y0, y1))), ("right", ((x1, inner_x), (y0, y1)))):
        hits = [k[0] for k in e.keepouts if _overlaps((run[0], run[1], z), k[1:])]
        if crosses_board(run):
            hits.append("crosses the board")
        out[side] = {"run": run[0][1] - run[0][0], "blocked_by": hits}
    # front: the face's inner surface at the board top, in front of the island
    t = e.v("tilt_deg")                       # stored in radians (SolidCraft angle parameter)
    zt = e.v("board_z0") + e.v("board_t")
    face_y = (zt - e.v("lip")) * math.tan(t) + e.v("wall") / math.cos(t)
    front_block = []
    if "panel_x0" in e.values:                # the airQ: the e-ink panel covers the face there
        px0 = e.v("panel_x0")
        if px0 < x1 and x0 < px0 + e.v("panel_l"):
            front_block.append("panel")
    if "ffc_x_m" in e.values and e.v("ffc_x_m") < x1:
        front_block.append("ffc_and_adapter")
    free_x = None
    if "band_co2_x0" in e.values:             # the mini: the split light band's halves on the face
        bands = [(e.v("band_co2_x0"), e.v("band_co2_x1")), (e.v("band_pm_x0"), e.v("band_pm_x1"))]
        hit = [b for b in bands if b[0] < x1 and x0 < b[1]]
        if hit:
            # the face between the island's wall side and the band: where a front vent could go
            if x0 + inner_x <= inner_x - x1:
                free_x = (-inner_x, min(b[0] for b in hit))
            else:
                free_x = (max(b[1] for b in hit), inner_x)
    if crosses_board(((x0, x1), (face_y, y0))):
        front_block.append("crosses the board")
    out["front"] = {"run": y0 - face_y, "blocked_by": front_block, "free_x_beside_band": free_x}
    # rear: the electronics zone's exhaust grille (rear wall above the zone wall)
    rear_run = e.v("D") - e.v("wall") - y1
    rear_block = ["exhaust"] if e.v("exh_x0") < x1 and x0 < e.v("exh_x1") else []
    if crosses_board(((x0, x1), (y1, e.v("D") - e.v("wall")))):
        rear_block.append("crosses the board")
    out["rear"] = {"run": rear_run, "blocked_by": rear_block}
    # top: a chimney straight up from the island to the top wall. The face slopes back as it rises;
    # where the face's inner surface (plus the panel stack on the airQ) at the top wall lies behind
    # the island's front edge, the chimney meets the face and has to jog back over the board.
    z_top = e.v("H") - e.v("wall")
    stack = (e.v("bezel") + e.v("panel_t") + e.v("tail_fold_d")) if "panel_x0" in e.values else 0.0
    face_top = (z_top - e.v("lip")) * math.tan(t) + (e.v("wall") + stack) / math.cos(t)
    top_block = ["face stack at the top wall"] if face_top > y0 else []
    out["top"] = {"run": z_top - zt, "blocked_by": top_block, "face_y_at_top": round(face_top, 2)}
    return out


def below(e: Enclosure, box) -> str:
    """What lies under the zone wall below a plan box: the SEN66, the intake stream in front of
    it or beside it (the sensor zone), or the outlet plenum behind it (exhaust)."""
    (x0, x1), (y0, y1) = box
    if y0 >= e.v("sen_y1"):
        return "outlet plenum (exhaust)"
    if x1 <= e.v("sen_x0") or x0 >= e.v("sen_x1") or y1 <= e.v("sen_y0"):
        return "intake (sensor zone beside or in front of the SEN66)"
    return "SEN66 (under the zone wall, no free air)"


def below_strip(e: Enclosure, island) -> tuple[float, str]:
    """The strip between the island and the nearer side wall: its width and what lies under the
    zone wall there (a pocket could reach down through the zone wall in that strip)."""
    (x0, x1), ys = island
    inner_x = e.v("W") / 2 - e.v("wall")
    left, right = x0 + inner_x, inner_x - x1
    strip = ((-inner_x, x0), ys) if left <= right else ((x1, inner_x), ys)
    return round(min(left, right), 2), below(e, strip)


def study() -> dict:
    res = {}
    for e in enclosures():
        hs = heat_sources(e)
        per = {}
        for corner, (lo, hi) in CORNERS.items():
            isl = e.dev_box(lo, hi)
            d = {k: round(_gap2(isl, box), 2) for k, box in hs.items()}
            per[corner] = {"island": isl, "to_U3": d["U3"], "to_U2": d["U2"],
                           "heat_ok": min(d.values()) >= HEAT_RULE,
                           "vents": vents(e, isl), "below": below(e, isl), "strip": below_strip(e, isl)}
        res[e.name] = per
    return res


def open_vents(site: dict) -> list[str]:
    return [w for w, r in site["vents"].items() if not r["blocked_by"] and r["run"] >= 0]


if __name__ == "__main__":
    for model, per in study().items():
        print(f"######## {model}")
        for corner, r in per.items():
            print(f"  {corner:11s} U3 {r['to_U3']:5.1f}  U2 {r['to_U2']:5.1f}  heat {'ok' if r['heat_ok'] else 'FAIL'}"
                  f"  below: {r['below']}  side strip {r['strip'][0]:.1f} over {r['strip'][1]}")
            for w, vr in r["vents"].items():
                extra = f"  (face free beside the band: x {vr['free_x_beside_band'][0]:.1f}..{vr['free_x_beside_band'][1]:.1f})" \
                    if vr.get("free_x_beside_band") else ""
                print(f"      vent {w:5s} run {vr['run']:5.1f}  {'open' if not vr['blocked_by'] else 'blocked: ' + ', '.join(vr['blocked_by'])}{extra}")
