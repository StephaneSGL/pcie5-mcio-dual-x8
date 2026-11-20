#!/usr/bin/env python3
"""Repère des tronçons où la distance d'axe à axe dépasse un seuil géométrique."""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

from mesurer_routage import DATA, Segment, children, distance_to_segment, field, parse, xy


def paths(segments):
    """Oriente les segments connectés en chaînes continues sur une seule couche."""
    adjacency = defaultdict(list)
    for index, segment in enumerate(segments):
        adjacency[segment.start].append(index)
        adjacency[segment.end].append(index)
    if any(len(edges) > 2 for edges in adjacency.values()):
        raise ValueError("Embranchement DATA sur une même couche.")
    used = set()
    for point, edges in adjacency.items():
        if len(edges) != 1 or edges[0] in used:
            continue
        index = edges[0]
        chain = []
        while index not in used:
            used.add(index)
            segment = segments[index]
            other = segment.end if segment.start == point else segment.start
            chain.append((point, other))
            point = other
            candidates = [i for i in adjacency[point] if i not in used]
            if not candidates:
                break
            index = candidates[0]
        yield chain
    if len(used) != len(segments):
        raise ValueError("Boucle détectée sur la couche.")


def interpolate(start, end, f):
    return tuple(a + f*(b-a) for a,b in zip(start,end))


def wide_spans(chain, mates, threshold, step):
    """Retourne des intervalles continus classés à partir de leur point milieu."""
    span = None
    for start,end in chain:
        length = math.dist(start,end)
        count = max(1,math.ceil(length/step))
        for i in range(count):
            midpoint = interpolate(start,end,(i+.5)/count)
            distance = min(distance_to_segment(midpoint,s) for s in mates)
            if distance <= threshold:
                if span:
                    yield span
                span = None
                continue
            if span is None:
                span = dict(start=interpolate(start,end,i/count), length=0, max_distance=0)
            span['end'] = interpolate(start,end,(i+1)/count)
            span['length'] += length/count
            span['max_distance'] = max(span['max_distance'],distance)
    if span:
        yield span


def read_data_traces(path):
    board = parse(path.read_text(encoding='utf8'))
    names = {node[1]:node[2] for node in children(board,'net')}
    traces = defaultdict(list)
    if children(board,'arc'):
        raise ValueError("Cette version traite uniquement les pistes rectilignes.")
    for row in children(board,'segment'):
        net = names[field(row,'net')[0]]
        if DATA.fullmatch(net):
            layer = field(row,'layer')[0]
            traces[net,layer].append(Segment(xy(row,'start'),xy(row,'end'),layer,float(field(row,'width')[0])))
    return traces


def measure(path, board, threshold, step):
    traces = read_data_traces(path)
    for (net,layer),segments in traces.items():
        match = DATA.fullmatch(net)
        lane = int(match[2])
        port = 1 + lane // 8
        mate = net[:-1] + ('N' if match[3]=='P' else 'P')
        others = traces.get((mate,layer),[])
        if not others:
            continue
        for chain in paths(segments):
            for run in wide_spans(chain,others,threshold,step):
                yield dict(carte=board,net=net,voie=lane,port=port,
                    actif_x8x8='oui' if board=='Hote' or port==1 else 'non',
                    couche=layer,piste_mm=segments[0].width,longueur_mm=round(run['length'],5),
                    x_debut_mm=round(run['start'][0],5),y_debut_mm=round(run['start'][1],5),
                    x_fin_mm=round(run['end'][0],5),y_fin_mm=round(run['end'][1],5),
                    distance_axes_max_mm=round(run['max_distance'],6))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kicad',type=Path)
    parser.add_argument('csv',type=Path)
    parser.add_argument('--seuil',type=float,default=0.70)
    parser.add_argument('--pas',type=float,default=0.10)
    args=parser.parse_args()
    if args.seuil <= 0 or args.pas <= 0:
        parser.error('Le pas et le seuil doivent être positifs.')
    rows = []
    for name,relative in [('Hote','hote/Hote.kicad_pcb'),('Recepteur','recepteur/Recepteur.kicad_pcb')]:
        rows.extend(measure(args.kicad/relative,name,args.seuil,args.pas))
    rows.sort(key=lambda r:-r['longueur_mm'])
    if not rows:
        raise SystemExit('Aucun tronçon au-dessus du seuil.')
    with args.csv.open('w',newline='',encoding='utf8') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

if __name__=='__main__':
    main()
