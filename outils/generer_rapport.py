"""Dessine et mesure la géométrie KiCad 9 de la révision A au format PDF.

Usage : python rapport_routage.py --kicad chemin/vers/kicad --pdf rapport.pdf
Dépendances : Python 3.10+, ReportLab, polices Noto Sans et Liberation Serif.
"""
import argparse
import math
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

LAYERS = ["F.Cu"] + [f"In{i}.Cu" for i in range(1, 7)] + ["B.Cu"]
DATA = re.compile(r"/HOST_(TX|RX)(\d+)_([PN])$")
TOKEN = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')
INK = "#15353c"
MUTED = "#476069"
TEAL = "#087b78"
ORANGE = "#aa4f20"
AUX = "#615578"
GRAY = "#81919a"
GROUND = "#c6dcdd"
POWER = "#edd4b5"
FAINT = "#e1eaeb"


def sexp(text):
    stack = [[]]
    for match in TOKEN.finditer(text):
        token = match[0]
        if token == "(":
            node = []
            stack[-1].append(node)
            stack.append(node)
        elif token == ")":
            stack.pop()
        else:
            stack[-1].append(token.strip('"') if token.startswith('"') else token)
    assert len(stack) == 1 and len(stack[0]) == 1
    return stack[0][0]


def children(node, kind):
    return [v for v in node if isinstance(v, list) and v[0] == kind]


def field(node, kind, default=None):
    return next((v[1:] for v in node if isinstance(v, list) and v[0] == kind), default)


def xy(node, kind):
    return tuple(map(float, field(node, kind)[:2]))


def through_arc(a, b, c):
    ax, ay = a
    bx, by = b
    cx, cy = c
    den = 2 * (ax*(by-cy) + bx*(cy-ay) + cx*(ay-by))
    if abs(den) < 1e-10:
        return [a, b, c]
    a2, b2, c2 = ax*ax+ay*ay, bx*bx+by*by, cx*cx+cy*cy
    ox = (a2*(by-cy) + b2*(cy-ay) + c2*(ay-by)) / den
    oy = (a2*(cx-bx) + b2*(ax-cx) + c2*(bx-ax)) / den
    angles = [math.atan2(y-oy, x-ox) for x, y in [a, b, c]]
    sweep = (angles[2] - angles[0]) % math.tau
    if (angles[1] - angles[0]) % math.tau > sweep:
        sweep -= math.tau
    radius = math.hypot(ax-ox, ay-oy)
    steps = max(4, math.ceil(abs(sweep)/0.09))
    return [(ox+radius*math.cos(angles[0]+sweep*i/steps),
             oy+radius*math.sin(angles[0]+sweep*i/steps)) for i in range(steps+1)]


def board_outline(node, prefix="gr_"):
    outlines = []
    for o in node[1:]:
        if not isinstance(o, list) or not o[0].startswith(prefix) or field(o, "layer") != ["Edge.Cuts"]:
            continue
        a, b = xy(o, "start"), xy(o, "end")
        if o[0] == prefix+"line":
            outlines.append([a,b])
        elif o[0] == prefix+"arc":
            outlines.append(through_arc(a, xy(o, "mid"), b))
        elif o[0] == prefix+"rect":
            outlines.append([a,(a[0],b[1]),b,(b[0],a[1]),a])
        else:
            raise ValueError(f"Primitive Edge.Cuts non traitée : {o[0]}")
    return outlines


@dataclass
class Segment:
    a: tuple
    b: tuple
    layer: str
    width: float
    net: str


@dataclass
class Via:
    xy: tuple
    outer: float
    hole: float
    net: str


