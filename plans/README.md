# Plans de routage

Chaque dessin reprend les objets du fichier Gerber X2 d’une couche de cuivre, le contour de découpe et les perçages Excellon de la révision A. L’orientation est identique pour les huit couches, vues depuis la face composants. Les noms TX et RX suivent les noms de réseaux du projet.

**[Atlas de la carte hôte](hote.svg) · [Atlas de la carte réceptrice](recepteur.svg)**

| Couche du PCB | Hôte | Récepteur |
|---|---|---|
| L1 · F.Cu | [Ouvrir le plan](hote/01-F_Cu.svg) | [Ouvrir le plan](recepteur/01-F_Cu.svg) |
| L2 · In1.Cu | [Ouvrir le plan](hote/02-In1_Cu.svg) | [Ouvrir le plan](recepteur/02-In1_Cu.svg) |
| L3 · In2.Cu | [Ouvrir le plan](hote/03-In2_Cu.svg) | [Ouvrir le plan](recepteur/03-In2_Cu.svg) |
| L4 · In3.Cu | [Ouvrir le plan](hote/04-In3_Cu.svg) | [Ouvrir le plan](recepteur/04-In3_Cu.svg) |
| L5 · In4.Cu | [Ouvrir le plan](hote/05-In4_Cu.svg) | [Ouvrir le plan](recepteur/05-In4_Cu.svg) |
| L6 · In5.Cu | [Ouvrir le plan](hote/06-In5_Cu.svg) | [Ouvrir le plan](recepteur/06-In5_Cu.svg) |
| L7 · In6.Cu | [Ouvrir le plan](hote/07-In6_Cu.svg) | [Ouvrir le plan](recepteur/07-In6_Cu.svg) |
| L8 · B.Cu | [Ouvrir le plan](hote/08-B_Cu.svg) | [Ouvrir le plan](recepteur/08-B_Cu.svg) |

Les couleurs montrent les pistes des réseaux HOST_TX et HOST_RX, les autres pistes, les pastilles, les anneaux de vias et les régions de cuivre. La couche de découpe apparaît en trait clair. Le fond sombre à l’intérieur d’une pastille correspond au perçage. Le nombre de segments affiché est le nombre d’objets de tracé Gerber et peut différer du nombre de segments dans KiCad après fusion à l’export. Les largeurs de pistes et de cuivre suivent les fichiers CAM. Le trait de découpe est épaissi pour sa lisibilité.

Pour examiner un détail, ouvrir le SVG d’une seule couche dans un navigateur, puis zoomer. Pour régénérer les dessins avec Python 3 et Gerbonara 1.5.0, passer le dossier contenant les deux jeux Gerber et le dossier de sortie.

```sh
python3 -m pip install gerbonara==1.5.0
python3 generer.py ../kicad/CAM_consultation .
```
