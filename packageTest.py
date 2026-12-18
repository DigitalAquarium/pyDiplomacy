import math
import re
import xml.etree.ElementTree as ET
from diplomacy import Map, Power, Game
from diplomacy.engine.renderer import Renderer
STARTING_HOME_PROVINCES = {
    'AUSTRIA': ['BOH', 'TYR', 'GAL'],
    'ENGLAND': ['CLY', 'YOR', 'WAL'],
    'FRANCE':  ['PIC', 'BUR', 'GAS'],
    'GERMANY': ['RUH', 'PRU', 'SIL'],
    'ITALY':   ['PIE', 'TUS', 'APU'],
    'RUSSIA':  ['FIN', 'LVN', 'UKR'],
    'TURKEY':  ['ARM', 'SYR'],
}

g = Game()
for power_name, locs in STARTING_HOME_PROVINCES.items():
    g.powers[power_name].influence.extend(locs)

g.renderer = Renderer(g, svg_path="base.svg")
svg = g.render()
with open('game.svg', 'w') as output_file:
    output_file.write(svg)

print(g.phase)
units_by_power = {
    power_name: power.units
    for power_name, power in g.powers.items()
}
print(units_by_power)

scs = g.map.centers
owned_scs = {sc for power in scs.values() for sc in power}
scs["NEUTRAL"] = set(g.map.scs) - owned_scs
print(scs)

possible_orders = g.get_all_possible_orders()
print(g.get_current_phase())
austria_legal_moves = {
    loc: possible_orders[loc]
    for loc in g.get_orderable_locations('AUSTRIA')
}
print(austria_legal_moves)

from typing import Literal
from pydantic import create_model


def build_turn_orders_model(game, power_name: str):
    possible_orders = game.get_all_possible_orders()
    orderable_locs = game.get_orderable_locations(power_name)

    fields = {}
    for loc in orderable_locs:
        valid_moves = tuple(possible_orders[loc])
        if valid_moves:
            # Field name e.g. "VIE" or "STP_SC" (slashes aren't valid Python identifiers)
            field_name = loc.replace("/", "_")
            fields[field_name] = (Literal[valid_moves], ...)
    print(fields)

    return create_model(f"{power_name}Orders", **fields)

b = build_turn_orders_model(g,"AUSTRIA")
print(g.powers.keys())

game = g
# ---------------------------------------------------------
# 1. MOVEMENT PHASE (S1901M)
# Tests: Armies, Fleets, Hold, Support-Hold, Support-Move,
#        Convoy wave + VIA move, short/medium/long moves,
#        and multi-coast fleets.
# ---------------------------------------------------------
game.set_units("ENGLAND", ["A LON", "F NTH", "F EDI"], reset=True)
game.set_units("FRANCE",  ["A PAR", "A BUR", "A MAR", "A GAS"], reset=True)
game.set_units("GERMANY", ["A MUN", "A RUH", "A BER"], reset=True)
game.set_units("ITALY",   ["F TYS", "F ION", "A VEN"], reset=True)
game.set_units("AUSTRIA", ["F NAP", "A VIE", "A BUD"], reset=True)
game.set_units("RUSSIA",  ["A MOS", "F STP/SC", "F SEV", "A WAR"], reset=True)
game.set_units("TURKEY",  ["F ANK", "A CON", "A SMY"], reset=True)

game.set_orders("ENGLAND", ["A LON - BEL VIA", "F NTH C A LON - BEL", "F EDI - NRG"])
game.set_orders("FRANCE",  ["A PAR - BUR", "A BUR H", "A MAR H", "A GAS S A MAR H"])
game.set_orders("GERMANY", ["A MUN - BUR", "A RUH S A MUN - BUR", "A BER - PRU"])
game.set_orders("ITALY",   ["F TYS - NAP", "F ION S F TYS - NAP", "A VEN - TYR"])
game.set_orders("AUSTRIA", ["F NAP H", "A VIE - GAL", "A BUD - SER"])
game.set_orders("RUSSIA",  ["A MOS - UKR", "F STP/SC - BOT", "F SEV - BLA", "A WAR H"])
game.set_orders("TURKEY",  ["F ANK - ARM", "A CON - BUL", "A SMY - SYR"])

