"""Platine indépendante pour un récepteur 10Gtek, unités en millimètres."""
from math import isclose, pi
from pathlib import Path

import FreeCAD as App
import Import
import Part

dest = Path(__file__).resolve().parents[1]
step = dest / 'Platine_recepteur_alu_2mm.step'
dxf = dest / 'Platine_recepteur_decoupe_mm.dxf'
length, width, thickness = 158.3, 58.8, 2.0
edge_radius, bore_radius = 2.0, 1.7
outline = [
    (0, 0), (length, 0), (length, width), (0, width),
    (0, 49.8), (35, 49.8), (35, 9), (0, 9),
]
# Lower left of the PCB envelope lies 10 mm inboard along each axis.
pcb_bores = [(32.5, 35), (134.3, 35), (134.3, 24.3),
             (35.5, 4.8), (90.8, 4.8), (134.3, 4.8)]
centres = [(x + 10, y + 10) for x, y in pcb_bores]
centres.extend([(5, 4.5), (length - 5, 4.5),
                (5, width - 4.5), (length - 5, width - 4.5)])
v = App.Vector
wire = Part.makePolygon([v(x, y, 0) for x, y in outline + outline[:1]])
blank = Part.Face(wire).extrude(v(0, 0, thickness))
corners = [e for e in blank.Edges if e.BoundBox.ZLength > thickness - 1e-7]
assert len(corners) == len(outline)
rounded = blank.makeFillet(edge_radius, corners)
solid = rounded
for x, y in centres:
    solid = solid.cut(Part.makeCylinder(bore_radius, thickness + 2, v(x, y, -1)))
assert solid.isValid() and len(solid.Solids) == 1
assert isclose(solid.Volume, rounded.Volume - len(centres) * pi * bore_radius**2 * thickness, abs_tol=1e-5)
doc = App.newDocument('Platine')
part = doc.addObject('Part::Feature', 'Platine')
part.Label = 'Platine pour un recepteur - aluminium 2 mm'
part.Shape = solid
doc.recompute()
Part.export([part], str(step))
bottom = next(f for f in solid.Faces if f.BoundBox.ZMax < 1e-7)
assert len(bottom.Wires) == len(centres) + 1
Import.writeDXFShape(bottom.Wires, str(dxf), 14, False)

# Re-read the exchange files and compare their geometry with the construction.
loaded = Part.read(str(step))
assert len(loaded.Solids) == 1 and loaded.isValid()
assert isclose(loaded.Volume, solid.Volume, abs_tol=1e-4)
assert all(isclose(a, b, abs_tol=1e-7) for a, b in zip(
    (loaded.BoundBox.XLength, loaded.BoundBox.YLength, loaded.BoundBox.ZLength),
    (length, width, thickness)))
hole_faces = [f.Surface for f in loaded.Faces if isinstance(f.Surface, Part.Cylinder)
              and isclose(f.Surface.Radius, bore_radius, abs_tol=1e-6)]
def coords(points):
    return sorted((round(x, 5), round(y, 5)) for x, y in points)
assert coords((c.Center.x, c.Center.y) for c in hole_faces) == coords(centres)

pairs = dxf.read_text(encoding='latin1').splitlines()
rows = [(int(a), b.strip()) for a, b in zip(pairs[::2], pairs[1::2])]
start = rows.index((2, 'ENTITIES')) + 1
end = rows.index((0, 'ENDSEC'), start)
entities = []
for code, value in rows[start:end]:
    if code == 0:
        entities.append((value, {}))
    else:
        entities[-1][1][code] = value
circles = [s for name, s in entities if name == 'CIRCLE']
assert len(circles) == len(centres)
assert all(isclose(float(s[40]), bore_radius, abs_tol=1e-6) for s in circles)
assert coords((float(s[10]), float(s[20])) for s in circles) == coords(centres)
assert sum(t == 'LINE' for t, _ in entities) == 8
assert sum(t == 'ARC' for t, _ in entities) == 8
print('STEP and DXF verified: one solid, ten bores, eight fillets, volume', solid.Volume)
