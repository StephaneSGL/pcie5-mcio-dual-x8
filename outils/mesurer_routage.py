#!/usr/bin/env python3
"""Mesures de géométrie planaire sur les deux cartes KiCad 9 de la révision A."""
import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')
DATA = re.compile(r'/HOST_(RX|TX)(\d+)_([PN])$')
CLOCK = re.compile(r'/(?:CEM_|PORT[12]_)?REFCLK_[PN]$')
LAYERS = ['F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'In5.Cu', 'In6.Cu', 'B.Cu']
SAMPLE_STEP = 0.25  # mm, longueur maximale de chaque intervalle d'échantillonnage


def parse(source):
    root = []
    stack = [root]
    for match in TOKEN.finditer(source):
        token = match.group()
        if token == '(':
            item = []
            stack[-1].append(item)
            stack.append(item)
        elif token == ')':
            stack.pop()
        else:
            stack[-1].append(token.strip('"') if token.startswith('"') else token)
    if len(stack) != 1 or len(root) != 1 or root[0][0] != 'kicad_pcb':
        raise ValueError('Document KiCad mal formé.')
    return root[0]


def children(node, name):
    return [row for row in node[1:] if isinstance(row, list) and row[0] == name]


def field(node, name):
    return children(node, name)[0][1:]


def xy(node, key):
    return tuple(map(float, field(node, key)))


def distance_to_segment(point, segment):
    x, y = segment.start
    dx = segment.end[0] - x
    dy = segment.end[1] - y
    squared = dx*dx + dy*dy
    fraction = max(0, min(1, ((point[0]-x)*dx + (point[1]-y)*dy)/squared)) if squared else 0
    return math.hypot(point[0] - (x+fraction*dx), point[1] - (y+fraction*dy))


@dataclass(frozen=True)
class Segment:
    start: tuple
    end: tuple
    layer: str
    width: float

    @property
    def length(self):
        return math.dist(self.start, self.end)


def weighted_quantile(samples, fraction):
    if not samples:
        return None
    cutoff = fraction * sum(weight for _, weight in samples)
    total = 0
    for value, weight in sorted(samples):
        total += weight
        if total >= cutoff:
            return value


def spacing(a, b):
    """Distances d'axe à axe les plus courtes sur la même couche, hors pads/vias."""
    samples = []
    missing = 0
    for member, mate in [(a, b), (b, a)]:
        for segment in member:
            other = [s for s in mate if s.layer == segment.layer]
            if not other:
                missing += segment.length
                continue
            count = max(1, math.ceil(segment.length / SAMPLE_STEP))
            for index in range(count):
                t = (index + .5) / count
                point = tuple(x+t*(y-x) for x, y in zip(segment.start, segment.end))
                distance = min(distance_to_segment(point, s) for s in other)
                samples.append((distance, segment.length / count))
    return samples, missing


def pct(length, total):
    return round(100*length/total, 3) if total else None


def mm(value):
    return round(value, 7) if value is not None else None


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def analyse(path, board):
    raw = path.read_bytes()
    tree = parse(raw.decode())
    if children(tree, 'arc'):
        raise ValueError('Cette version traite uniquement les pistes rectilignes.')
    nets = {row[1]: row[2] for row in children(tree, 'net')}
    segments = defaultdict(list)
    by_layer = defaultdict(list)
    for row in children(tree, 'segment'):
        name = nets[field(row, 'net')[0]]
        seg = Segment(xy(row, 'start'), xy(row, 'end'), field(row, 'layer')[0], float(field(row, 'width')[0]))
        segments[name].append(seg)
        by_layer[seg.layer].append((name, seg))

    vias = defaultdict(list)
    for row in children(tree, 'via'):
        name = nets[field(row, 'net')[0]]
        vias[name].append((xy(row, 'at'), float(field(row, 'drill')[0]), float(field(row, 'size')[0]),
                           tuple(field(row, 'layers'))))
    zones = defaultdict(list)
    for row in children(tree, 'zone'):
        if children(row, 'keepout'):
            continue
        zone_layers = children(row, 'layer') or children(row, 'layers')
        name = field(row, 'net_name')[0]
        for layer in zone_layers[0][1:]:
            zones[layer].append(name)

    layer_rows = []
    for layer in LAYERS:
        traces = by_layer[layer]
        data = [seg for name, seg in traces if DATA.fullmatch(name)]
        layer_rows.append(dict(carte=board, couche=layer, segments=len(traces),
            longueurs_segments_mm=mm(sum(s.length for _, s in traces)),
            largeurs_traces_mm='|'.join(map(str, sorted({s.width for _, s in traces}))),
            segments_donnees=len(data), longueurs_donnees_mm=mm(sum(s.length for s in data)),
            largeurs_donnees_mm='|'.join(map(str, sorted({s.width for s in data}))),
            zones_de_cuivre='|'.join(zones[layer])))

    base_names = sorted({name[:-2] for name in segments if DATA.fullmatch(name) or CLOCK.fullmatch(name)})
    paired_rows = []
    spacing_data = []
    unmatched_data = 0
    for base in base_names:
        pos = segments[base+'_P']
        neg = segments[base+'_N']
        if not pos or not neg:
            raise ValueError(f'Routage P/N incomplet dans {base}')
        data_match = DATA.fullmatch(base+'_P')
        pair_type = 'DATA' if data_match else 'REFCLK'
        port = f"P{1+int(data_match[2])//8}" if data_match else ''
        layers = Counter()
        for seg in pos+neg:
            layers[seg.layer] += seg.length
        length_p, length_n = (sum(s.length for s in traces) for traces in (pos, neg))
        samples, missing = spacing(pos, neg)
        if data_match:
            spacing_data.extend(samples)
            unmatched_data += missing
        total = length_p + length_n
        paired_rows.append(dict(carte=board, type=pair_type, paire=base, port_mcio_donnees=port,
            couche_principale=layers.most_common(1)[0][0], longueur_P_mm=mm(length_p),
            longueur_N_mm=mm(length_n), ecart_planaire_mm=mm(abs(length_p-length_n)),
            vias_P=len(vias[base+'_P']), vias_N=len(vias[base+'_N']),
            distance_axes_mediane_mm=mm(weighted_quantile(samples,.5)),
            distance_axes_P95_mm=mm(weighted_quantile(samples,.95)),
            distance_axes_max_echantillonnee_mm=mm(max((dist for dist,_ in samples),default=None)),
            longueur_axes_eloignes_plus_1mm_pct=pct(sum(w for d,w in samples if d>1),total),
            longueur_sans_piste_opposee_sur_couche_pct=pct(missing,total)))

    data_rows=[row for row in paired_rows if row['type']=='DATA']
    data_names = [k for k in segments if DATA.fullmatch(k)]
    data_drills=Counter((drill,size,ends) for name in data_names for _,drill,size,ends in vias[name])
    ground_points=[v[0] for v in vias['/GND']]
    return_dist=[min(math.dist(point, gnd) for gnd in ground_points)
                 for name in data_names for point,_,_,_ in vias[name]]
    total_data_length = sum(weight for _, weight in spacing_data) + unmatched_data
    summary=dict(carte=board, SHA256=hashlib.sha256(raw).hexdigest(),
        epaisseur_mm=float(field(children(tree,'general')[0],'thickness')[0]),
        empilage_materiaux_explicite=bool(children(children(tree,'setup')[0],'stackup')),
        segments_total=sum(len(ll) for ll in segments.values()), vias_total=sum(len(ll) for ll in vias.values()),
        nombre_paires_DATA=len(data_rows), nombre_paires_REFCLK=len(paired_rows)-len(data_rows),
        via_GND=len(ground_points),
        vias_DATA=sum(len(vias[name]) for name in data_names),
        via_DATA_format=[{'percage_mm':d,'pastille_mm':s,'couches':ends,'nombre':n} for (d,s,ends),n in sorted(data_drills.items())],
        longueur_min_conducteur_DATA_mm=min(min(r['longueur_P_mm'],r['longueur_N_mm']) for r in data_rows),
        longueur_max_conducteur_DATA_mm=max(max(r['longueur_P_mm'],r['longueur_N_mm']) for r in data_rows),
        ecart_longueur_max_DATA_mm=max(r['ecart_planaire_mm'] for r in data_rows),
        paire_ecart_max=max(data_rows,key=lambda r:r['ecart_planaire_mm'])['paire'],
        distance_axes_mediane_DATA_mm=mm(weighted_quantile(spacing_data,.5)),
        distance_axes_P95_DATA_mm=mm(weighted_quantile(spacing_data,.95)),
        longueur_axes_eloignes_plus_1mm_pct=pct(sum(w for d,w in spacing_data if d>1),total_data_length),
        longueur_sans_piste_opposee_sur_couche_pct=pct(unmatched_data,total_data_length),
        max_distance_via_donnee_vers_via_GND_mm=mm(max(return_dist)))
    return summary,layer_rows,paired_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kicad', type=Path, help='Dossier contenant hote/ et recepteur/.')
    parser.add_argument('sortie', type=Path)
    args = parser.parse_args()
    args.sortie.mkdir(parents=True,exist_ok=True)
    boards, layers, pairs = [], [], []
    for name,path in [('Hote','hote/Hote.kicad_pcb'),('Recepteur','recepteur/Recepteur.kicad_pcb')]:
        summary, board_layers, board_pairs = analyse(args.kicad/path,name)
        boards.append(summary)
        layers.extend(board_layers)
        pairs.extend(board_pairs)
    write_csv(args.sortie/'couches.csv',layers)
    write_csv(args.sortie/'paires.csv',pairs)
    (args.sortie/'synthese.json').write_text(json.dumps(boards,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    main()