def normalize_diplomacy_svg(
    svg_text: str,
    results: dict[str, list[str]] | None = None,
    extend_arrow_px: float = 14.0,
    support_hold_radius_px: float = 13.0,
) -> str:
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    ET.register_namespace("jdipNS", "svg.dtd")

    root = ET.fromstring(svg_text)

    order_layer = next(
        (el for el in root.iter() if el.attrib.get("id") == "OrderLayer"),
        None,
    )
    if order_layer is None:
        return svg_text

    order_layer.set("transform", "translate(-20, -20)")

    # Map unit origins (shifted +20 to match OrderLayer's raw coords) for result/retreat lookup
    failed_origins = []
    unit_layer = next((el for el in root.iter() if el.attrib.get("id") == "UnitLayer"), None)
    if unit_layer is not None and results:
        for child in unit_layer:
            if not child.tag.endswith("use"):
                continue
            uid = child.attrib.get("id", "")
            href = next((v for k, v in child.attrib.items() if k.endswith("href")), "")
            if uid.startswith("unit_") and href in ("#Army", "#Fleet"):
                unit_key = f"{'A' if href == '#Army' else 'F'} {uid[5:]}"
                if results.get(unit_key):
                    failed_origins.append(
                        (float(child.attrib["x"]) + 20.0, float(child.attrib["y"]) + 20.0)
                    )

    dislodged_origins = []
    dislodged_layer = next(
        (el for el in root.iter() if el.attrib.get("id") == "DislodgedUnitLayer"),
        None,
    )
    if dislodged_layer is not None:
        for child in dislodged_layer:
            if child.tag.endswith("use") and "x" in child.attrib and "y" in child.attrib:
                dislodged_origins.append(
                    (float(child.attrib["x"]) + 20.0, float(child.attrib["y"]) + 20.0)
                )

    def matches_origin(x: float, y: float, origins: list[tuple[float, float]]) -> bool:
        return any(math.hypot(x - ox, y - oy) < 1.0 for ox, oy in origins)

    for group in list(order_layer.iter()):
        if not group.tag.endswith("g"):
            continue

        support_line = None
        hold_ring = None
        convoy_lines = []
        convoy_badge = None

        for child in list(group):
            tag = child.tag.split("}")[-1]
            cls = child.attrib.get("class", "")

            if "shadow" in cls:
                group.remove(child)
                continue

            if tag == "line" and "supportorder" in cls:
                support_line = child
            elif tag == "line" and "convoyorder" in cls:
                convoy_lines.append(child)
            elif tag == "use":
                href = next((v for k, v in child.attrib.items() if k.endswith("href")), "")
                if href == "#SupportHoldUnit":
                    hold_ring = child
                elif href == "#ConvoyTriangle":
                    convoy_badge = child

        # 1. Backstabbr convoys: place wave badge over each convoying fleet, remove extra lines
        if convoy_badge is not None and convoy_lines:
            fx = float(convoy_lines[0].attrib["x1"])
            fy = float(convoy_lines[0].attrib["y1"])
            for line in convoy_lines:
                group.remove(line)
            convoy_badge.set("x", f"{fx - 10.0:.2f}")
            convoy_badge.set("y", f"{fy - 11.5:.2f}")
            convoy_badge.set("width", "20")
            convoy_badge.set("height", "10")

        # 2. Snap support-hold dashed lines to their sibling #SupportHoldUnit ring
        if support_line is not None and hold_ring is not None:
            x1, y1 = float(support_line.attrib["x1"]), float(support_line.attrib["y1"])
            if matches_origin(x1, y1, failed_origins):
                support_line.set("class", f"{support_line.attrib.get('class', '')} failedorder".strip())

            tx = float(hold_ring.attrib["x"]) + float(hold_ring.attrib["width"]) / 2.0
            ty = float(hold_ring.attrib["y"]) + float(hold_ring.attrib["height"]) / 2.0
            dx, dy = tx - x1, ty - y1
            dist = math.hypot(dx, dy)
            if dist > support_hold_radius_px:
                support_line.set("x2", f"{tx - (dx / dist) * support_hold_radius_px:.2f}")
                support_line.set("y2", f"{ty - (dy / dist) * support_hold_radius_px:.2f}")

    # 3. Extend arrows and color failed/retreat orders
    for elem in order_layer.iter():
        if elem.attrib.get("marker-end") != "url(#arrow)":
            continue

        tag = elem.tag.split("}")[-1]

        if tag == "line":
            x1, y1 = float(elem.attrib["x1"]), float(elem.attrib["y1"])
            x2, y2 = float(elem.attrib["x2"]), float(elem.attrib["y2"])

            if matches_origin(x1, y1, dislodged_origins):
                elem.set("class", f"{elem.attrib.get('class', '')} retreatorder".strip())
                elem.set("marker-end", "url(#retreat-arrow)")
            elif matches_origin(x1, y1, failed_origins):
                elem.set("class", f"{elem.attrib.get('class', '')} failedorder".strip())
                elem.set("marker-end", "url(#failed-arrow)")

            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy)
            if dist > 0:
                elem.set("x2", f"{x2 + (dx / dist) * extend_arrow_px:.2f}")
                elem.set("y2", f"{y2 + (dy / dist) * extend_arrow_px:.2f}")

        elif tag == "path" and "d" in elem.attrib:
            d = elem.attrib["d"]
            pairs = re.findall(r"(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)", d)
            if len(pairs) >= 2:
                x1, y1 = float(pairs[0][0]), float(pairs[0][1])
                if matches_origin(x1, y1, failed_origins):
                    elem.set("class", f"{elem.attrib.get('class', '')} failedorder".strip())
                    elem.set("marker-end", "url(#failed-arrow)")

                cx, cy = float(pairs[-2][0]), float(pairs[-2][1])
                x2, y2 = float(pairs[-1][0]), float(pairs[-1][1])
                dx, dy = x2 - cx, y2 - cy
                dist = math.hypot(dx, dy)
                if dist > 0:
                    nx = x2 + (dx / dist) * extend_arrow_px
                    ny = y2 + (dy / dist) * extend_arrow_px
                    d = re.sub(
                        r"-?\d+(?:\.\d+)?,-?\d+(?:\.\d+)?\s*$",
                        f"{nx:.2f},{ny:.2f}",
                        d,
                    )
                    elem.set("d", d)

    return ET.tostring(root, encoding="unicode")