class Board:
    def __init__(self, filename):
        root = sexp(filename.read_text())
        nets = {n[1]: n[2] for n in children(root, "net")}
        self.outlines = board_outline(root)
        self.tracks = [Segment(xy(e,"start"), xy(e,"end"), field(e,"layer")[0],
                               float(field(e,"width")[0]), nets[field(e,"net")[0]])
                       for e in children(root,"segment")]
        assert not children(root, "arc"), "Un arc de piste doit être intégré à la mesure."
        self.vias = [Via(xy(e,"at"), float(field(e,"size")[0]), float(field(e,"drill")[0]),
                         nets[field(e,"net")[0]]) for e in children(root,"via")]
        self.zones = defaultdict(list)
        for z in children(root,"zone"):
            for poly in children(z,"filled_polygon"):
                layer = field(poly,"layer")[0]
                pts = [tuple(map(float,p[1:3])) for p in field(poly,"pts") if p[0]=="xy"]
                self.zones[layer].append((field(z,"net_name")[0], pts))
        self.pads = []
        self.holes = []
        for fp in children(root, "footprint"):
            at = list(map(float,field(fp,"at"))) + [0.]
            ox, oy, angle = at[:3]
            rad = math.radians(-angle)
            for line in board_outline(fp, prefix="fp_"):
                self.outlines.append([(ox+math.cos(rad)*x-math.sin(rad)*y,
                                       oy+math.sin(rad)*x+math.cos(rad)*y) for x,y in line])
            for pad in children(fp, "pad"):
                lx,ly = xy(pad,"at")
                x = ox + math.cos(rad)*lx - math.sin(rad)*ly
                y = oy + math.sin(rad)*lx + math.cos(rad)*ly
                orient = (list(map(float,field(pad,"at")))+[0.])[2]
                shape = pad[3]
                width, height = xy(pad,"size")
                copper = field(pad,"layers")
                if any(l.endswith(".Cu") for l in copper):
                    primitives = field(pad,"primitives",[])
                    polygons = []
                    for primitive in primitives:
                        if primitive[0] != "gr_poly":
                            raise ValueError(f"Primitive de pastille inconnue : {primitive[0]}")
                        polygons.append(([tuple(map(float, p[1:3])) for p in field(primitive,"pts")],
                                         float(field(primitive,"width",[0])[0])))
                    self.pads.append(((x,y),width,height,shape,orient,copper,
                                      float(field(pad,"roundrect_rratio",[0])[0]),polygons))
                drill = field(pad,"drill",[])
                if drill and drill[0] != "oval":
                    self.holes.append(((x,y),float(drill[0])))
        points = [p for line in self.outlines for p in line]
        self.bounds = (min(x for x,y in points), min(y for x,y in points),
                       max(x for x,y in points), max(y for x,y in points))
        self.lengths = defaultdict(float)
        self.via_count = Counter(v.net for v in self.vias)
        for t in self.tracks:
            self.lengths[t.net] += math.dist(t.a,t.b)


def branch(net):
    match = DATA.fullmatch(net)
    if not match:
        return 0
    return 1 if int(match[2]) < 8 else 2


def color(c):
    return colors.HexColor(c)


def draw_board(c, board, box, layer=None):
    left, bottom, w, h = box
    x0,y0,x1,y1 = board.bounds
    scale = min(w/(x1-x0+2.5), h/(y1-y0+1.8))
    offx = left+(w-scale*(x1-x0))/2
    offy = bottom+(h-scale*(y1-y0))/2
    def pos(p):
        return offx+(p[0]-x0)*scale, offy+(y1-p[1])*scale
    c.saveState()
    c.setLineCap(1)
    c.setLineJoin(1)
    def path(points, fill=False):
        p = c.beginPath()
        p.moveTo(*pos(points[0]))
        for point in points[1:]:
            p.lineTo(*pos(point))
        if fill:
            p.close()
        c.drawPath(p, stroke=int(not fill), fill=int(fill), fillMode=0)
    if layer:
        for net, polygon in board.zones[layer]:
            c.setFillColor(color(GROUND if "GND" in net else POWER))
            path(polygon,fill=True)
    if layer is None or layer in ["F.Cu","B.Cu"]:
        for point, width, height, shape, angle, pad_layers, ratio, polygons in board.pads:
            if layer and not ("*.Cu" in pad_layers or layer in pad_layers):
                continue
            c.saveState()
            c.translate(*pos(point))
            c.rotate(angle)
            c.setFillColor(color("#a4b3b8" if layer else "#d1dcdf"))
            pw, ph = width*scale,height*scale
            if shape == "circle":
                c.circle(0,0,pw/2,stroke=0,fill=1)
            elif shape in ("roundrect", "oval"):
                r = min(pw,ph) * (0.5 if shape=="oval" else ratio)
                c.roundRect(-pw/2,-ph/2,pw,ph,r,stroke=0,fill=1)
            elif shape == "custom":
                c.setStrokeColor(color("#a4b3b8" if layer else "#d1dcdf"))
                for points, stroke in polygons:
                    polygon = c.beginPath()
                    polygon.moveTo(points[0][0]*scale, -points[0][1]*scale)
                    for px,py in points[1:]:
                        polygon.lineTo(px*scale,-py*scale)
                    polygon.close()
                    c.setLineWidth(stroke*scale)
                    c.drawPath(polygon,stroke=int(stroke>0),fill=1)
            elif shape == "rect":
                c.rect(-pw/2,-ph/2,pw,ph,stroke=0,fill=1)
            else:
                raise ValueError(f"Forme de pastille non traitée : {shape}")
            c.restoreState()
    for group in (0,2,1):
        c.setStrokeColor(color([AUX if layer else "#adadb8",TEAL,ORANGE][group]))
        for t in board.tracks:
            if (layer and t.layer != layer) or branch(t.net) != group:
                continue
            c.setLineWidth(t.width*scale)
            c.line(*pos(t.a),*pos(t.b))
    for v in board.vias:
        if layer is None and not branch(v.net):
            continue
        c.setFillColor(color(([GRAY,TEAL,ORANGE] if layer is None else [GRAY]*3)[branch(v.net)]))
        c.circle(*pos(v.xy),v.outer*scale/2,stroke=0,fill=1)
        c.setFillColor(colors.white)
        c.circle(*pos(v.xy),v.hole*scale/2,stroke=0,fill=1)
    for p,d in board.holes:
        c.setStrokeColor(color("#99acaf"))
        c.setFillColor(colors.white)
        c.setLineWidth(.24)
        c.circle(*pos(p),d*scale/2,stroke=1,fill=1)
    c.setLineWidth(.6 if layer else .85)
    c.setStrokeColor(color(INK))
    for o in board.outlines:
        path(o)
    c.restoreState()

