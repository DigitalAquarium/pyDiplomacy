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