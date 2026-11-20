from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
root = Path(__file__).resolve().parent.parent
out = root
pdf = out / 'Gabarit_recepteur_MCIO_A4.pdf'
dxf = out / 'Implantation_recepteur_MCIO_mm.dxf'
W,H=138.3,38.8
# Millimetres: left/lower bounding-box corner, top view of connector faces.
holes = [('A',32.5,35.0),('B',134.3,35.0),('C',134.3,24.3),('D',35.5,4.8),('E',90.8,4.8),('F',134.3,4.8)]
c=canvas.Canvas(str(pdf),pagesize=A4)
for name,file in [('regular','LiberationSans-Regular.ttf'),('bold','LiberationSans-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(name, '/usr/share/fonts/truetype/liberation/'+file))
c.setTitle('Gabarit de fixation des récepteurs MCIO 8i vers PCIe x16')
dark='#162b38'; ink='#16232a'; grey='#526570'; light='#aab8bd'; teal='#006d6b'
def txt(x,y,t,size=10,font='regular',color=ink,align='left'):
    c.setFillColor(HexColor(color)); c.setFont(font,size)
    fn={'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align]
    fn(x*mm,y*mm,t)
def line(x1,y1,x2,y2,width=.2,color=ink):
    c.setLineWidth(width*mm); c.setStrokeColor(HexColor(color)); c.line(x1*mm,y1*mm,x2*mm,y2*mm)
def arrow(x,y,dx,dy,color=teal):
    import math
    d=math.hypot(dx,dy); vx=dx/d; vy=dy/d
    line(x,y,x+dx,y+dy,.22,color)
    for s in (-1,1):
        line(x+dx,y+dy,x+dx-1.6*vx+s*.72*vy,y+dy-1.6*vy-s*.72*vx,.22,color)
def ruler(x,y,axis,length):
    dx,dy=((1,0) if axis=='x' else (0,1))
    line(x,y,x+dx*length,y+dy*length,.18)
    for n in range(0,length+1,10):
        a=1.5 if n in (0,length) else .8
        line(x+n*dx-a*dy,y+n*dy-a*dx,x+n*dx+a*dy,y+n*dy+a*dx,.17)
txt(16,281,'INTÉGRATION MÉCANIQUE',9,'bold',teal)
txt(194,281,'A4   /   1:1   /   mm',10,'bold',grey,'right')
txt(16,267,'Gabarit de fixation du récepteur',22,'bold',dark)
txt(16,257.5,'10Gtek  •  2 × MCIO 8i vers slot PCIe x16  •  famille SA22N2116xx',11,'regular',grey)
line(16,250,194,250,.28,teal)
txt(16,241,'Vue côté connecteurs',12,'bold',dark)
txt(16,234.5,'Orienter le long slot PCIe vers le haut et l’entrée 12 V vers la gauche.',10)
ox,oy=34.5,175
tx=lambda x:ox+x
ty=lambda y:oy+y
txt(tx(W/2),ty(H)+3.5,'BORD DU SLOT PCIe',8,'bold',grey,'center')
# Reference rectangle only, since corner radii are not dimensioned.
c.saveState(); c.setDash([1.8*mm,.9*mm],0); c.setLineWidth(.18*mm); c.setStrokeColor(HexColor(grey))
c.rect(ox*mm,oy*mm,W*mm,H*mm); c.restoreState()
for tag,x,y in holes:
    x=tx(x); y=ty(y)
    c.setLineWidth(.21*mm); c.setStrokeColor(HexColor(ink))
    c.circle(x*mm,y*mm,1.6*mm)
    line(x-2.45,y,x+2.45,y,.12); line(x,y-2.45,x,y+2.45,.12)
    txt(x-3.1,y-.77,tag,7,'bold',teal,'right')
txt(ox-1.7,oy-4,'O',8,'bold',teal,'right')
arrow(ox-2.5,oy,0,6); txt(ox-3.8,oy+6.6,'Y',8,'bold',teal,'right')
arrow(ox,oy-2.5,6,0); txt(ox+6.5,oy-3.4,'X',8,'bold',teal)
txt(105,163,'Pointillé = enveloppe extérieure  •  Croix = axes des six trous Ø 3,2',9,'regular',grey,'center')
line(16,155,194,155,.2,light)
txt(16,146,'Coordonnées des centres',12,'bold',dark)
txt(109,146,'Cotes de la carte',12,'bold',dark)
txt(16,139.2,'Origine O au coin inférieur gauche',9,'regular',grey)
txt(16,134,'de l’enveloppe. X à droite, Y en haut.',9,'regular',grey)
txt(109,138.8,'Enveloppe    138,3 ± 0,1 × 38,8 ± 0,1 mm',10)
txt(109,131.8,'Épaisseur du circuit imprimé    1,6 ± 0,1 mm',10)
txt(109,124.8,'Trous dans la carte    6 × Ø 3,2 mm',10)
txt(109,114,'Les rayons des coins ne sont pas cotés.',9,'regular',grey)
txt(109,108.5,'Le diamètre à percer dans le support dépend',9,'regular',grey)
txt(109,103,'des entretoises et des fixations choisies.',9,'regular',grey)
for x,t in [(18,'Repère'),(68,'X (mm)'),(91,'Y (mm)')]:
    txt(x,123,t,9,'bold',teal,'left' if x==18 else 'right')
line(16,120,94,120,.25,teal)
def number(v): return ('%.1f'%v).replace('.',',')
for i,(tag,x,y) in enumerate(holes):
    base=114-i*6.3
    txt(18,base,tag,10,'bold'); txt(68,base,number(x),10,align='right');txt(91,base,number(y),10,align='right')
    line(16,base-1.8,94,base-1.8,.11,light)
line(16,75.5,194,75.5,.2,light)
txt(16,66.8,'Contrôle de l’impression',12,'bold',dark)
txt(16,59.3,'Imprimer en « Taille réelle » (100 %). Désactiver l’ajustement à la page.',10)
txt(16,53,'Mesurer les deux étalons, puis superposer la carte avant de pointer les centres.',10)
ruler(19,38,'x',100); txt(69,32.8,'100 mm',9,'bold',grey,'center')
ruler(183,21,'y',50)
c.saveState(); c.translate(187*mm,46*mm); c.rotate(90); txt(0,0,'50 mm',9,'bold',grey,'center'); c.restoreState()
line(16,16.7,194,16.7,.25,teal)
txt(16,11,'Source : plan coté 10Gtek W-RD-P637, rév. 1.1, feuille 1/3, 16 octobre 2026.',8,'regular',grey)
c.showPage(); c.save()

# Simple metric model-space DXF. Only mounting bores and envelope, on separate layers.
pairs=[]
def add(*kv):
    assert len(kv)%2 == 0
    pairs.extend(zip(kv[::2],kv[1::2]))
def section(n): add(0,'SECTION',2,n)
section('HEADER')
add(9,'$ACADVER',1,'AC1015',9,'$INSUNITS',70,4,9,'$MEASUREMENT',70,1,
    9,'$LUNITS',70,2,9,'$LUPREC',70,2,9,'$INSBASE',10,0,20,0,30,0,
    9,'$EXTMIN',10,0,20,0,30,0,9,'$EXTMAX',10,W,20,H,30,0,9,'$HANDSEED',5,'100',0,'ENDSEC')
section('TABLES')
add(0,'TABLE',2,'LTYPE',5,'5',330,0,100,'AcDbSymbolTable',70,1)
add(0,'LTYPE',5,'14',330,'5',100,'AcDbSymbolTableRecord',100,'AcDbLinetypeTableRecord',2,'CONTINUOUS',70,0,3,'Solid line',72,65,73,0,40,0,0,'ENDTAB')
add(0,'TABLE',2,'LAYER',5,'2',330,0,100,'AcDbSymbolTable',70,3)
for handle,layer,color in [('10','0',7),('11','PERCAGES_CARTE',7),('12','ENVELOPPE_REFERENCE',8)]:
    add(0,'LAYER',5,handle,330,'2',100,'AcDbSymbolTableRecord',100,'AcDbLayerTableRecord',2,layer,70,0,62,color,6,'CONTINUOUS')
add(0,'ENDTAB')
add(0,'TABLE',2,'BLOCK_RECORD',5,'1',330,0,100,'AcDbSymbolTable',70,2)
for handle,space in [('1F','*Model_Space'),('1E','*Paper_Space')]:
    add(0,'BLOCK_RECORD',5,handle,330,1,100,'AcDbSymbolTableRecord',100,'AcDbBlockTableRecord',2,space)
add(0,'ENDTAB',0,'ENDSEC')
section('BLOCKS')
for handle,start,end,space in [('1F','20','21','*Model_Space'),('1E','22','23','*Paper_Space')]:
    add(0,'BLOCK',5,start,330,handle,100,'AcDbEntity',8,0,100,'AcDbBlockBegin',2,space,70,0,10,0,20,0,30,0,3,space,1,'')
    add(0,'ENDBLK',5,end,330,handle,100,'AcDbEntity',8,0,100,'AcDbBlockEnd')
add(0,'ENDSEC')
section('ENTITIES')
add(0,'LWPOLYLINE',5,'30',330,'1F',100,'AcDbEntity',8,'ENVELOPPE_REFERENCE',100,'AcDbPolyline',90,4,70,1)
for x,y in [(0,0),(W,0),(W,H),(0,H)]: add(10,x,20,y)
for index,(_,x,y) in enumerate(holes):
    add(0,'CIRCLE',5,f'{49+index:X}',330,'1F',100,'AcDbEntity',8,'PERCAGES_CARTE',100,'AcDbCircle',10,x,20,y,30,0,40,1.6)
add(0,'ENDSEC',0,'EOF')
dxf.write_bytes(''.join(f'{k}\r\n{v}\r\n' for k,v in pairs).encode('ascii'))
