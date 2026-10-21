"""Live facility dispatch boundary. No fake physical success or default callbacks."""
from .facility import Facility, validate_facility
from .physical_facility import validate_station_network


def scheduler_config(network):
    network=validate_station_network(network)
    routes=[network['transfer']]+network.get('subsequent_transfers',[])
    if not network.get('subsequent_transfers'):raise ValueError('Archive transfer required')
    source=routes[0]['source'];measurement=routes[0]['destination'];archive=routes[-1]['destination']
    nodes={s['id']:s['dock_xy_m'] for s in network['stations']};edges=[]
    for i,route in enumerate(routes):
        previous=route['source']
        for j,xy in enumerate(route['waypoints_m']):
            node=route['destination'] if j==len(route['waypoints_m'])-1 else f'route-{i}-{j}'
            nodes[node]=xy;edges.append([previous,node]);previous=node
    c=dict(schema_version='facility-1',id='physical-mobile-workflow',max_actions=100,
        robot=dict(kind='mobile_manipulator',start_node=source,footprint_radius_m=.6,speed_m_s=.1,station_envelope_m=1.,dock_position_tolerance_m=.005,dock_yaw_tolerance_deg=1.,accepts=['specimen'],transport_requires_stow=True,transport_storage='secured_grasp'),
        layout=dict(room_size_m=[20,20],nodes=nodes,edges=edges,obstacles=[],stations={s['id']:dict(device='measurement' if s['id']==measurement else 'storage',role='archive' if s['id']==archive else 'preparation',position_m=s['sample_position_m'],yaw_deg=0,dock_node=s['id'],slots=['pad']) for s in network['stations']}),
        catalog=dict(measurement=dict(capabilities=['weigh','elastic'],accepts=['specimen']),storage=dict(capabilities=[],accepts=['specimen'])),
        samples=[dict(id='specimen',station=source,slot='pad',carrier='specimen')],
        workflow=dict(id='physical-contact-and-elastic',steps=[
            dict(id='identify',kind='identify',requires=[]),
            dict(id='weigh',kind='process',requires=['identify'],capability='weigh',duration_s=1.,provider='physical_contact_mass'),
            dict(id='elastic',kind='process',requires=['weigh'],capability='elastic',duration_s=1.,provider='physical_elastic_assay'),
            dict(id='archive',kind='archive',requires=['elastic'],destination_role='archive')]))
    validate_facility(c);return c


class PhysicalSchedulerBackend:
    evidence_mode='live_isaac_physical_dispatch'
    def __init__(self,network,*,pick,place,secure,retained,transport,docking):
        self.network=network;self.pick=pick;self.place=place;self.secure=secure
        self.retained=retained;self.transport=transport;self.docking=docking
    def reset(self,config):
        self.config=config;self.station=self.network['transfer']['source'];self.sample_station=self.station
        self.held=False;self.secured=False;self.events=[]
    def navigate(self,path):
        destination=path[-1]
        if destination==self.station:return dict(accepted=True)
        if not self.held or not self.secured:raise RuntimeError('Physical travel requires secured specimen')
        routes=[self.network['transfer']]+self.network.get('subsequent_transfers',[])
        route=next((r for r in routes if r['source']==self.station and r['destination']==destination),None)
        if route is None:raise ValueError('No qualified physical route for requested transfer')
        expected=[self.config['layout']['nodes'][n] for n in path[1:]]
        if expected!=route['waypoints_m']:raise ValueError('Scheduler and physical route disagree')
        self.transport(route);self.station=destination
        self.events.append(dict(action='navigate',destination=destination));return dict(accepted=True)
    def dock(self,station,refine):
        if station!=self.station:raise ValueError('Physical station mismatch')
        return self.docking(station,refine)
    def transfer(self,sample,station,operation):
        if sample!='specimen':raise ValueError('Unbound physical sample')
        if operation=='pick':
            if self.held or self.sample_station!=station or station!=self.station:raise ValueError('Physical custody mismatch')
            self.pick(station);self.held=True;self.sample_station=None
        elif operation=='stow':
            if station!='secured_grasp' or not self.held:raise ValueError('Secured-grasp transport required')
            self.secure();self.retained();self.secured=True
        elif operation=='unstow':
            if station!='secured_grasp' or not self.held or not self.secured:raise ValueError('No secured load')
            self.retained();self.secured=False
        elif operation=='place':
            if not self.held or self.secured or station!=self.station:raise ValueError('Invalid physical deposit')
            self.place(station);self.held=False;self.sample_station=station
        else:raise ValueError('Unsupported physical operation')
        self.events.append(dict(action=operation,sample=sample,station=station))
        return dict(accepted=True,evidence_mode=self.evidence_mode)


class PhysicalProviders:
    capture_on_complete=True
    def __init__(self,backend,science,measurement_station):
        self.backend=backend;self.science=science;self.station=measurement_station
    def diagnostic(self,sample,repair=False):
        if self.backend.sample_station!=self.station or self.backend.held:raise RuntimeError('Instrument is not physically loaded')
        action=dict(action='withdraw_support' if repair else 'inspect_support')
        response=self.science.execute(action)
        self.science.events.append(dict(command=action,feedback=response))
        return response
    def result(self,provider,sample,job):
        if self.backend.sample_station!=self.station or self.backend.held:raise RuntimeError('Instrument is not physically loaded')
        action={'physical_contact_mass':dict(action='weigh'),'physical_elastic_assay':dict(action='elastic_test',force_N=-10.)}.get(provider)
        if action is None:raise ValueError('Unbound physical provider')
        response=self.science.execute(action)
        self.science.events.append(dict(command=action,feedback=response))
        if response['outcome']!='accepted':raise RuntimeError('Physical instrument rejected observation')
        return dict(sample_id=sample['id'],job_id=job,**response)
