# Interconnexion des deux branches PCIe x8

## Convention électrique du projet

Le port P1 de l’hôte transporte les voies CPU 0 à 7 vers le premier récepteur. Le port P2 transporte les voies 8 à 15 vers le second. Chaque récepteur utilise son entrée primaire et présente les voies 0 à 7 sur son slot mécanique x16. Ce montage nécessite deux ports racines x8 fournis par la plateforme. Le modèle exact de carte mère, le processeur, le BIOS et le partage de lignes avec les ports M.2 déterminent leur disponibilité.

[liaisons_x8x8.csv](liaisons_x8x8.csv) décrit chaque contact des deux câbles, jusqu’aux numéros A/B des contacts PCIe CEM. La polarité suit le sens CPU→carte ou carte→CPU. Par exemple, la voie CPU 8 positive en émission part du doigt B50 de l’hôte, rejoint le contact B2 de P2, ressort sur A2 du récepteur B et atteint B14 de son slot, la voie locale 0. Pour la réception sur la même voie, le trajet inverse va de A16 du slot vers B2 de son MCIO, A2 du MCIO hôte, puis A52 de l’hôte. Les deux rangées de données suivent les affectations publiées d’Opsero et de HighPoint. [Table hôte et périphérique Opsero](https://docs.opsero.com/op103/datasheet/detailed-description/) · [Table 3 du récepteur HighPoint](https://download.highpoint-tech.com/www/HighPoint-Download/Document/Guide/User%20Guide/MCIO-PCIEX16-G5_UserGuide_v1.00_25_10_09.pdf)

| Fonction par branche | Hôte MCIO | Récepteur MCIO | Destination ou règle |
|---|---|---|---|
| 8 paires CPU→carte | Rangée B | Rangée A | Données, 8 paires |
| 8 paires carte→CPU | Rangée A | Rangée B | Données, 8 paires |
| Horloge commune 100 MHz + / − | A11 / A12 | B11 / B12 | A13 / A14 du slot, une sortie d’horloge indépendante par branche |
| Réinitialisation active bas | B11 | A11 | A11 du slot après qualification des alimentations locales |
| Présence du lien câblé | B12 | A12 | Fonction facultative, indépendante du pont A1–B81 du bord PCIe hôte |
| SMBus horloge / données | B8 / B9 | A8 / A9 | Fonctions facultatives, CEM B5 / B6 |
| Réveil WAKE# | A9 | B9 | Fonction facultative, CEM B11 |
| Masse | 26 contacts par connecteur | 26 contacts par connecteur | Retours de signal, blindages selon le fabricant du câble |

Les contacts marqués `RESERVE` dans le CSV sont libres pour cette conception. D’autres appareils MCIO utilisent certains de ces contacts pour l’alimentation, la gestion ou une deuxième horloge. Le CSV décrit le trajet visé des options même si le schéma ne les équipe pas. Le signal CEM CLKREQ# (B12) et le signal CEM WAKE# (B11) assurent deux fonctions distinctes. Toute utilisation de la veille exige une alimentation auxiliaire et une logique de gestion compatibles. [PCI-SIG CEM](https://pcisig.com/specification-overview/pci-express-cem) · [Connecteur mécanique SFF-TA-1016, édition 1.3](https://members.snia.org/document/dl/33768)

## Rejouer le contrôle électrique des schémas

Depuis la racine de ce dossier de projet, avec KiCad 9 et Python 3 installés, les commandes suivantes créent deux netlists temporaires et vérifient les connexions à partir des numéros des broches. Le contrôle ne dépend pas du nom des nets dessiné sur le schéma.

```sh
kicad-cli sch export netlist --format kicadxml -o hote-controle.xml hote/Hote.kicad_sch
kicad-cli sch export netlist --format kicadxml -o recepteur-controle.xml recepteur/Recepteur.kicad_sch
python3 interface/verifier_netlist.py hote hote-controle.xml J1 J2 J3
python3 interface/verifier_netlist.py recepteur recepteur-controle.xml J3 J1 J2
```

À l’export de la révision d’étude, chaque projet satisfait les contrôles des 64 trajets de données passifs et des 52 contacts de masse de ses deux embases MCIO. Sur le récepteur, 32 de ces trajets sont ceux de l’entrée secondaire destinée aux voies 8 à 15. Cette entrée reste débranchée sur les deux récepteurs en mode x8/x8. Le contrôle compare aussi les six départs horloge et reset de l’hôte, leur séparation, le pont de présence du peigne PCIe, puis le chemin de ces signaux sur le récepteur. Les broches des tampons sont vérifiées selon les tableaux fabricants. Une inversion volontaire de deux contacts dans une copie d’essai de la netlist provoque le rejet des deux trajets concernés. [TI LMKDB1102, tableau 5-6](https://www.ti.com/lit/ds/symlink/lmkdb1102.pdf) · [TI SN74LVC2G17](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf) · [TI TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf) · [TI SN74LVC1G08](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf)

## Routage du récepteur

Les deux groupes de huit voies et l’horloge du connecteur primaire sont routés. Les 33 paires utilisent des pistes de 0,15 mm, un espacement nominal de 0,24 mm dans les tronçons couplés, puis des épanouissements au voisinage des pastilles et des vias. Chaque conducteur présente deux vias traversants Ø 0,55 mm, percés à 0,30 mm. Les tronçons de signal utilisent In2.Cu, In5.Cu, B.Cu et la partie droite d’In4.Cu, hors de la zone +12 V. Les départs aux deux connecteurs sont sur F.Cu. Le tracé le plus long mesure 88,62 mm en projection sur les couches. L’écart géométrique entre P et N d’une même paire reste inférieur à 0,001 mm dans la CAO. [Mesures individuelles](longueurs_recepteur.csv)

Le délai électrique dépend aussi des couches, des épanouissements, des coudes de compensation, des traversées et des contacts. Les portions significativement découplées, les détours les plus longs et les tronçons de fûts de via inutilisés aux transitions vers les couches internes demandent une revue avec l’usine et des modèles de canal. Les longueurs géométriques n’apportent pas de valeur garantie de skew électrique ni de marge à 32 GT/s. L’écart de propagation entre voies et les chemins de retour au changement de couche sont à inclure dans l’analyse. [Texas Instruments, recommandations Gen5](https://www.ti.com/lit/an/snla426/snla426.pdf)

## Câbles et contrôle à réception

| Référence | Longueur | Évidence exploitable |
|---|---:|---|
| Supermicro CBL-MCIO-1210M5 | 100 mm annoncés | Référencé en option NVMe PCIe 5.0, 85 Ω, deux fiches droites. Obtenir le dessin électrique ou vérifier l’échantillon avant branchement. [Nomenclature Supermicro](https://www.supermicro.com/en/products/system/MP/2U/SYS-241H-TNRTTP) |
| Molex 2150711400 | 150 ± 10 mm | Option si le chemin mécanique accepte cette longueur. Le plan donne 85 Ω, Gen5 et la table de câblage Aᵢ↔Bᵢ. Les masses sont communes sur la palette du câble. [Dessin Molex, feuilles 1 et 2](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/215/215071/2150711403_sd.pdf) |
| 10Gtek CAB-MCIO/MCIO-8i-P0.2M-11-85 | 200 mm nominaux | Référence de comparaison hors de la plage de longueur demandée. La feuille 2 indique le croisement des rangées à indice identique. [Dessin 10Gtek ZL7328027](https://doc.10gtek.com/file/file/20240829/fc6a7193231c647520a6e3b0a62863fc.pdf) |

La longueur utile se mesure suivant la convention entre repères du fabricant. Vérifier le chemin réel, les deux coques, le rayon de courbure du câble et l’accès aux loquets. Une mesure d’écartement entre PCB ne détermine pas à elle seule la longueur à commander.

1. Débrancher le câble aux deux extrémités. Utiliser deux cartes de test repérées A1…B37, ou un testeur de faisceaux muni d’embases compatibles. Court-circuiter momentanément les deux pointes du multimètre en mode ohmmètre pour relever la résistance résiduelle des cordons.
2. Tester chaque contact hors masse de la fiche hôte contre le contact opposé indiqué dans le CSV, puis balayer les autres contacts et la masse. Attendre une faible résistance sur le trajet prévu et un circuit ouvert sur les autres. En contrôle de lot, appliquer les limites de résistance de conducteur et d’isolement du fabricant, en incluant le montage de test.
3. Vérifier que toutes les masses prévues reviennent à la masse du câble. Plusieurs contacts de masse peuvent présenter une continuité entre eux. Enregistrer la référence, la révision, le lot et la cartographie mesurée. Un multimètre détecte les erreurs de câblage mais ne mesure ni l’impédance différentielle ni les pertes à 16 GHz.

## Conditions électriques à vérifier sur les cartes complètes

- **Horloge et reset.** Distribuer l’horloge commune provenant de la carte mère au moyen d’un tampon PCIe compatible Gen5 et SSC. Adapter la terminaison à l’étage de sortie sélectionné, au câble et à l’entrée de l’équipement. Sur chaque récepteur, comparer au démarrage la montée des rails locaux, l’horloge et PERST#. Le tableau 2-7 CEM 5.0 fixe un minimum de 100 ms entre la stabilisation des rails et la libération du reset, ainsi que 100 µs entre la stabilisation de REFCLK et cette libération. Vérifier aussi un reset à chaud, la coupure d’un rail et l’absence de réalimentation par les E/S lorsque le récepteur est éteint. [PCI-SIG CEM](https://pcisig.com/specification-overview/pci-express-cem)
- **Puissance.** Chaque récepteur doit fournir localement le +12 V et le +3,3 V du slot à partir d’une alimentation dimensionnée. Aucun conducteur de puissance ne traverse les MCIO du projet. Pour la classe 75 W, les limites CEM du slot sont 5,5 A sur +12 V, 3 A sur +3,3 V et 75 W combinés après configuration. Le guide Intel donne pour la prise auxiliaire PCIe 2×3 une puissance soutenue de 75 W et un courant maximal de 6,75 A efficaces. À 12 V nominal, 75 W correspondent à 6,25 A. Les pertes du convertisseur et du cuivre réduisent la puissance disponible au slot. Dimensionner le connecteur, le cuivre et la protection pour la charge retenue, avec marge au minimum de tension, puis valider les transitoires et l’échauffement. Le B10 du slot est le +3,3 Vaux distinct, à laisser ouvert si cette fonctionnalité est absente. [PCI-SIG CEM, tableaux 4-1 à 4-4](https://pcisig.com/specification-overview/pci-express-cem) · [Intel, spécification 2×3, tableau 3-5](https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.1/pcie-aic-auxiliary-power-connectors/)
- **Routage et intégrité du signal.** Obtenir l’empilage et les tolérances de l’usine pour calculer la géométrie 85 Ω des paires de données. Modéliser les sorties des connecteurs, les vias, les changements de plans, la diaphonie et les pertes du chemin CPU–carte en incluant la carte mère et la carte d’extension. Le Gen5 en NRZ atteint 32 GT/s, soit 16 GHz à Nyquist. Conserver les condensateurs de liaison au niveau des émetteurs d’origine dans cette interconnexion transparente. Des composants en série supplémentaires exigent une nouvelle analyse du canal. [Texas Instruments, High-Speed PCB Layout for PCIe Gen 5](https://www.ti.com/lit/an/snla426/snla426.pdf)
- **Prototype.** Contrôler séparément les alimentations des deux slots avec une charge électronique avant d’insérer les cartes. Monter ensuite l’ensemble hors tension et rechercher deux périphériques indépendants après bifurcation x8/x8. Sous Linux, relever pour chaque périphérique et son port amont les champs `LnkCap` et `LnkSta` avec `lspci -vv -s <BDF>`. Avec des appareils capables de Gen5 x8, vérifier `32GT/s` et `Width x8` sous trafic dans les deux sens, les redémarrages et l’évolution des compteurs AER. Le passage d’un essai système apporte une preuve sur cet assemblage. La marge de fabrication demande en plus des mesures de canal et une qualification du lot.
