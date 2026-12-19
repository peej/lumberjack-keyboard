"""Write the JLCPCB assembly files (BOM and CPL) for both variants.

    <KiCad's python3> jlcpcb/export.py

with-usb:    every part below, both sides (USB-C on the back)
without-usb: the same without the USB-C, top side only (much cheaper)
Switches, JST/Molex connectors and the MCU are not included; U1 gets a DIP-28 socket.
"""
import csv
import os
import re

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))

LCSC = {
    "C1": "C2170230", "C2": "C2170230",   # 22pF
    "C3": "C43841",                       # 4.7uF
    "C4": "C84772", "C5": "C84772",       # 100nF
    **{f"D{i}": "C84410" for i in range(1, 61)},   # 1N4148
    "D61": "C7497988", "D62": "C7497988",  # 3.6V zener
    "F1": "C89660",                       # MF-R010
    "J1": "C165948",                      # TYPE-C-31-M-12
    "J2": "C65114",                       # 2x3 header
    "LED1": "C99772", "LED2": "C85161",
    "R1": "C119328", "R7": "C119328", "R8": "C119328",   # 1.5k
    "R2": "C119155", "R3": "C119155",     # 75R
    "R4": "C119202",                      # 10k
    "R5": "C119195", "R6": "C119195",     # 5.1k
    "SW1": "C83205", "SW2": "C83205",
    "U1": "C16653",                       # DIP-28 socket
    "Y1": "C16212",                       # 16MHz
}
COMMENT = {"U1": "DIP-28 socket"}
# JLCPCB rotation = KiCad rotation + offset (checked in JLCPCB's placement preview)
ROT_OFFSET = {"DIP-28_W7.62mm": 270, "Crystal_HC49-4H_Vertical": 90, "LED_D3.0mm": 180,
              "TYPE-C-31-M-12": 180}


def parts():
    board = pcbnew.LoadBoard(os.path.join(HERE, "..", "lumberjack.kicad_pcb"))
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref not in LCSC:
            continue
        name = str(fp.GetFPID().GetLibItemName())
        pads = list(fp.Pads())
        if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for p in pads):
            pos = fp.GetPosition()
            x, y = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
        else:   # through-hole: centre of the pads (KiCad's origin is pad 1)
            x = pcbnew.ToMM(sum(p.GetPosition().x for p in pads) / len(pads))
            y = pcbnew.ToMM(sum(p.GetPosition().y for p in pads) / len(pads))
        yield dict(ref=ref, value=COMMENT.get(ref, fp.GetValue()), fp=name,
                   side="Bottom" if fp.IsFlipped() else "Top",
                   rot=(fp.GetOrientationDegrees() + ROT_OFFSET.get(name, 0)) % 360, x=x, y=-y)


def write(variant, rows):
    out = os.path.join(HERE, variant)
    os.makedirs(out, exist_ok=True)
    groups = {}
    for r in rows:
        g = groups.setdefault((LCSC[r["ref"]], r["fp"]), ([], []))
        g[0].append(r["ref"])
        if r["value"] not in g[1]:
            g[1].append(r["value"])
    with open(os.path.join(out, "lumberjack-bom.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (lcsc, fp), (refs, values) in groups.items():
            w.writerow(["/".join(values), ",".join(refs), fp, lcsc])
    with open(os.path.join(out, "lumberjack-cpl.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in rows:
            w.writerow([r["ref"], f"{r['x']:.4f}mm", f"{r['y']:.4f}mm", r["side"], f"{r['rot']:g}"])


rows = sorted(parts(), key=lambda r: (re.sub(r"\d", "", r["ref"]), int(re.sub(r"\D", "", r["ref"]))))
write("with-usb", rows)
write("without-usb", [r for r in rows if r["ref"] != "J1"])
