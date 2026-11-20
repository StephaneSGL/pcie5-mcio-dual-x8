# Two GPUs on one PCIe x16 slot

This adapter is designed to connect two **NVIDIA RTX PRO 2000 Blackwell** cards to the top PCIe 5.0 slot on an ASUS TUF GAMING B850-E WIFI. With the Ryzen 9 9900X and the slot set to **x8/x8 bifurcation**, each GPU gets eight lanes over its own MCIO cable.

[![PCIe x16 host board and x8 GPU riser with transmit and receive traces overlaid](docs/images/routage-reva.png)](plans/README.md)

*Both boards are shown at the same scale. The transmit and receive traces are overlaid from the Revision A Gerber files.*

[All eight copper layers](plans/README.md) · [Routing report (PDF, French)](docs/Rapport_technique_routage_PCIe_2x8_RevA.pdf) · [Fabrication files](fabrication)

## The boards

| | Host board | GPU riser |
|:---|:---|:---|
| Quantity for two GPUs | 1 | 2 identical risers |
| Connections | PCIe x16 edge connector and two MCIO 8i ports | Full-length x16 slot operating at x8 in this setup |
| KiCad 9 sources | [Project](kicad/hote/Hote.kicad_pro) · [PCB layout](kicad/hote/Hote.kicad_pcb) · [Schematic](kicad/hote/Hote.kicad_sch) | [Project](kicad/recepteur/Recepteur.kicad_pro) · [PCB layout](kicad/recepteur/Recepteur.kicad_pcb) · [Schematic](kicad/recepteur/Recepteur.kicad_sch) |
| Drawings | [Copper layers](plans/hote.svg) · [Schematic PDF](docs/schemas/Hote.pdf) | [Copper layers](plans/recepteur.svg) · [Schematic PDF](docs/schemas/Recepteur.pdf) |

Run one 100 mm cable from each host port to **P1 on its own riser**. Leave P2 open on both risers. Each riser takes 12 V through a 6-pin PCIe power connector and supplies its GPU through the slot. [Cable pinout](kicad/interface/INTERFACE.md) · [Riser power supply](kicad/recepteur/Etat_recepteur.txt)

## Revision A status

Both layouts are routed. Both projects passed KiCad 9.0.7 electrical and design rule checks, including schematic-to-PCB parity. The netlists match the cable pinout. Regenerating the 15 Gerber files and two drill files for each board reproduced the published files apart from their timestamps. [Verification reports](kicad/verification)

The published ASUS 1804 firmware offers `PCIE X8X8 Mode` for the 9900X. **Running both GPUs simultaneously at PCIe 5.0 x8 still needs a hardware test.** Before fabrication, the board manufacturer needs to confirm the layer stackup for the 85 Ω differential impedance target. Signal loss and return paths also need review at the vias and connectors. On the prototype, the first step is to test the power rails under load, then test both links at 32 GT/s per lane. [BIOS findings](kicad/lecture/Verification_B850E_9900X.txt) · [Pre-fabrication review](fabrication/Revision_A.txt)

<details>
<summary><strong>Inspect the traces and vias in KiCad</strong></summary>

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
