#!/usr/bin/env python3
"""Réexporte la révision avec KiCad 9.0.7 et compare les Gerber et les perçages."""
import argparse
import difflib
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
COPPER = ["F.Cu", *(f"In{i}.Cu" for i in range(1, 7)), "B.Cu"]
LAYERS = COPPER + ["F.Mask", "B.Mask", "F.Silkscreen", "B.Silkscreen",
                   "F.Paste", "B.Paste", "Edge.Cuts"]
DATE_HEADERS = ("%TF.CreationDate,", "G04 Created by KiCad (PCBNEW ",
                "; DRILL file {KiCad ", "; #@! TF.CreationDate,")


def payload(path):
    """Seuls les quatre types de lignes de datation sont exclus."""
    return [line for line in path.read_text(encoding="utf-8").splitlines()
            if not line.startswith(DATE_HEADERS)]


def verify(role, name, folder, cli):
    source = folder / "kicad" / role / f"{name}.kicad_pcb"
    actual = folder / "exports" / role
    actual.mkdir(parents=True)
    reference = ROOT / "kicad" / "CAM_consultation" / role
    subprocess.run([cli, "pcb", "export", "gerbers", "--layers", ",".join(LAYERS),
                    "--no-protel-ext", "-o", str(actual), str(source)], check=True)
    subprocess.run([cli, "pcb", "export", "drill", "--format", "excellon",
                    "--excellon-units", "mm", "--excellon-separate-th",
                    "-o", str(actual), str(source)], check=True)

    for suffix, expected in [("gbr", 15), ("drl", 2)]:
        files = sorted(reference.glob(f"*.{suffix}"))
        generated = sorted(actual.glob(f"*.{suffix}"))
        if len(files) != expected or [p.name for p in files] != [p.name for p in generated]:
            raise SystemExit(f"{role} : fichiers {suffix} absents ou supplémentaires")
        for old, new in zip(files, generated):
            first, second = payload(old), payload(new)
            if first != second:
                diff = difflib.unified_diff(first, second, str(old), str(new), n=1)
                print("\n".join(line.rstrip() for _, line in zip(range(12), diff)))
                raise SystemExit(f"{role} : écart dans {old.name}")
    print(f"{name} : 15 Gerber et 2 perçages identiques aux fichiers de référence, hors dates.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad-cli", default="kicad-cli", help="Exécutable KiCad 9.0.7")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(ROOT / "kicad", work / "kicad")
        for role, name in [("hote", "Hote"), ("recepteur", "Recepteur")]:
            verify(role, name, work, args.kicad_cli)
