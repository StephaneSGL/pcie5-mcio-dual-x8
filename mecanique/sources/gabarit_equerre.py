from pathlib import Path
import math
p = Path(__file__).resolve().parents[2] / 'kicad' / 'lecture' / 'Gabarit_fixation_hote_mm.dxf'
pairs=[]
def tags(*values):pairs.extend(values)
def line(layer,x,y,X,Y):tags(0,'LINE',8,layer,10,x,20,y,30,0.,11,X,21,Y,31,0.)
def text(x,y,size,t):tags(0,'TEXT',8,'NOTES',10,x,20,y,30,0.,40,size,1,t)
tags(0,'SECTION',2,'HEADER',9,'$ACADVER',1,'AC1009',9,'$LUNITS',70,2,0,'ENDSEC',0,'SECTION',2,'TABLES',0,'TABLE',2,'LAYER',70,4)
for layer,color in [('0',7),('DATUM',3),('PERÇAGES'.replace('Ç','C'),1),('NOTES',7)]:tags(0,'LAYER',2,layer,70,0,62,color,6,'CONTINUOUS')
tags(0,'ENDTAB',0,'ENDSEC',0,'SECTION',2,'ENTITIES')
line('DATUM',0,-5,0,29)
for y in (0,22):
    tags(0,'CIRCLE',8,'PERCAGES',10,9.4,20,y,30,0.,40,1.6)
    line('DATUM',6.7,y,12.1,y);line('DATUM',9.4,y-2.7,9.4,y+2.7)
text(15,24,1.3,'Gabarit de transfert, face parallele au PCB')
text(15,20,1.2,'Deux trous D3.20 mm dans le PCB. Entraxe 22.00 mm.')
text(15,16,1.2,'Ligne x=0 : plan exterieur nominal de l equerre.')
text(15,12,1.2,'Axes a 9.40 mm du plan. Origine y=0 : axe inferieur.')
text(15,8,1.2,'Echelle 1:1 en mm. Aligner les deux trous avec le fichier KiCad.')
text(15,4,1.2,'Adopter des pattes adaptees. Reporter la position dans le chassis.')
tags(0,'ENDSEC',0,'EOF')
p.write_text('\n'.join(map(str,pairs))+'\n',encoding='ascii')
data=p.read_text().splitlines();assert len(data)%2==0 and data.count('CIRCLE')==2
