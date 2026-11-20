# Two GPUs on one PCIe x16 slot

The goal is to run two **NVIDIA Blackwell GPUs** from one PCIe 5.0 x16 slot on a system with an **AMD Ryzen 9000 series desktop CPU**. The motherboard and firmware must support **x8/x8 bifurcation** on that slot. Each GPU then gets eight lanes over its own MCIO cable.

[![3D assembly showing a populated host board and two populated GPU risers joined by two MCIO cables](docs/images/assembled-system.png)](docs/models/dual-gpu-assembly.glb)

*The host board sits between two identical GPU risers. Each colored cable connects one host port to P1 on a riser.*

[Components and cables](#components-and-cables) · [All eight copper layers](plans/README.md) · [Routing report (PDF, French)](docs/Rapport_technique_routage_PCIe_2x8_RevA.pdf) · [Fabrication files](fabrication)

## The boards

| | Host board | GPU riser |
|:---|:---|:---|
| Quantity for two GPUs | 1 | 2 identical risers |
| Connections | PCIe x16 edge connector and two MCIO 8i ports | Full-length x16 slot operating at x8 in this setup |
| KiCad 9 sources | [Project](kicad/hote/Hote.kicad_pro) · [PCB layout](kicad/hote/Hote.kicad_pcb) · [Schematic](kicad/hote/Hote.kicad_sch) | [Project](kicad/recepteur/Recepteur.kicad_pro) · [PCB layout](kicad/recepteur/Recepteur.kicad_pcb) · [Schematic](kicad/recepteur/Recepteur.kicad_sch) |
| Drawings | [Copper layers](plans/hote.svg) · [Schematic PDF](docs/schemas/Hote.pdf) | [Copper layers](plans/recepteur.svg) · [Schematic PDF](docs/schemas/Recepteur.pdf) |

## Components and cables

[Download the 3D assembly (GLB)](docs/models/dual-gpu-assembly.glb?raw=1) to rotate the boards and inspect either side. Board outlines, mounting holes, edge contacts, and component positions come from the layout. Package heights, plug shapes, and cable bends are illustrative. The model shows the adapter and its two data cables. The wiring diagram below also shows the power connections and GPU slots.

The assembly calls for **86 fitted components** across three boards. The host carries 32 parts on top and eight underneath. Each of the two identical risers carries 23 on top, including the GPU slot, both MCIO sockets, the 12 V inlet, and the 3.3 V regulator. R5 and R6 on the host are left unpopulated. [Component placement drawing](docs/images/populated-boards.svg) · [Host bill of materials](kicad/assemblage/Hote_nomenclature.csv) · [Riser bill of materials](kicad/assemblage/Recepteur_nomenclature.csv) · [Pick-and-place files](kicad/assemblage)

[![Two MCIO cables connect the host to P1 on separate risers. Each riser has its own 12 V power input.](docs/images/dual-gpu-cabling.svg)](docs/images/dual-gpu-cabling.svg)

Connect host **P1** to **P1 on riser A**, and host **P2** to **P1 on riser B**. Leave P2 open on both risers. Each riser takes 12 V through its own 6-pin PCIe power input, J4. If the GPU requires auxiliary power, its power connector needs a separate connection to the PSU.

The two MCIO 8i cables are specified at **100 mm nominal**. The cable supplier still needs to confirm the contact mapping, including the reference clock and reset, and signal performance for the selected cable. [Cable specification](kicad/lecture/Cable_100_mm_consultation.txt) · [Contact-to-contact wiring table](kicad/interface/liaisons_x8x8.csv) · [Riser power supply](kicad/recepteur/Etat_recepteur.txt)

## Revision A status

Both layouts are routed. Both projects passed KiCad 9.0.7 electrical and design rule checks, including schematic-to-PCB parity. The netlists match the cable pinout. Regenerating the 15 Gerber files and two drill files for each board reproduced the published files apart from their timestamps. [Verification reports](kicad/verification)

**Running both GPUs simultaneously at PCIe 5.0 x8 still needs a hardware test.** Before fabrication, the board manufacturer needs to confirm the layer stackup for the 85 Ω differential impedance target. Signal loss and return paths also need review at the vias and connectors. On the prototype, the first step is to test the power rails under load, then test both links at 32 GT/s per lane. [Platform setup and link checks](kicad/lecture/platform.md) · [Pre-fabrication review](fabrication/Revision_A.txt)

<details>
<summary><strong>Inspect the traces and vias in KiCad</strong></summary>

[![PCIe x16 host board and x8 GPU riser with transmit and receive traces overlaid](docs/images/routage-reva.png)](plans/README.md)

*Both boards are shown at the same scale. The transmit and receive traces are overlaid from the Revision A Gerber files.*

Open a board in the PCB Editor and select a net in the Net Inspector to follow its route from pad to pad.

| Layout measurement | Host board | One GPU riser |
|:---|---:|---:|
| Track segments, all nets | 1,204 | 1,772 |
| Vias, all nets | 275 | 350 |
| Data trace width | 0.140 mm | 0.150 mm |
| Data vias on the whole board | 96 | 128 |
| Data via drill / pad diameter | 0.25 / 0.50 mm | 0.30 / 0.55 mm |
| Planar length of one data trace | 22.18–34.42 mm | 29.71–82.18 mm on P1 |
| Maximum planar length mismatch within a pair | 0.0149 mm | < 0.001 mm on P1 |

The host board carries 32 data pairs. Each riser uses eight transmit pairs and eight receive pairs on P1. The lengths above follow the traces in the plane of each copper layer. Calculating propagation delay also requires the stackup and the delays through the vias, connectors, and cable. [Per-pair measurements](validation/mesures/paires.csv) · [Layer inventory](validation/mesures/couches.csv) · [Measurement summary](validation/mesures/synthese.json)

On the host board, follow `/HOST_TX1_P` from edge contact B19 on the top layer (`F.Cu`). Over an 8.70 mm stretch, the centerline spacing to its partner trace on that layer exceeds 0.70 mm and reaches 1.00 mm. The threshold flags this part of the route for review with the connector mated. [Flagged sections](validation/mesures/troncons_axes_sup_070mm.csv) · [Method and coordinates](validation/Methode.md)

</details>

<details>
<summary><strong>Assembly files, cables, and mounting</strong></summary>

- **Assembly** · [Gerber, drill, and assembly files (ZIP)](fabrication/PCB_PCIe_2x8_RevA_CAM_assemblage.zip) · [Bills of materials and component placement files](kicad/assemblage)
- **Cables** · [100 mm MCIO cable specification](kicad/lecture/Cable_100_mm_consultation.txt) · [x8/x8 wiring matrix](kicad/interface/liaisons_x8x8.csv)
- **Mounting** · [Mounting plate (STEP)](mecanique/Platine_recepteur_alu_2mm.step) · [Cutting drawing (DXF)](mecanique/Platine_recepteur_decoupe_mm.dxf) · [Full-scale template (PDF)](mecanique/Gabarit_recepteur_MCIO_A4.pdf)
- **Clock and reset** · [Host-side distribution](kicad/hote/HOTE.md) · [Riser sequencing and test points](kicad/recepteur/Etat_recepteur.txt)

</details>

<details>
<summary><strong>Reproduce the checks from source</strong></summary>

Install KiCad 9 and its standard libraries. Keep the `hote`, `recepteur`, and `bibliotheques` directories together under `kicad/`. From the repository root, run these commands to recalculate the routing measurements, compare the CAM exports, and check both netlists.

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

The [copper layer drawings](plans/README.md) can be regenerated with Gerbonara 1.5.0. The [PDF report generator](outils/generer_rapport.py) uses ReportLab and the Noto Sans and Liberation Serif fonts.

</details>

[Footprint and symbol credits](kicad/licences/Attribution.txt) · [KiCad library license](kicad/licences/CC-BY-SA-4.0.txt)