PAGE_W, PAGE_H = landscape(A4)
LEFT, RIGHT = 35, PAGE_W-35


def write(c, x, y, value, size=10, face="Sans", hue=INK):
    c.setFillColor(color(hue))
    c.setFont(face, size)
    c.drawString(x, PAGE_H-y, str(value))


def right(c, x, y, value, size=10, face="Sans", hue=INK):
    c.setFillColor(color(hue))
    c.setFont(face, size)
    c.drawRightString(x, PAGE_H-y, str(value))


def paragraph(c, x, y, width, content, size=10, leading=14, hue=INK):
    p = Paragraph(content, ParagraphStyle("body", fontName="Sans", fontSize=size, leading=leading,
                                           textColor=color(hue), spaceBefore=0, spaceAfter=0))
    _, height = p.wrap(width, 1000)
    p.drawOn(c, x, PAGE_H-y-height)
    return y+height


def line(c, x, y, x2, y2, hue=FAINT, weight=0.75):
    c.setStrokeColor(color(hue))
    c.setLineWidth(weight)
    c.line(x,PAGE_H-y,x2,PAGE_H-y2)


def rect(c, x, y, w, h, hue):
    c.setFillColor(color(hue))
    c.rect(x,PAGE_H-y-h,w,h,fill=1,stroke=0)


def chip(c, x, y, hue, label):
    rect(c,x,y-6,10,3,hue)
    write(c,x+15,y,label,8,hue=MUTED)


def heading(c, title, sub, page):
    write(c,LEFT,27,"BIFURCATION PCIe 5.0    /    ÉTUDE DU CUIVRE",9,"Bold",TEAL)
    right(c,RIGHT,27,"RÉVISION A     ·     20 NOVEMBRE 2026",9,hue=MUTED)
    line(c,LEFT,37,RIGHT,37)
    write(c,LEFT,73,title,29,"Serif")
    write(c,LEFT,94,sub,10.2,hue=MUTED)
    line(c,LEFT,PAGE_H-29,RIGHT,PAGE_H-29)
    write(c,LEFT,PAGE_H-13,"PCIe x16 vers 2 × x8    /    KiCad 9.0.7",8,hue=MUTED)
    right(c,RIGHT,PAGE_H-13,f"{page} / 4",8,hue=MUTED)


