# Deux GPU sur un slot PCIe x16

L’idée est de placer deux **RTX PRO 2000 Blackwell** dans le boîtier en utilisant un seul slot de l’ASUS TUF GAMING B850-E WIFI. Sur cette carte mère, le premier slot PCIe 5.0 peut partager les seize voies du Ryzen 9 9900X en **x8/x8**. Chaque GPU rejoint alors la carte hôte par son propre câble MCIO.

[![Carte hôte PCIe x16 et carte réceptrice GPU x8, avec les pistes d’émission et de réception superposées](docs/images/routage-reva.png)](plans/README.md)

*Les deux cartes à la même échelle. Les pistes d’émission et de réception sont superposées à partir des Gerber de la révision A.*

[Plans des 8 couches](plans/README.md) · [Rapport de routage (PDF)](docs/Rapport_technique_routage_PCIe_2x8_RevA.pdf) · [Dossier de fabrication](fabrication)

## Les deux cartes

| | Carte hôte | Carte réceptrice |
|:---|:---|:---|
| Quantité pour deux GPU | 1 | 2 identiques |
| Connexions | Un peigne PCIe x16, deux sorties MCIO 8i | Un slot au format x16, utilisé en x8 |
| Sources KiCad 9 | [Projet](kicad/hote/Hote.kicad_pro) · [PCB](kicad/hote/Hote.kicad_pcb) · [Schéma](kicad/hote/Hote.kicad_sch) | [Projet](kicad/recepteur/Recepteur.kicad_pro) · [PCB](kicad/recepteur/Recepteur.kicad_pcb) · [Schéma](kicad/recepteur/Recepteur.kicad_sch) |
| Plans à consulter | [Cuivre](plans/hote.svg) · [Schéma PDF](docs/schemas/Hote.pdf) | [Cuivre](plans/recepteur.svg) · [Schéma PDF](docs/schemas/Recepteur.pdf) |

Un câble de 100 mm part de chaque sortie de l’hôte. Brancher chacun sur **P1 de son récepteur** et laisser les deux entrées P2 libres. Chaque récepteur reçoit le 12 V par sa prise PCIe à 6 broches et alimente son GPU par le slot. [Brochage des câbles](kicad/interface/INTERFACE.md) · [Alimentation du récepteur](kicad/recepteur/Etat_recepteur.txt)

## Où en est la révision A ?

Les deux cartes sont routées. Sous KiCad 9.0.7, les contrôles électriques, les règles de routage et la concordance schéma–PCB passent sur les deux projets. Les netlists concordent avec la matrice de câblage. Les 15 Gerber et les deux fichiers de perçage de chaque carte ont été régénérés et comparés aux exports du dépôt. [Rapports de contrôle](kicad/verification)

Le firmware ASUS 1804 publié propose le mode `PCIE X8X8 Mode` pour le 9900X. **L’essai des deux GPU ensemble en PCIe 5.0 x8 reste à faire.** Avant de lancer la fabrication, il faut fixer l’empilage avec l’usine pour viser 85 Ω différentiels, puis vérifier les pertes et les retours de courant aux connecteurs et aux vias. Sur prototype, les premiers essais portent sur les alimentations sous charge, avant de tester les deux liens à 32 GT/s par voie. [Vérification du BIOS](kicad/lecture/Verification_B850E_9900X.txt) · [Revue avant fabrication](fabrication/Revision_A.txt)

<details>
<summary><strong>Examiner les pistes et les vias dans KiCad</strong></summary>

Ouvrir le PCB dans l’éditeur de circuits imprimés, puis sélectionner un réseau dans l’inspecteur pour suivre sa piste d’une pastille à l’autre.

| Mesure sur le PCB | Hôte | Un récepteur |
|:---|---:|---:|
| Segments de piste, tous réseaux | 1 204 | 1 772 |
| Vias, tous réseaux | 275 | 350 |
| Largeur des pistes de données | 0,140 mm | 0,150 mm |
| Vias de données sur la carte | 96 | 128 |
| Perçage / pastille des vias de données | 0,25 / 0,50 mm | 0,30 / 0,55 mm |
| Longueur d’un conducteur de données, en plan | 22,18 à 34,42 mm | 29,71 à 82,18 mm sur P1 |
| Écart de longueur maximal dans une paire, en plan | 0,0149 mm | < 0,001 mm sur P1 |

L’hôte porte 32 paires de données. Sur chaque récepteur, P1 utilise huit paires en émission et huit en réception. Les longueurs du tableau suivent les pistes dans le plan des couches. Pour en déduire un délai de propagation, il faut aussi connaître l’empilage et intégrer les vias, les connecteurs et le câble. [Mesures par paire](validation/mesures/paires.csv) · [Inventaire par couche](validation/mesures/couches.csv) · [Synthèse des mesures](validation/mesures/synthese.json)

Sur l’hôte, on peut par exemple suivre `/HOST_TX1_P` depuis le contact B19 sur la face supérieure (`F.Cu`). Sur 8,70 mm de piste, la distance d’axe à axe au conducteur N le plus proche sur cette couche dépasse 0,70 mm et atteint 1,00 mm. Le seuil sert à repérer la portion à examiner avec le connecteur accouplé. [Tronçons repérés](validation/mesures/troncons_axes_sup_070mm.csv) · [Méthode et coordonnées](validation/Methode.md)

</details>

<details>
<summary><strong>Fichiers d’assemblage, câbles et mécanique</strong></summary>

- **Assemblage** · [Archive Gerber, perçages et assemblage (ZIP)](fabrication/PCB_PCIe_2x8_RevA_CAM_assemblage.zip) · [Nomenclatures et positions des composants](kicad/assemblage)
- **Câbles** · [Spécification des cordons MCIO de 100 mm](kicad/lecture/Cable_100_mm_consultation.txt) · [Matrice de câblage x8/x8](kicad/interface/liaisons_x8x8.csv)
- **Fixation** · [Platine STEP](mecanique/Platine_recepteur_alu_2mm.step) · [Découpe DXF](mecanique/Platine_recepteur_decoupe_mm.dxf) · [Gabarit PDF à l’échelle](mecanique/Gabarit_recepteur_MCIO_A4.pdf)
- **Horloge et reset** · [Distribution côté hôte](kicad/hote/HOTE.md) · [Séquence et points de mesure côté récepteur](kicad/recepteur/Etat_recepteur.txt)

</details>

<details>
<summary><strong>Reproduire les contrôles depuis les sources</strong></summary>

Installer KiCad 9 et ses bibliothèques standard. Conserver les dossiers `hote`, `recepteur` et `bibliotheques` côte à côte dans `kicad/`. Depuis la racine du dépôt, ces commandes recalculent les mesures, comparent les exports CAM et vérifient les deux netlists.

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

Les [plans de cuivre](plans/README.md) se régénèrent avec Gerbonara 1.5.0. Le [rapport PDF](outils/generer_rapport.py) utilise ReportLab et les polices Noto Sans et Liberation Serif.

</details>

[Attribution des empreintes et symboles](kicad/licences/Attribution.txt) · [Licence des bibliothèques KiCad](kicad/licences/CC-BY-SA-4.0.txt)
