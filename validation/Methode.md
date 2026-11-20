# Mesure des pistes PCIe sur les PCB KiCad

Les deux scripts Python 3 utilisent la bibliothèque standard. Ils lisent les fichiers natifs KiCad 9 et produisent des CSV en millimètres. Exécuter les commandes depuis la racine du dépôt.

```sh
python3 outils/mesurer_routage.py kicad build/mesures
python3 outils/ecartements.py kicad build/mesures/troncons_axes_sup_070mm.csv
```

## Longueurs et vias

Le programme additionne les longueurs euclidiennes des axes des segments de cuivre pour chaque net. Le calcul porte sur les huit couches et exclut la composante verticale des vias, l’intérieur des pads, les connecteurs et les câbles. La colonne d’écart P/N donne la valeur absolue de la différence entre les deux sommes. Sur un net comportant une dérivation, la somme couvre toutes les branches. Les deux PCB ne comportent aucun arc de piste. Le script s’interrompt si une révision future en comporte.

Un via est décompté une seule fois. Les tableaux décrivent les vias de ce type, les perçages métallisés des composants apparaissent séparément dans les fichiers de fabrication. Les zones de cuivre sont identifiées sur leur couche par le net. La continuité locale du plan de référence sous chaque piste reste à contrôler sur son remplissage réel.

## Distances géométriques

Les statistiques d’écartement prennent leurs échantillons au centre d’intervalles de longueur au plus égale à 0,25 mm le long de chaque conducteur P puis N. Chaque échantillon représente la longueur de son intervalle. Sa valeur est la distance minimale au segment de la piste conjuguée le plus proche sur la même couche, d’axe à axe. Les percentiles portent sur les intervalles où une piste conjuguée est présente sur cette couche. Les pads, vias et largeurs de cuivre sont exclus du calcul de distance. Sur deux tronçons parallèles de largeur identique, l’écart entre bords vaut la distance entre axes diminuée d’une largeur de piste. Près des sorties de pads et des changements d’angle, la direction de la distance minimale peut varier.

Le second programme assemble les segments contigus d’un net sur une même couche. Il mesure les tronçons continus dont la distance du milieu de chaque intervalle à la piste conjuguée dépasse 0,70 mm. La résolution par défaut est de 0,10 mm le long du tracé, avec un intervalle résiduel fractionné en parties égales. Le seuil est un repère de revue visuelle. Un changement de couche interrompt le tronçon. Les coordonnées de début et de fin correspondent aux limites des intervalles échantillonnés. Pour modifier les deux paramètres, passer `--seuil` et `--pas`.

Les distances et les longueurs servent à cibler les transitions à extraire et les zones à examiner sur les plans. La vitesse de propagation, l’impédance différentielle et les pertes à 16 GHz demandent les diélectriques et cuivres du fabricant, les modèles des transitions et les mesures du canal assemblé.

## Lecture de la révision A

- Les 64 conducteurs DATA de l’hôte sont actifs. Au niveau d’un récepteur en x8/x8, seuls les 32 conducteurs DATA de P1, correspondant aux voies locales 0–7, appartiennent à la branche câblée. P2 est monté et son cuivre est présent sur le PCB.
- Pour chaque conducteur du récepteur actif, les longueurs de données vont de 35,702 à 56,969 mm en RX et de 29,707 à 82,182 mm en TX. Chaque conducteur comporte deux vias traversants.
- Sur l’hôte, l’échappement de /HOST_TX1_P sur F.Cu présente un tronçon d’environ 8,70 mm au-dessus du seuil d’axe à axe de 0,70 mm, avec un maximum échantillonné de 1,00 mm. Il va du peigne près de (168,00 ; 114,35) au via de (168,705 ; 105,75) mm dans les coordonnées natives KiCad.
- Le doigt hôte J1.B19 mesure 0,60 × 3,00 mm et son centre est à (168,00 ; 114,35). La piste F.Cu part verticalement jusqu’à (168,00 ; 108,75). Les contours de zone GND des trois couches In1, In3 et In6 s’arrêtent à y = 109,98. Sur les premiers 4,37 mm de l’axe de piste, dont 1,50 mm à l’intérieur du doigt et 2,87 mm après son bord, il n’y a donc pas de recouvrement projeté par ces trois zones. Examiner cette transition avec le connecteur de carte mère accouplé et les retours de masse voisins.
- Sur le récepteur, /HOST_RX0_N présente un tronçon actif de 1,51 mm entre le via de (160,71 ; 83,02) et la piste d’accès au slot en (160,80 ; 81,52) mm, avec une distance d’axe à axe atteignant 1,00 mm.
- Les signatures SHA-256 de `synthese.json` identifient le cuivre analysé. Les longueurs de 64 conducteurs de l’hôte et de 66 du récepteur (y compris REFCLK) ont été comparées aux tableaux de la révision A : concordance à 0,000006 mm près sur les chiffres exportés, avec des nombres de vias identiques.
