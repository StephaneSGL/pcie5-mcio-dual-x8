# Routage PCIe 5.0 x16 vers deux GPU x8 par MCIO

**Révision A · KiCad 9 · deux circuits imprimés à huit couches.** La carte hôte reprend les seize voies du slot PCIe de la carte mère. Chaque sortie MCIO transporte huit voies vers le port P1 d’un récepteur alimenté. Le montage visé utilise deux NVIDIA RTX PRO 2000 Blackwell, une ASUS TUF GAMING B850-E WIFI et un Ryzen 9 9900X.

[Rapport de routage (PDF)](docs/Rapport_technique_routage_PCIe_2x8_RevA.pdf) · [Ouvrir le PCB hôte](kicad/hote/Hote.kicad_pcb) · [Ouvrir le PCB récepteur](kicad/recepteur/Recepteur.kicad_pcb) · [Archive CAM et assemblage](fabrication/PCB_PCIe_2x8_RevA_CAM_assemblage.zip)

## Voir les pistes

| Carte hôte | Carte réceptrice |
|:---|:---|
| [![Huit couches cuivre du circuit hôte](plans/hote.svg)](plans/hote.svg) | [![Huit couches cuivre du circuit récepteur](plans/recepteur.svg)](plans/recepteur.svg) |
| [Atlas hôte](plans/hote.svg) · [Couches séparées](plans/README.md) · [Gerber par couche](kicad/CAM_consultation/hote) · [Schéma électrique](docs/schemas/Hote.pdf) | [Atlas récepteur](plans/recepteur.svg) · [Couches séparées](plans/README.md) · [Gerber par couche](kicad/CAM_consultation/recepteur) · [Schéma électrique](docs/schemas/Recepteur.pdf) |

Les atlas sont tirés des Gerber de la révision A. Pour suivre un conducteur jusqu’à ses pastilles, ouvrir le fichier de carte dans l’éditeur PCB de KiCad, sélectionner son net dans l’inspecteur et afficher les couches voulues. Le fichier CSV des paires donne les noms des nets et les longueurs à comparer. [Mesures par paire](validation/mesures/paires.csv) · [Inventaire par couche](validation/mesures/couches.csv)

## Géométrie mesurée sur les fichiers KiCad

| | Hôte | Un récepteur |
|---|---:|---:|
| Segments de piste, tous nets | 1 204 | 1 772 |
| Vias, tous nets | 275 | 350 |
| Largeur des pistes de données | 0,140 mm | 0,150 mm |
| Vias de données, sur la carte complète | 96 | 128 |
| Perçage / diamètre de pastille des vias de données | 0,25 / 0,50 mm | 0,30 / 0,55 mm |
| Longueur planaire d’un conducteur DATA | 22,18 à 34,42 mm | 29,71 à 82,18 mm sur P1 actif |
| Écart P/N planaire maximal | 0,0149 mm | < 0,001 mm sur P1 actif |

L’hôte porte 32 paires de données pour ses seize voies. Chaque récepteur possède les pistes de ses deux prises MCIO. Dans ce montage, 16 de ses paires de données sont actives, soit les huit paires TX et huit paires RX de P1. Les longueurs suivent les axes des segments. Le délai dans les vias, les connecteurs et le câble, ainsi que la propagation propre à chaque couche, doivent être établis pour convertir ces longueurs en décalage temporel. [Mesures et empreintes SHA-256 des PCB](validation/mesures/synthese.json) · [Brochage des deux branches](kicad/interface/liaisons_x8x8.csv)

### Un tronçon à examiner sur la carte hôte

Sur `/HOST_TX1_P`, couche F.Cu, le trajet près du peigne va approximativement de (168,00 ; 114,35) à (168,71 ; 105,75) mm dans le repère KiCad. Sur **8,70 mm** de piste, la distance entre son axe et le conducteur N le plus proche sur cette même couche dépasse le seuil de repérage de **0,70 mm** et atteint **1,00 mm**. La mesure est échantillonnée avec un pas maximal de 0,10 mm et exclut les pastilles. Ce seuil a été choisi pour retrouver le tronçon dans KiCad. Sur la même piste, la sortie du doigt B19 parcourt environ 2,87 mm au-delà du bord de la pastille avant de rejoindre l’emprise des zones de masse internes. La transition doit être étudiée avec son connecteur de carte mère accouplé. L’incidence sur le signal dépend des plans, de l’empilage et des transitions. [Liste des tronçons](validation/mesures/troncons_axes_sup_070mm.csv) · [Méthode de mesure](validation/Methode.md)

