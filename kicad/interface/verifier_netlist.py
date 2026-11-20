#!/usr/bin/env python3
"""Vérifie les données et masses CEM↔MCIO d'une netlist XML native KiCad."""

import argparse
import csv
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def read_nets(filename):
    by_contact = {}
    for net in ET.parse(filename).findall("nets/net"):
        contacts = frozenset((n.attrib["ref"], n.attrib["pin"]) for n in net.findall("node"))
        for contact in contacts:
            if contact in by_contact:
                raise ValueError(f"Contact présent sur plusieurs nets : {contact}")
            by_contact[contact] = contacts
    return by_contact


def check_host_aux(nets, cem, mcio):
    # Les numéros de broches viennent des tables TI LMKDB1102 REY et SN74LVC2G17 DCK.
    groups = [
        [(cem, "A13"), ("U1", "1")],
        [(cem, "A14"), ("U1", "2")],
        [(cem, "A11"), ("U2", "1"), ("U2", "3")],
        [(cem, "A1"), (cem, "B81")],
        [(cem, "A4"), ("U1", "7"), ("U1", "20"), ("U1", "21"),
         ("U1", "11"), ("U1", "12"), ("U1", "15"), ("U2", "2")],
    ]
    for connector, clk_p, clk_n, reset_pin, resistor in [
        (mcio[0], "16", "17", "6", "R1"), (mcio[1], "9", "10", "4", "R2")
    ]:
        groups.extend([
            [(connector, "A11"), ("U1", clk_p)],
            [(connector, "A12"), ("U1", clk_n)],
            [(connector, "B11"), (resistor, "2")],
            [(resistor, "1"), ("U2", reset_pin)],
        ])
    errors = []
    for first, *others in groups:
        if not set(others) <= nets.get(first, frozenset()):
            errors.append(f"Auxiliaires hôte : vérifier {first} ↔ {others}")
    # Chaque départ de l'horloge et du reset doit rester indépendant.
    outputs = [nets.get((connector, pin)) for connector in mcio for pin in ("A11", "A12", "B11")]
    if None in outputs or len(set(outputs)) != len(outputs):
        errors.append("Au moins deux polarités ou sorties d'horloge/reset sont court-circuitées ou absentes.")
    return errors


def check_receiver_aux(nets, cem, primary, secondary):
    groups = [
        [(primary, "B11"), (cem, "A13")], [(primary, "B12"), (cem, "A14")],
        [(primary, "A11"), ("U3", "2")], [("U2", "1"), ("U3", "1")],
        [("U3", "4"), (cem, "A11")],
        [(cem, "A4"), (cem, "A1"), ("U3", "3"), ("U2", "2")],
        [(cem, "B8"), (cem, "A9"), (cem, "A10"), ("U3", "5"), ("U2", "5"), ("U2", "6")],
        [(cem, "B1"), (cem, "B2"), (cem, "B3"), (cem, "A2"), (cem, "A3")],
    ]
    errors = []
    for first, *others in groups:
        if not set(others) <= nets.get(first, frozenset()):
            errors.append(f"Auxiliaires récepteur : vérifier {first} ↔ {others}")
    isolated = [(cem, pin) for pin in ("A4", "A13", "A14", "A11", "B8", "B1", "B10")]
    domains = [nets.get(contact) for contact in isolated]
    if None in domains or len(set(domains)) != len(domains):
        errors.append("Vérifier l'isolement des rails, masses, horloge et reset du slot.")
    for pin in ["A11", "B11", "B12"]:
        contact = (secondary, pin)
        if nets.get(contact) != frozenset([contact]):
            errors.append(f"Auxiliaire du MCIO secondaire utilisé : {contact}")
    return errors


def check(args):
    with Path(__file__).with_name("liaisons_x8x8.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    host = args.role == "hote"
    ports = ["P1", "P2"]
    if len(args.mcio) != len(ports):
        raise ValueError(f"Mode {args.role}, fournir {len(ports)} référence(s) MCIO dans l'ordre P1, P2.")
    if len(set([args.cem, *args.mcio])) != len(ports) + 1:
        raise ValueError("Les références CEM et MCIO doivent être distinctes.")
    nets = read_nets(args.xml)
    errors = []
    for port, connector in zip(ports, args.mcio):
        data = ground = 0
        for row in (entry for entry in rows if entry["port_hote"] == port):
            kind = row["fonction"]
            if kind not in ("GND", "DATA"):
                continue
            mcio = (connector, row[f"contact_{args.role}"])
            # L'entrée J2 optionnelle du récepteur aboutit aux huit voies hautes du même slot.
            cem_side = "hote" if port == "P2" else args.role
            cem = (args.cem, row[f"contact_CEM_{cem_side}"] if kind == "DATA" else "A4")
            actual = nets.get(mcio, frozenset())
            if kind == "DATA":
                data += 1
                # Une liaison point à point n'admet aucune dérivation sur un troisième pad.
                valid = actual == frozenset((cem, mcio))
            else:
                ground += 1
                valid = cem in actual
            if not valid:
                errors.append(f"{port} {kind} : attendu {cem[0]}.{cem[1]} ↔ {mcio[0]}.{mcio[1]}")
        if (data, ground) != (32, 26):
            raise ValueError(f"Matrice incomplète sur {port} : {data} données, {ground} masses.")
        print(f"{port} ({connector}) : {data} trajets de données et {ground} contacts de masse examinés.")
    if host:
        errors.extend(check_host_aux(nets, args.cem, args.mcio))
        print("Connexion des tampons d'horloge et de reset et boucle de présence hôte examinées.")
    else:
        errors.extend(check_receiver_aux(nets, args.cem, *args.mcio))
        print("Horloge et reset primaires, isolement des rails CEM et auxiliaires du MCIO secondaire examinés.")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Tous les trajets examinés concordent avec la matrice.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=["hote", "recepteur"])
    parser.add_argument("xml", type=Path, help="Netlist exportée avec kicad-cli sch export netlist --format kicadxml")
    parser.add_argument("cem", help="Désignateur du connecteur PCIe CEM")
    parser.add_argument("mcio", nargs="+", help="Désignateur(s) MCIO, dans l'ordre des ports")
    try:
        sys.exit(check(parser.parse_args()))
    except (OSError, ET.ParseError, ValueError, KeyError) as error:
        sys.exit(str(error))
