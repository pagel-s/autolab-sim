"""Rebuild the two explicit facility examples; never rewrites legacy campaigns."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'configs/facilities'


def write(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/name).write_text(json.dumps(value, indent=2)+'\n')


def layout(devices):
    nodes = {'home': [-.8, 0], 'aisle_left': [-2, 0], 'aisle_middle': [0, 0], 'aisle_right': [2, 0]}
    edges = [['home', 'aisle_left'], ['home', 'aisle_middle'], ['aisle_middle', 'aisle_right']]
    stations, obstacles = {}, []
    for i, (sid, device, role, slots) in enumerate(devices):
        x = (-2, 0, 2)[i % 3]
        y = 1.65 if i < 3 else -1.65
        dock = sid+'_dock'
        nodes[dock] = [x, .50 if i < 3 else -.50]
        edges.append([('aisle_left', 'aisle_middle', 'aisle_right')[i % 3], dock])
        stations[sid] = dict(device=device, role=role, position_m=[x, y, .82],
            yaw_deg=0 if i < 3 else 180, dock_node=dock, slots=slots)
        obstacles.append(dict(id=sid+'_bench', center=[x, y], size=[1.25, .9]))
    return dict(room_size_m=[8, 7], stations=stations, nodes=nodes, edges=edges, obstacles=obstacles,
                provenance='Proposed modular room; dimensions and docking graph are engineering assumptions, not a reconstruction.')


def main():
    write('mobile.robot.json', dict(kind='mobile_manipulator', start_node='home',
        footprint_radius_m=.65, speed_m_s=.4, station_envelope_m=1.25,
        dock_position_tolerance_m=.005, dock_yaw_tolerance_deg=.5,
        accepts=['build_plate', 'specimen_carrier', 'plate_carrier'],
        transport_requires_stow=True,
        control='navigate then dock; manipulation while stationary',
        physics_status='contract only; no wheel dynamics or mobile manipulation validation'))
    catalog = {}
    for name, caps, accepts, asset in (
        ('printer', ['fabricate', 'cool'], ['build_plate'], 'fdm_printer.usda'),
        ('cooling_transfer', ['condition', 'detach'], ['build_plate', 'specimen_carrier'], 'cooling_transfer.usda'),
        ('balance', ['weigh'], ['specimen_carrier'], 'balance.usda'),
        ('compression', ['compress'], ['specimen_carrier'], 'compression_guarded.usda'),
        ('specimen_storage', [], ['specimen_carrier'], 'specimen_rack.usda'),
        ('plate_storage', [], ['plate_carrier'], 'plate_rack.usda'),
        ('incubator', ['incubate'], ['plate_carrier'], 'incubator.usda'),
        ('reader', ['fluorescence'], ['plate_carrier'], 'reader.usda'),
    ):
        catalog[name] = dict(capabilities=caps, accepts=accepts, asset=asset)
    catalog['compression']['guarded'] = True
    write('devices.catalog.json', catalog)
    materials = layout([
        ('printer_a', 'printer', 'fabrication', ['bed']),
        ('printer_b', 'printer', 'fabrication', ['bed']),
        ('transfer', 'cooling_transfer', 'preparation', ['nest']),
        ('balance', 'balance', 'measurement', ['pan']),
        ('compression', 'compression', 'measurement', ['fixture']),
        ('archive', 'specimen_storage', 'archive', ['a', 'b', 'c']),
    ])
    materials['stations']['balance']['dock_error_m'] = .018
    materials['stations']['transfer']['retained_carrier_slots'] = ['return_a', 'return_b']
    materials['stations']['balance']['identification_scanner'] = True
    write('materials.layout.json', materials)
    write('materials.workflow.json', dict(id='bear_fabrication_and_testing',
        source='https://doi.org/10.1126/sciadv.aaz1708',
        adaptation='Two-printer room/mobile transport and removable plates are engineering adaptations. Printing, thermal conditioning and detachment are process contracts, not material/adhesion solvers. Durations are benchmark assumptions. Empty plates are retained in finite return slots.',
        steps=[
            dict(id='identify', kind='identify', requires=[]),
            dict(id='print', kind='process', capability='fabricate', requires=['identify'],
                 duration_s=120, provider='process_event', handling_locked_until='cool'),
            dict(id='cool', kind='process', capability='cool', requires=['print'], duration_s=40, provider='process_event'),
            dict(id='condition', kind='process', capability='condition', requires=['cool'], duration_s=40, provider='process_event'),
            dict(id='detach', kind='process', capability='detach', requires=['condition'], duration_s=10,
                 provider='process_event', input_carrier='build_plate', output_carrier='specimen_carrier', retain_input_carrier=True),
            dict(id='verify', kind='identify', requires=['detach'], station_capability='weigh'),
            dict(id='weigh', kind='process', capability='weigh', requires=['verify'], duration_s=5, provider='bear_mass'),
            dict(id='compress', kind='process', capability='compress', requires=['weigh'], duration_s=30, provider='bear_compression'),
            dict(id='archive', kind='archive', requires=['compress'], destination_role='archive'),
        ]))
    biology = layout([
        ('input', 'plate_storage', 'input', ['a', 'b']),
        ('incubator_a', 'incubator', 'incubation', ['load']),
        ('incubator_b', 'incubator', 'incubation', ['load']),
        ('reader_a', 'reader', 'measurement', ['drawer']),
        ('reader_b', 'reader', 'measurement', ['drawer']),
        ('archive', 'plate_storage', 'archive', ['a', 'b', 'c']),
    ])
    biology['stations']['reader_a']['downtime_s'] = [[0, 400]]
    write('biology.layout.json', biology)
    write('biology.workflow.json', dict(id='prepared_cell_free_plates',
        source='https://doi.org/10.1038/s41467-020-15798-5',
        adaptation='Prepared plates and recorded endpoints. Room/mobile transport are an engineering adaptation; incubation time is a benchmark assumption, not a fitted yield model.',
        steps=[
            dict(id='identify', kind='identify', requires=[]),
            dict(id='incubate', kind='process', capability='incubate', requires=['identify'], duration_s=180, provider='process_event'),
            dict(id='read', kind='process', capability='fluorescence', requires=['incubate'], duration_s=20, provider='cell_free_controls'),
            dict(id='archive', kind='archive', requires=['read'], destination_role='archive'),
        ]))
    for domain in ('materials', 'biology'):
        samples = [
            dict(id='specimen-001', carrier='build_plate', station='printer_a', slot='bed',
                 source=dict(kind='bear', campaign=1, n=8, theta=75, r=2, t=.7)),
            dict(id='specimen-002', carrier='build_plate', station='printer_b', slot='bed',
                 source=dict(kind='bear', campaign=1, n=6, theta=0, r=1.5, t=.7))
        ] if domain == 'materials' else [
            dict(id='plate-'+lysate, carrier='plate_carrier', station='input', slot=slot,
                 source=dict(kind='cell_free', lysate=lysate)) for lysate, slot in [('ORI', 'a'), ('AB', 'b')]]
        write(domain+'.facility.json', dict(schema_version='facility-1', id=domain+'-mobile-facility',
            layout=domain+'.layout.json', workflow=domain+'.workflow.json',
            catalog='devices.catalog.json', robot='mobile.robot.json', samples=samples, max_actions=350))


if __name__ == '__main__':
    main()