def summary(c, host, receiver):
    heading(c,"Routage de la carte hôte et des deux récepteurs",
            "Un jeu comprend un hôte x16 et deux récepteurs identiques. Chaque RTX PRO 2000 Blackwell reçoit huit lignes de données.",1)
    chip(c,LEFT,122,TEAL,"Données du port P1")
    chip(c,176,122,ORANGE,"Données du port P2")
    chip(c,320,122,GRAY,"Pastilles et autres liaisons")
    write(c,RIGHT-239,122,"Vue de dessus · toutes couches de pistes superposées",8,hue=MUTED)
    for y, model, board, details in [
        (141,"HÔTE   /   1 CARTE",host,[
            ("De J1 vers J2 et J3","Le peigne PCIe x16 répartit 16 voies en deux groupes. J2 transporte les voies CPU 0 à 7 et J3 les voies 8 à 15."),
            ("32 paires de données","Chaque voie possède une paire TX et une paire RX. Les deux ports MCIO de l’hôte fonctionnent ensemble.")]),
        (340,"RÉCEPTEUR   /   2 CARTES IDENTIQUES",receiver,[
            ("De P1 au slot J3","Chaque câble arrive sur P1 du récepteur correspondant. Le slot GPU J3 est mécaniquement x16 et exploite huit voies dans ce montage."),
            ("16 paires actives par récepteur","Les tracés orange vont au second MCIO de chaque récepteur. Pour deux GPU en x8/x8, les deux prises P2 des récepteurs restent libres.")])]:
        line(c,LEFT,y,RIGHT,y)
        write(c,LEFT,y+19,model,10,"Bold",TEAL)
        draw_board(c,board,(LEFT,PAGE_H-(y+182),493,151))
        for j,(label,content) in enumerate(details):
            ypos=y+37+70*j
            write(c,553,ypos,label,12,"Bold")
            paragraph(c,553,ypos+6,249,content,9.6,13.4)
    write(c,LEFT,546,"Les cartes ci-dessus montrent les axes de cuivre à leur largeur nominale, les vias et les terminaisons. Les zones de cuivre sont détaillées pages 2 et 3.",8.7,hue=MUTED)
    c.showPage()


