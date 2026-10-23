"""Offline, fail-closed audit of physical station handoffs.

This checks recorded sensor evidence; it does not independently re-simulate a run.
It intentionally cannot certify scheduling, general navigation or material truth.
"""
import math
from .physical_facility import validate_station_network


def audit_handoffs(report):
    failures=[]
    def check(condition,message):
        if not condition:failures.append(message)
    def finite(value):
        return type(value) in (int,float) and math.isfinite(value)
    try:
        network=validate_station_network(report['station_network'])
        routes=[network['transfer']]+network.get('subsequent_transfers',[])
        events=report['station_handoffs']
        check(report.get('status')=='passed','Runner did not pass')
        if 'facility_scheduler' in report:
            scheduler=report['facility_scheduler']
            check(scheduler.get('success') is True and scheduler.get('backend_error') is None,'Scheduler did not complete cleanly')
            check(scheduler.get('evidence_mode')=='live_isaac_physical_dispatch','Unexpected scheduler execution mode')
        check(len(events)==3*len(routes),'Unexpected handoff event count')
        previous=-1
        for index,route in enumerate(routes):
            chunk=events[index*3:index*3+3]
            expected=[(route['source'],'contact_grasp'),(route['destination'],'docked_with_specimen'),(route['destination'],'verified_deposit')]
            check([(e.get('station'),e.get('event')) for e in chunk]==expected,f'Leg {index}: custody sequence mismatch')
            for event in chunk:
                step=event.get('physics_step')
                check(type(step) is int and step>previous,f'Leg {index}: nonmonotonic physics evidence')
                if type(step) is int:previous=step
            if len(chunk)!=3:continue
            grasp=chunk[0] if index else report.get('pickup_transfer',{})
            lift=grasp.get('measured_lift_m')
            forces=grasp.get('bilateral_contact_N') if index else grasp.get('bilateral_grasp_forces_N')
            check(finite(lift) and lift>=.07,f'Leg {index}: insufficient measured lift')
            check(isinstance(forces,list) and len(forces)==2 and all(finite(f) and f>.01 for f in forces),f'Leg {index}: bilateral contact missing')
            error=chunk[2].get('destination_error_m');support=chunk[2].get('support_force_N')
            check(finite(error) and 0<=error<=.01,f'Leg {index}: deposit position invalid')
            check(finite(support) and support>=.04,f'Leg {index}: deposit support missing')
        check(report.get('final_sample_station')==routes[-1]['destination'],'Final sample custody mismatch')
        peak=report.get('peak_obstacle_contact_N')
        check(finite(peak) and 0<=peak<=1.,'Obstacle contact threshold exceeded or absent')
        science=report.get('scientific_process',{})
        check(science.get('scientifically_valid') is True,'Scientific assay invalid or absent')
        for key,limit in [('relative_mass_error',.05),('relative_energy_error',5e-5)]:
            value=science.get(key)
            check(finite(value) and 0<=value<=limit,'Scientific error bound missing or exceeded: '+key)
        measurements=[e['feedback']['measurement'] for e in science.get('events',[]) if e.get('command',{}).get('action')=='weigh' and 'measurement' in e.get('feedback',{})]
        check(bool(measurements),'No sensor measurement evidence')
        for measurement in measurements:
            check(measurement.get('robot_clear') is True and measurement.get('settled') is True,'Measurement not released and settled')
            mass=measurement.get('mass_kg')
            check(finite(mass) and mass>0,'Invalid measured mass')
            check(measurement.get('provenance')=='simulated_sensor' and measurement.get('sensor')=='target_pad_normal_contact','Unexpected measurement source')
            step=measurement.get('physics_step')
            check(type(step) is int and step>events[2]['physics_step'] and (len(routes)==1 or step<events[3]['physics_step']),'Measurement outside measurement-station custody interval')
    except (KeyError,TypeError,ValueError,IndexError) as exc:
        failures.append('Malformed evidence: '+str(exc))
    return dict(status='failed' if failures else 'passed',failures=failures,scope='Recorded sensor and custody consistency; not independent physics replay or scheduler qualification')
