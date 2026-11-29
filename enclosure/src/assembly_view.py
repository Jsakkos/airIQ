"""Clean assembly views: the printed parts and the electronics references, no check probes.
Writes enclosure/.build/<model>-assembly.sc (closed) and <model>-assembly-open.sc (shell lifted).
    uv run --with pyyaml python enclosure/src/assembly_view.py [airq|airq-mini ...]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import airq, airq_mini, airq_check as A, airq_mini_check as M, encbuild
from sclib import ENCLOSURE

EPD = ["epd_panel", "epd_active_area", "epd_tail_block", "epd_tail_folded", "epd_tail_folded_stiffener",
       "epd_tail_folded_contacts", "fpc_adapter_pcb", "fpc_adapter_zif_tail", "fpc_adapter_zif_ffc"]
MODELS = {   # stem -> (design module, check module, squeezes, bodies that ride in the shell, lift mm)
    "airq": (airq, A, A.SQUEEZES, ["shell", "orange_dot", "light_guide", "led_mask", "gap_stop", *EPD], 45),
    "airq-mini": (airq_mini, M, M.SQUEEZES, ["shell", "orange_dot", "light_guide_co2", "light_guide_pm", "guide_stop"], 40),
}

def commands(model, lift, save):
    design, chk, squeezes, riders, _ = MODELS[model]
    s = design.build()
    steps = []
    for pl in chk.placements(s):
        p = {"path": str(pl["path"]), "matrix": pl["matrix"]}
        if "configuration" in pl:
            p["configuration"] = pl["configuration"]
        steps.append({"command": "component.insert_design", "params": p})
    steps.append({"command": "parameters.change", "params": {"changes": {n: "0 mm" for n in squeezes}}})
    if lift:
        steps.append({"command": "solid.move", "params": {"bodies": riders, "translate": [0, 0, lift]}})
    steps.append({"command": "file.save", "params": {"path": str(save), "cache": False}})
    return steps

if __name__ == "__main__":
    for model in (sys.argv[1:] or MODELS):
        design, *_, lift = MODELS[model]
        for stem, dz in ((f"{model}-assembly", 0), (f"{model}-assembly-open", lift)):
            save = encbuild.BUILD_DIR / f"{stem}.sc"
            A.run_commands(commands(model, dz, save), stem, ENCLOSURE / design.OUTPUT)
            print(stem, "ok", save, save.stat().st_size // 1024, "kB")