def atlas(c,board,label,page):
    dimensions = "139,5 × 41,3 mm · épaisseur 1,57 mm" if page==2 else "138,3 × 38,8 mm · épaisseur 1,60 mm"
    heading(c, f"{label}  |  les huit couches de cuivre",
            dimensions+" dans KiCad. Vue de dessus. Les aplats représentent les zones de cuivre remplies.",page)
    chip(c,LEFT,116,TEAL,"Données P1")
    chip(c,131,116,ORANGE,"Données P2")
    chip(c,231,116,AUX,"Autres pistes")
    chip(c,337,116,GROUND,"Zone de masse")
    chip(c,450,116,POWER,"Zone de puissance")
    chip(c,590,116,GRAY,"Vias et pastilles")
    descriptions_host = ["Sorties de boîtiers, TX/RX et auxiliaires","Plan de masse","Distribution TX",
                         "Masse et îlots 3,3 V","Auxiliaires","Auxiliaires et horloge","Plan de masse","Distribution RX et auxiliaires"]
    descriptions_rx = ["Échappements, puissance et auxiliaires","Plan de masse","Signaux de données et auxiliaires",
                       "Plan de masse","Données et zone 12 V","Signaux de données","Plan de masse","Données, auxiliaires et zone 3,3 V"]
    descriptions = descriptions_host if page==2 else descriptions_rx
    gap = 16
    cw = (RIGHT-LEFT-gap)/2
    for i,layer in enumerate(LAYERS):
        x=LEFT+(i%2)*(cw+gap)
        y=129+(i//2)*106
        rect(c,x,y,cw,104, "#f6f9f9")
        rect(c,x,y,2,14,TEAL)
        write(c,x+8,y+11,f"L{i+1}   {layer}",9,"Bold")
        write(c,x+88,y+11,descriptions[i],8,hue=MUTED)
        draw_board(c,board,(x+4,PAGE_H-(y+101),cw-8,85), layer)
    write(c,LEFT,559,"Affichage vectoriel des pistes, zones remplies et vias traversants. Les pastilles sont représentées sur les faces externes. Zoomer pour les échappements.",8.1,hue=MUTED)
    c.showPage()


def closeup(c, host, x, top, width, height):
    """Rotation de la vue locale pour présenter une sortie du connecteur PCIe."""
    rect(c,x,top,width,height,"#f2f6f6")
    sx=(width-28)/(115.0-105.0)
    sy=sx
    def project(p):
        return x+12+(115.0-p[1])*sx, PAGE_H-top-height/2+(168.95-p[0])*sy
    c.saveState()
    clip=c.beginPath()
    clip.rect(x,PAGE_H-top-height,width,height)
    c.clipPath(clip,stroke=0,fill=0)
    c.setLineCap(1)
    for selected in [False, True]:
        for t in host.tracks:
            if t.layer!="F.Cu" or (t.net in ("/HOST_TX1_P","/HOST_TX1_N")) != selected:
                continue
            c.setStrokeColor(color(("#267474" if t.net.endswith("_P") else ORANGE) if selected else "#d1dede"))
            c.setLineWidth(t.width*sx)
            c.line(*project(t.a),*project(t.b))
    for v in host.vias:
        if v.net not in ("/HOST_TX1_P","/HOST_TX1_N"):
            continue
        c.setFillColor(color(TEAL if v.net.endswith("_P") else ORANGE))
        c.circle(*project(v.xy),v.outer*sx/2,stroke=0,fill=1)
        c.setFillColor(colors.white)
        c.circle(*project(v.xy),v.hole*sx/2,stroke=0,fill=1)
    c.restoreState()
    marker = project((168.0,109.98))[0]
    c.saveState()
    c.setDash(2.3,2.2)
    line(c,marker,top+4,marker,top+height-4,"#7a898d",.8)
    c.restoreState()
    write(c,marker+3,top+9,"Bord des zones GND internes",6.5,hue=MUTED)


def notation(number, decimals=2):
    return f"{number:,.{decimals}f}".replace(","," ").replace(".",",")


def measures(c,host,receiver):
    heading(c,"Mesures géométriques et points à qualifier",
            "Mesures sur les axes des pistes natives. Une longueur planaire exclut la traversée verticale du PCB et le trajet dans les connecteurs.",4)
    first,second=LEFT,RIGHT-355
    write(c,first,123,"Géométrie des paires de données",13,"Bold")
    write(c,second,123,"Échappement TX1 de la carte hôte",13,"Bold")
    def row(y,label,a,b,bg=False):
        if bg: rect(c,first,y-12,385,20,"#f1f6f6")
        write(c,first+6,y,label,8.9)
        right(c,first+273,y,a,9,"Bold")
        right(c,first+379,y,b,9,"Bold")
    right(c,first+273,147,"HÔTE",8.4,"Bold",TEAL)
    right(c,first+379,147,"RÉCEPTEUR",8.4,"Bold",TEAL)
    line(c,first,153,first+385,153)
    def metrics(b):
        data={n:l for n,l in b.lengths.items() if DATA.fullmatch(n)}
        delta=max(abs(l-data[n[:-1]+"N"]) for n,l in data.items() if n.endswith("P"))
        vias=[v for v in b.vias if DATA.fullmatch(v.net)]
        widths={t.width for t in b.tracks if DATA.fullmatch(t.net)}
        diameters={(v.outer,v.hole) for v in vias}
        assert len(widths)==len(diameters)==1
        return data,delta,vias,widths.pop(),diameters.pop()
    hd,ds,hv,hw,hf=metrics(host)
    rd,dr,rv,rw,rf=metrics(receiver)
    rows=[
        ("Segments / vias, tous réseaux",f"{len(host.tracks):,} / {len(host.vias)}".replace(","," "),f"{len(receiver.tracks):,} / {len(receiver.vias)}".replace(","," ")),
        ("Largeur des pistes DATA",f"{notation(hw)} mm",f"{notation(rw)} mm"),
        ("Via DATA : cuivre / perçage",f"{notation(hf[0])} / {notation(hf[1])} mm",f"{notation(rf[0])} / {notation(rf[1])} mm"),
        ("Vias DATA par conducteur","1 ou 2","2"),
        ("Longueurs, deux ports routés",f"{notation(min(hd.values()),1)}–{notation(max(hd.values()),1)} mm",f"{notation(min(rd.values()),1)}–{notation(max(rd.values()),1)} mm"),
        ("Écart P/N maximal, deux ports",f"{notation(ds,4)} mm","< 0,001 mm" if dr < .001 else f"{notation(dr,4)} mm"),
        ("Vias de données / vias de masse",f"{len(hv)} / {host.via_count['/GND']}",f"{len(rv)} / {receiver.via_count['/GND']}"),
    ]
    for i,r in enumerate(rows):
        row(172+i*22,*r,bg=i%2==0)
    on_p1=[v for n,v in rd.items() if branch(n)==1]
    paragraph(c,first,323,385,f"Sur le récepteur en x8, les conducteurs de P1 utilisés mesurent {notation(min(on_p1))} à {notation(max(on_p1))} mm. L’écart P/N du tableau est une propriété des coordonnées CAO.",9.3,13.3,hue=MUTED)
    closeup(c,host,second,137,355,96)
    chip(c,second,249,TEAL,"/HOST_TX1_P")
    chip(c,second+120,249,ORANGE,"/HOST_TX1_N")
    write(c,second,270,"F.Cu   ·   du peigne J1 aux deux vias",9.8,"Bold")
    paragraph(c,second,277,355,"Sur P, environ 8,70 mm dépassent le repère d’analyse de 0,70 mm d’écart d’axe à axe avec N sur F.Cu. Après le bord de la pastille B19, les premiers 2,87 mm de piste se trouvent hors des trois zones GND internes. Modéliser cette transition avec le connecteur accouplé.",9.5,13.8)
    line(c,LEFT,365,RIGHT,365)
    write(c,first,389,"Ce que les fichiers établissent",13,"Bold")
    paragraph(c,first,400,385,"Les rapports KiCad 9.0.7 des deux cartes donnent zéro violation ERC/DRC, zéro liaison ouverte et zéro divergence de parité schéma–PCB. La continuité des nets relie chaque conducteur DATA à ses contacts CEM et MCIO. Les Gerber et les perçages ont été relus indépendamment.",9.7,14.3)
    write(c,second,389,"Ce qu’il faut mesurer sur le prototype",13,"Bold")
    paragraph(c,second,400,355,"Figer l’empilage réel et la géométrie pour la cible de 85 Ω différentiels. Modéliser les échappements, transitions et fûts de vias, puis caractériser le canal complet avec les deux connecteurs et le câble de chaque branche, jusqu’à 16 GHz au minimum.",9.7,14.3)
    paragraph(c,second,479,355,"Sur la machine, contrôler les rails sous charge puis les deux liens x8 simultanés à 32 GT/s, les redémarrages et les erreurs PCIe.",9.5,14)
    paragraph(c,first,481,385,"La faible différence géométrique P/N ne détermine ni la marge d’œil, ni les pertes du canal à 32 GT/s. Les épaisseurs diélectriques et les propriétés matériau de l’empilage restent à obtenir auprès de l’usine.",9.5,14)
    write(c,first,550,"Sources : PCB KiCad natifs · rapports de vérification Rev. A · guide de routage PCIe Gen5 de Texas Instruments",8,hue=MUTED)
    c.linkURL("https://www.ti.com/lit/an/snla426/snla426.pdf",(first,PAGE_H-553,first+453,PAGE_H-542),relative=0,thickness=0)
    c.showPage()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad",type=Path,required=True,help="Dossier parent de hote/ et recepteur/")
    parser.add_argument("--pdf",type=Path,required=True)
    parser.add_argument("--fonts",type=Path,default=Path("/usr/share/fonts/truetype"))
    args=parser.parse_args()
    for name,path in [("Sans","noto/NotoSans-Regular.ttf"),("Bold","noto/NotoSans-Bold.ttf"),("Serif","liberation/LiberationSerif-Regular.ttf")]:
        pdfmetrics.registerFont(TTFont(name,str(args.fonts/path)))
    pdfmetrics.registerFontFamily("Sans",normal="Sans",bold="Bold")
    host=Board(args.kicad/"hote/Hote.kicad_pcb")
    receiver=Board(args.kicad/"recepteur/Recepteur.kicad_pcb")
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1795132800")  # 2026-11-20 UTC
    c=canvas.Canvas(str(args.pdf),pagesize=(PAGE_W,PAGE_H),pageCompression=1,invariant=1)
    c.setTitle("Routage PCIe 5.0 x16 vers deux GPU x8 — KiCad, révision A")
    c.setAuthor("Projet PCIe MCIO")
    c.setSubject("Tracés du cuivre et mesures géométriques sur les deux PCB")
    summary(c,host,receiver)
    atlas(c,host,"Carte hôte",2)
    atlas(c,receiver,"Carte réceptrice",3)
    measures(c,host,receiver)
    c.save()

if __name__ == "__main__":
    main()
