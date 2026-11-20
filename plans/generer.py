"""Generate zoomable layer drawings from the project's RS-274X and Excellon files.

Usage: python generer.py path/to/CAM_consultation path/to/plans
Dependency: gerbonara==1.5.0
"""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
import re

from gerbonara import GerberFile, LayerStack, MM
from gerbonara.graphic_objects import Flash, Region

LAYERS = ["F.Cu", *(f"In{i}.Cu" for i in range(1, 7)), "B.Cu"]
PAPER = "#F7F7F2"
INK = "#142D36"
FIELD = "#122C39"
COLORS = {
    "zones": "#536F85", "pads": "#A3B5BD", "other": "#89B6FF",
    "tx": "#FFAC4D", "rx": "#4BE0C4", "vias": "#EDF4E8",
}
LABELS = {
    "zones": "Zone de cuivre", "pads": "Pastille", "other": "Autre piste",
    "tx": "Piste HOST_TX", "rx": "Piste HOST_RX", "vias": "Via",
}
BOARD_DATA = {
    "hote": ("Hote", "Carte hôte", "139,5 × 41,3 mm"),
    "recepteur": ("Recepteur", "Carte réceptrice", "138,3 × 38,8 mm"),
}


def category(obj):
    if isinstance(obj, Region):
        return "zones"
    if isinstance(obj, Flash):
        aperture_function = dict(obj.aperture.attrs or ()).get(".AperFunction", ())
        return "vias" if "ViaPad" in aperture_function else "pads"
    net = obj.attrs.get(".N", ("",))[0]
    match = re.fullmatch(r"/HOST_(RX|TX)\d+_[PN]", net)
    return match.group(1).lower() if match else "other"


def artwork(objects, color):
    return "".join(str(p.to_svg(color, FIELD))
                   for obj in objects for p in obj.to_primitives(unit=MM))


def label(x, y, value, size=15, color=INK, weight=400):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}">{escape(value)}</text>')


def rect(x, y, width, height, color):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{color}"/>'


def svg(width, height, title, content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img">'
            f'<title>{escape(title)}</title>'
            '<style>text{font-family:DejaVu Sans,Arial,sans-serif}.outline path{stroke-width:0.16}</style>'
            f'{rect(0, 0, width, height, PAPER)}{content}</svg>\n')


def legend(y):
    parts = []
    x = 36
    for kind in ("tx", "rx", "other", "pads", "vias", "zones"):
        parts.append(rect(x, y - 11, 15, 15, FIELD))
        parts.append(rect(x + 2, y - 9, 11, 11, COLORS[kind]))
        parts.append(label(x + 20, y + 1, LABELS[kind], 14))
        x += 148
    return "".join(parts)


def read_layer(path, holes, outline):
    layer = GerberFile.open(path)
    groups = defaultdict(list)
    for obj in layer.objects:
        if not obj.polarity_dark:
            raise ValueError(f"New clear-polarity object requires compositing in {path}")
        groups[category(obj)].append(obj)
    # These are positive objects. Draw copper zones beneath the pads and tracks so
    # an electrically joined pad remains visible as a pad in these reading views.
    drawing = "".join(f'<g data-kind="{kind}">{artwork(groups[kind], color)}</g>'
                      for kind, color in COLORS.items())
    drawing += f'<g data-kind="drills">{holes}</g><g class="outline">{outline}</g>'
    return drawing, Counter({key: len(group) for key, group in groups.items()})


def panel(x, y, width, height, bounds, drawing):
    (xmin, ymin), (xmax, ymax) = bounds
    view = f'{xmin - 1.4:.6f} {-ymax - 1.4:.6f} {xmax - xmin + 2.8:.6f} {ymax - ymin + 2.8:.6f}'
    return (rect(x, y, width, height, FIELD) +
            f'<svg x="{x}" y="{y}" width="{width}" height="{height}" viewBox="{view}">'
            f'<g transform="scale(1,-1)" stroke-linecap="round" stroke-linejoin="round">'
            f'{drawing}</g></svg>')


def summary(counts):
    tracks = counts["rx"] + counts["tx"] + counts["other"]
    region = "région" if counts["zones"] == 1 else "régions"
    return f'{tracks} segments tracés  ·  {counts["zones"]} {region} de cuivre'


def render_board(cam, destination, key):
    stem, title, size = BOARD_DATA[key]
    folder = cam / key
    layers = LayerStack.open(folder)
    bounds = layers.board_bounds(unit=MM)
    holes = artwork([*layers.drill_pth.objects, *layers.drill_npth.objects], FIELD)
    outline = artwork(layers.outline.objects, "#CBDFD8")
    drawings = []
    legend_note = "Vue depuis la face composants. Les perçages apparaissent dans la couleur du fond."
    for number, layer in enumerate(LAYERS, start=1):
        source = f'{stem}-{layer.replace(".", "_")}.gbr'
        drawing, counts = read_layer(folder / source, holes, outline)
        drawings.append((layer, drawing, counts))
        page = (rect(0, 0, 1220, 5, "#268A81")
                + label(36, 49, f"{title}   /   {layer}", 29, weight=700)
                + label(36, 79, f"Cuivre {number} sur 8   ·   {size}   ·   {summary(counts)}", 16)
                + panel(28, 99, 1164, 360, bounds, drawing)
                + legend(491) + label(36, 525, legend_note, 14)
                + label(36, 551, f"Source   {source}   +   contours Edge.Cuts et perçages PTH / NPTH", 13))
        name = layer.replace(".", "_")
        target = destination / key / f"{number:02d}-{name}.svg"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(svg(1220, 570, f"{title} – {layer}", page), encoding="utf-8")
    parts = [rect(0, 0, 1220, 5, "#268A81"),
             label(36, 53, f"{title}   /   Les huit couches de cuivre", 32, weight=700),
             label(36, 84, f"PCIe 5.0 x16 vers deux x8   ·   Révision A   ·   {size}", 17),
             legend(121)]
    for i, (layer, drawing, counts) in enumerate(drawings):
        x = 28 + (i % 2) * 593
        y = 156 + (i // 2) * 236
        parts.extend([label(x + 6, y + 14, f"L{i + 1}   {layer}", 19, weight=700),
                      label(x + 158, y + 14, summary(counts), 13),
                      panel(x, y + 29, 571, 181, bounds, drawing)])
    parts.append(label(36, 1110, legend_note, 15))
    (destination / f"{key}.svg").write_text(svg(1220, 1142, f"{title} – huit couches", "".join(parts)), encoding="utf-8")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cam", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    for key in BOARD_DATA:
        render_board(args.cam, args.destination, key)


if __name__ == "__main__":
    main()
