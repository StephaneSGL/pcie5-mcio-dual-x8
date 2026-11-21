# Two GPUs on one PCIe x16 slot

I wanted to run two NVIDIA Blackwell GPUs from a single slot on an AMD Ryzen 9000 desktop. The host board plugs into a PCIe 5.0 x16 slot. One MCIO cable runs to each GPU riser. The motherboard and firmware must support x8/x8 bifurcation on that slot to give each GPU eight lanes.

[![Revision A host board between two populated GPU risers, with both MCIO cables connected](docs/images/assembled-system.png)](docs/models/dual-gpu-assembly.glb)

*Revision A, host board in the middle. The board outlines, mounting holes, edge contacts and component positions follow the KiCad layout. Package heights, plugs and cable bends are approximate.* [Download the 3D model](docs/models/dual-gpu-assembly.glb?raw=1)

Revision A is routed. The two links still need a bench test with both GPUs running at Gen5 x8.

## Components and cables

With power off, plug one MCIO 8i cable into each host port. **Use P1 on both risers.** Their P2 sockets stay empty.

[![Host P1 (J2) connects to P1 (J1) on riser A. Host P2 (J3) connects to P1 (J1) on riser B. Each riser has a separate 12 V input at J4.](docs/images/dual-gpu-cabling.svg)](docs/images/dual-gpu-cabling.svg)

Each riser needs a 6-pin PCIe power lead from the PSU at J4. If a GPU has an auxiliary power socket, connect that to the PSU as well.

The specified cable length is 100 mm nominal. Before ordering, check the pinout with the supplier, including the reference clock and reset, and confirm the cable’s Gen5 signal performance. [Cable specification](kicad/lecture/Cable_100_mm_consultation.txt) · [Contact-to-contact pinout](kicad/interface/liaisons_x8x8.csv)

## Board files

| Board | KiCad 9 | Drawings | Assembly |
|:---|:---|:---|:---|
| Host × 1 | [Project](kicad/hote/Hote.kicad_pro) · [Layout](kicad/hote/Hote.kicad_pcb) · [Schematic](kicad/hote/Hote.kicad_sch) | [Copper layers](plans/hote.svg) · [Schematic PDF](docs/schemas/Hote.pdf) | [Parts list](kicad/assemblage/Hote_nomenclature.csv) |
| Riser × 2 | [Project](kicad/recepteur/Recepteur.kicad_pro) · [Layout](kicad/recepteur/Recepteur.kicad_pcb) · [Schematic](kicad/recepteur/Recepteur.kicad_sch) | [Copper layers](plans/recepteur.svg) · [Schematic PDF](docs/schemas/Recepteur.pdf) | [Parts list](kicad/assemblage/Recepteur_nomenclature.csv) |

There are 86 parts to fit. The host has 32 on top and eight underneath. Leave R5 and R6 off. Each riser has 23 parts, all on top, including the full-length GPU slot, both MCIO sockets, the 12 V inlet and the 3.3 V regulator. [Placement drawing](docs/images/populated-boards.svg) · [Pick-and-place files](kicad/assemblage) · [Gerber, drill and assembly files (ZIP)](fabrication/PCB_PCIe_2x8_RevA_CAM_assemblage.zip)

## What’s been checked

Both boards pass the electrical and design rule checks in KiCad 9.0.7, including the check that each PCB matches its schematic. The netlists agree with the cable pinout. Re-exporting each board produced the same 15 Gerber files and two drill files apart from timestamps. [Check reports](kicad/verification) · [Routing report (PDF, in French)](docs/Rapport_technique_routage_PCIe_2x8_RevA.pdf)

Before ordering boards, the fabricator needs to confirm a stackup for the 85 Ω differential pairs. The vias and connector transitions still need review for loss and return paths. On the bench, check the riser power rails under load before fitting either GPU. Then check that both links hold 32 GT/s per lane under traffic. [Fabrication notes](fabrication) · [Revision A review](fabrication/Revision_A.txt) · [Platform setup and link checks](kicad/lecture/platform.md)

<details>
<summary>Track lengths and vias</summary>

[![Host and riser copper at the same scale, with transmit and receive traces overlaid](docs/images/routage-reva.png)](plans/README.md)

| Measurement | Host | One riser |
|:---|---:|---:|
| Track segments, all nets | 1,204 | 1,772 |
| Vias, all nets | 275 | 350 |
| Data trace width | 0.140 mm | 0.150 mm |
| Data vias on the board | 96 | 128 |
| Data via drill / pad diameter | 0.25 / 0.50 mm | 0.30 / 0.55 mm |
| Planar length of one data trace | 22.18 to 34.42 mm | 29.71 to 82.18 mm on P1 |
| Largest planar length mismatch within a pair | 0.0149 mm | < 0.001 mm on P1 |

The host carries 32 data pairs. P1 on each riser carries eight transmit pairs and eight receive pairs. The lengths follow the copper on each layer. To work out propagation delay, include the stackup, vias, connectors and cable. [Measurements by pair](validation/mesures/paires.csv) · [Layer inventory](validation/mesures/couches.csv) · [Measurement summary](validation/mesures/synthese.json)

One spot to inspect in KiCad is edge contact B19 on the host. Select `/HOST_TX1_P` in the Net Inspector and follow it on `F.Cu`. For 8.70 mm, the centerlines of the two traces are more than 0.70 mm apart, reaching 1.00 mm. This is a section to review with the connector mated. [Flagged sections](validation/mesures/troncons_axes_sup_070mm.csv) · [Method and coordinates](validation/Methode.md)

</details>

<details>
<summary>Mounting, clock and reset</summary>

The riser mounting plate is available as a [STEP model](mecanique/Platine_recepteur_alu_2mm.step), a [DXF cutting drawing](mecanique/Platine_recepteur_decoupe_mm.dxf) and a [full-scale PDF template](mecanique/Gabarit_recepteur_MCIO_A4.pdf).

For power-up checks, see the [clock and reset circuit on the host](kicad/hote/HOTE.md) and the [power rails, sequencing and test points on the riser](kicad/recepteur/Etat_recepteur.txt).

</details>

<details>
<summary>Run the design checks</summary>

Install KiCad 9 with its standard libraries. Keep `hote`, `recepteur` and `bibliotheques` together under `kicad/`. From the repository root, run the following commands to measure the tracks, compare the CAM exports and check both netlists.

```sh
mkdir -p build
python3 outils/mesurer_routage.py kicad build/mesures
python3 outils/ecartements.py kicad build/mesures/troncons_axes_sup_070mm.csv
python3 outils/verifier_cam.py
kicad-cli sch export netlist --format kicadxml -o build/hote.xml kicad/hote/Hote.kicad_sch
python3 kicad/interface/verifier_netlist.py hote build/hote.xml J1 J2 J3
kicad-cli sch export netlist --format kicadxml -o build/recepteur.xml kicad/recepteur/Recepteur.kicad_sch
python3 kicad/interface/verifier_netlist.py recepteur build/recepteur.xml J3 J1 J2
```

To regenerate the [eight copper layers](plans/README.md), use Gerbonara 1.5.0. The [PDF report generator](outils/generer_rapport.py) uses ReportLab with Noto Sans and Liberation Serif.

</details>

[Footprint and symbol credits](kicad/licences/Attribution.txt) · [KiCad library license](kicad/licences/CC-BY-SA-4.0.txt)