## Connexions et alimentation

```text
Slot CPU PCIe 5.0 x16 → carte hôte
  P1 → câble MCIO 8i → récepteur A / P1 → slot PCIe → RTX A
  P2 → câble MCIO 8i → récepteur B / P1 → slot PCIe → RTX B
```

Les entrées P2 des deux récepteurs restent libres dans la configuration x8/x8. Chaque récepteur reçoit son 12 V par une prise PCIe 6 broches et alimente la carte graphique par son slot. Les sources détaillent la distribution de REFCLK, la séquence de PERST# et le convertisseur 3,3 V. [Carte hôte](kicad/hote/HOTE.md) · [Récepteur et points de mesure](kicad/recepteur/Etat_recepteur.txt) · [Réglage x8/x8 vérifié dans le firmware ASUS 1804](kicad/lecture/Verification_B850E_9900X.txt)

## Contrôles et état matériel

- Les deux schémas et les deux PCB ont passé les contrôles ERC/DRC et de parité dans KiCad 9.0.7. Les deux netlists ont été vérifiées contre la matrice de continuité. [Rapports de vérification](kicad/verification)
- Les exports ont été régénérés à partir des PCB. Pour chaque carte, les 15 Gerber et les deux fichiers Excellon reproduisent les fichiers de référence après exclusion des lignes d’horodatage. [Script du contrôle CAM](outils/verifier_cam.py)
- L’objectif est de 85 Ω différentiels sur les données et de 32 GT/s par voie. Les fichiers de la révision A ne spécifient pas l’empilage diélectrique complet. Avant fabrication, il reste à fixer cet empilage avec l’usine et à caractériser les transitions, les pertes et les retours de courant. Une fois les cartes montées, les rails sous charge et les deux liens Gen5 x8 simultanés doivent être vérifiés sur le matériel. [Conditions de revue technique](fabrication/Revision_A.txt)

## Utiliser les sources

| Besoin | Fichiers |
|---|---|
| Modifier les schémas, les pistes, les placements | [Projet hôte](kicad/hote/Hote.kicad_pro) · [Projet récepteur](kicad/recepteur/Recepteur.kicad_pro) · [Bibliothèques partagées](kicad/bibliotheques) |
| Lire le dossier d’assemblage | [Nomenclatures et positions](kicad/assemblage) · [Gerber et perçages](kicad/CAM_consultation) |
| Étudier la fixation | [Platine STEP](mecanique/Platine_recepteur_alu_2mm.step) · [Plan de découpe DXF](mecanique/Platine_recepteur_decoupe_mm.dxf) · [Gabarit à l’échelle](mecanique/Gabarit_recepteur_MCIO_A4.pdf) |
| Vérifier le câblage | [Matrice contact à contact et méthode](kicad/interface/INTERFACE.md) · [Spécification du câble de 100 mm](kicad/lecture/Cable_100_mm_consultation.txt) |

Ouvrir les projets avec KiCad 9 et ses bibliothèques standard installées. Garder les répertoires hote, recepteur et bibliotheques côte à côte. Depuis la racine du dépôt, les commandes suivantes relancent les mesures de piste, la comparaison CAM et les contrôles des schémas.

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

Les [plans Gerber](plans/README.md) se régénèrent avec Gerbonara 1.5.0. Le [générateur du rapport](outils/generer_rapport.py) utilise ReportLab et les polices Noto Sans et Liberation Serif.

[Attributions des empreintes et symboles](kicad/licences/Attribution.txt) · [Licence des bibliothèques KiCad](kicad/licences/CC-BY-SA-4.0.txt)