svg = g.render()
r = game.process().results
svg = normalize_diplomacy_svg(svg,results=r)
with open('test_1_movement.svg', 'w') as output_file:
    output_file.write(svg)

# ---------------------------------------------------------
# 2. RETREAT PHASE (S1901R)
# Adjudicating S1901M dislodges France's A BUR and Austria's
# F NAP, automatically entering S1901R.
# Tests: DislodgedArmy, DislodgedFleet, and Retreat arrows.
# ---------------------------------------------------------

game.set_orders("FRANCE",  ["A BUR R PIC"])
game.set_orders("AUSTRIA", ["F NAP R APU"])

svg = g.render()
r = game.process().results
svg = normalize_diplomacy_svg(svg,results=r)
with open('test_2_movement.svg', 'w') as output_file:
    output_file.write(svg)

# ---------------------------------------------------------
# 3. ADJUSTMENT PHASE (W1901A)
# Process retreats -> F1901M -> empty F1901M -> W1901A.
# Give Russia fewer SCs than units so it must disband.
# Tests: BuildUnit (Army & Fleet) and RemoveUnit (Army & Fleet).
# ---------------------------------------------------------
game.process()  # Skips F1901M -> enters W1901A

game.set_centers("RUSSIA", ["MOS", "WAR"], reset=True)

game.set_orders("FRANCE",  ["F BRE B"])
game.set_orders("GERMANY", ["A MUN B"])
game.set_orders("ENGLAND",["F LON B"])
game.set_orders("RUSSIA",  ["A WAR D", "F BLA D"])

svg = g.render()
r = game.process().results
svg2 = g.render()
svg = normalize_diplomacy_svg(svg,results=r)
with open('test_3_movement.svg', 'w') as output_file:
    output_file.write(svg)

print(svg)