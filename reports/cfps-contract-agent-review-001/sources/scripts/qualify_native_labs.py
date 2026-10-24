"""Qualify complete mobile laboratories in one native GPU simulation process.

Uses exact odometry and differential IK reference skills. A scene-only smoke
check is explicitly separate from complete physical workflow qualification.
Run with the pinned Isaac Lab-Arena Python, under reports/.lab-gpu-owner.lock.
"""
import argparse
import hashlib
import json
import sys
import traceback
import signal
import threading
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--template', type=Path, default=ROOT/'reports/native-lab-template-001/native-lab.usdc')
parser.add_argument('--network', type=Path, default=ROOT/'configs/facilities/materials.physical-network-archive.json')
parser.add_argument('--world-bundle',type=Path,help='Frozen explicit per-world spatial room scenes/networks; sequential native cloning')
parser.add_argument('--backend-config', type=Path, default=ROOT/'configs/facilities/native-mobile-backend.json')
parser.add_argument('--num-envs', type=int, default=2)
parser.add_argument('--stage', choices=('scene', 'drive', 'balance', 'pickup', 'archive', 'workflow'), default='workflow')
parser.add_argument('--start-docked', action='store_true', help='Omit initial navigation for manipulation debugging')
parser.add_argument('--cameras', action='store_true', help='Capture actual native camera snapshots; no video production')
parser.add_argument('--diagnostic-views',action='store_true',help='Freeze three actual station-relative camera views at public scientific action boundaries')
parser.add_argument('--science-plan', type=Path, help='Agent-authored measurement commands; syntax validation does not enforce scientific validity')
parser.add_argument('--control-port',type=int,help='Local public scientific control, with one independent asynchronous channel per world')
parser.add_argument('--control-protocol',type=int,choices=(1,2),default=1)
parser.add_argument('--control-session-id',help='Protocol 2 owner identity, not an authentication credential')
parser.add_argument('--command-budget',type=int,default=20)
parser.add_argument('--episodes-per-world',type=int,default=1,help='Protocol 2: explicit episode-boundary resets, applied only by the simulator')
parser.add_argument('--physical-cases', type=Path, help='Frozen per-world fixture variations; private evaluator/scene input')
parser.add_argument('--process-provider', choices=('linear','hyperelastic','recorded_compression','spatial'),default='linear',help='Numerical instrument, published replay, or opt-in room spatial process')
parser.add_argument('--specimens',type=Path,help='Private per-world specimen mass/source inputs; protocol 2 only')
parser.add_argument('--placement-cases',type=Path,help='Private bounded loading perturbations, physically applied by initialization or the robot; protocol 2 only')
parser.add_argument('--max-steps', type=int, default=180000)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
args.cancelled=threading.Event()
args.control_bridge=None
if args.control_port is not None and (args.science_plan or args.stage not in ('balance','workflow') or not 0<=args.control_port<=65535):
    parser.error('control-port requires balance/workflow, valid local port and no fixed science-plan')
if args.diagnostic_views and (not args.cameras or args.control_port is None):parser.error('diagnostic-views requires cameras and public control')
if not 1<=args.command_budget<=20 or not 1<=args.episodes_per_world<=64:parser.error('Command/episode budgets outside declared limits')
if (args.control_protocol==2 and args.control_port is None) or (args.control_protocol==1 and (args.command_budget!=20 or args.episodes_per_world!=1)):
    parser.error('Episode/command budget changes require public control protocol 2')
if args.control_protocol==2:
    args.control_session_id=args.control_session_id or uuid.uuid4().hex
    if not args.control_session_id.isalnum() or len(args.control_session_id)>64:parser.error('Alphanumeric session id required')
if not 1 <= args.num_envs <= 64:
    parser.error('num-envs must be 1..64')
args.world_bundle_data=None
if args.world_bundle:
    from labenv.room_worlds import load_bundle
    if args.process_provider!='spatial' or args.stage not in ('scene','workflow'):parser.error('Room-world bundles require spatial scene/workflow execution')
    args.world_bundle_data=load_bundle(args.world_bundle,args.num_envs)
    args.template=args.world_bundle_data['templates'][0]
    args.network=args.world_bundle.parent/args.world_bundle_data['manifest']['worlds'][0]['network']
if args.science_plan:
    from labenv.native_scientific_plan import compile_plan
    args.science_plan_data = json.loads(args.science_plan.read_text())
    compile_plan(args.science_plan_data)
    if any(c['action']=='recenter_on_balance' for c in args.science_plan_data['commands']):parser.error('Regrasp plans require protocol 2 session delivery')
    if args.stage not in ('balance', 'workflow'):
        parser.error('science-plan requires balance or workflow stage')
else:
    args.science_plan_data = None
if args.physical_cases:
    from labenv.native_scientific_plan import validate_physical_cases
    args.physical_cases_data=json.loads(args.physical_cases.read_text())
    validate_physical_cases(args.physical_cases_data,args.num_envs)
else:
    args.physical_cases_data=None
args.specimens_data=None
args.placement_cases_data=None
if args.placement_cases:
    from labenv.native_placement import validate_placement_cases
    args.placement_cases_data=json.loads(args.placement_cases.read_text());validate_placement_cases(args.placement_cases_data,args.num_envs)
    if args.control_protocol!=2 or args.stage not in ('balance','workflow'):parser.error('Placement cases require protocol 2 balance/workflow')
if args.specimens:
    from labenv.native_specimens import validate_specimens
    args.specimens_data=json.loads(args.specimens.read_text());validate_specimens(args.specimens_data,args.num_envs)
    if args.control_protocol!=2:parser.error('Variable specimens require protocol 2')
if args.process_provider=='recorded_compression':
    if args.specimens_data is None:parser.error('Recorded compression requires explicit specimens')
    from labenv.native_recorded_process import specimen_record
    for row in args.specimens_data['specimens']:specimen_record(row)
args.output.mkdir(parents=True, exist_ok=False)
if args.process_provider=='spatial':
    from labenv.room_scientific import validate_room_network
    validate_room_network(json.loads(args.network.read_text()))
    if args.control_protocol!=2 and args.stage!='scene':parser.error('Spatial room profile requires independently controlled protocol 2')
sources = {p.name: p.read_bytes() for p in
           (Path(__file__), ROOT/'labenv/native_lab_runner.py', ROOT/'labenv/native_jobs.py',
            ROOT/'labenv/elastic_process.py', ROOT/'labenv/mobile_science.py',
            ROOT/'labenv/native_scientific_plan.py', ROOT/'labenv/balance_acquisition.py',
            ROOT/'labenv/native_process.py',ROOT/'labenv/hyperelastic_process.py',ROOT/'labenv/native_navigation.py',
            ROOT/'labenv/gpu_lease.py')}
sources['native_control.py']=(ROOT/'labenv/native_control.py').read_bytes()
sources['native_session_control.py']=(ROOT/'labenv/native_session_control.py').read_bytes()
for name,path in [('native_specimens.py',ROOT/'labenv/native_specimens.py'),('native_recorded_process.py',ROOT/'labenv/native_recorded_process.py'),('recorded_materials.py',ROOT/'scripts/recorded_materials.py')]:sources[name]=path.read_bytes()
sources['native_placement.py']=(ROOT/'labenv/native_placement.py').read_bytes()
sources['native_dynamics.py']=(ROOT/'labenv/native_dynamics.py').read_bytes()
for name in ('native_support.py','native_support_audit.py'):sources[name]=(ROOT/'labenv'/name).read_bytes()
if args.process_provider=='spatial':
    for name in ('room_scientific.py','room_instrument_runtime.py','spatial_process.py','spatial_process_kernels.py','spatial_fem.py','architected_geometry.py','room_architectures.py','native_instrument_detail.py','room_worlds.py'):
        sources[name]=(ROOT/'labenv'/name).read_bytes()
if args.world_bundle:
    sources['room_world_scene.py']=(ROOT/'labenv/room_world_scene.py').read_bytes()
if any(value.get('online_navigation') for value in (args.world_bundle_data['networks'] if args.world_bundle_data else [json.loads(args.network.read_text())])):
    for name in ('range_navigation.py','native_footprint.py','room_layout.py'):sources[name]=(ROOT/'labenv'/name).read_bytes()
report = dict(status='starting', scope=__doc__, num_envs=args.num_envs,
              process_provider=args.process_provider,
              requested_stage=args.stage, start_docked=args.start_docked,
              template_sha256=hashlib.sha256(args.template.read_bytes()).hexdigest(),
              backend_config=json.loads(args.backend_config.read_text()),
              source_sha256={name: hashlib.sha256(data).hexdigest() for name,data in sources.items()})
if args.world_bundle:
    report['world_bundle']=dict(sha256=args.world_bundle_data['sha256'],manifest=args.world_bundle_data['manifest'],path=str(args.world_bundle.resolve()))
if args.science_plan_data is not None:
    plan_bytes=json.dumps(args.science_plan_data,sort_keys=True).encode()
    report.update(scientific_plan=args.science_plan_data,scientific_plan_sha256=hashlib.sha256(plan_bytes).hexdigest(),
                  execution_mode='custom_plan_evaluation')
    (args.output/'scientific-plan.json').write_text(json.dumps(args.science_plan_data,indent=2)+'\n')
if args.control_port is not None:
    report.update(execution_mode='public_scientific_control',control_protocol_version=args.control_protocol,
                  command_budget=args.command_budget,episodes_per_world=args.episodes_per_world,
                  control_session_id=args.control_session_id,
                  requested_scientific_plans={str(i):[] for i in range(args.num_envs)})
if args.physical_cases_data is not None:
    report['physical_cases']=args.physical_cases_data
    (args.output/'physical-cases.json').write_text(json.dumps(args.physical_cases_data,indent=2)+'\n')
if args.specimens_data is not None:
    report['specimens']=args.specimens_data
    (args.output/'specimens.json').write_text(json.dumps(args.specimens_data,indent=2)+'\n')
if args.placement_cases_data is not None:
    report['placement_cases']=args.placement_cases_data
    (args.output/'placement-cases.json').write_text(json.dumps(args.placement_cases_data,indent=2)+'\n')
app = None
lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
# Freeze provenance before waiting or creating the GPU context, including when
# an external launcher exits before the final report can be written.
for name,data in sources.items():(args.output/name).write_bytes(data)
(args.output/'scene.json').write_text(json.dumps({**report,'status':'waiting_for_gpu_lease'},indent=2)+'\n')
try:
    def parent_exited():
        report['cancellation_reason']='owning_parent_exited';args.cancelled.set()
    watch_owning_parent(parent_exited)
    lease.acquire()
    report['gpu_lease']=lease.metadata()
    from isaaclab.app import AppLauncher
    app = AppLauncher(headless=True, enable_cameras=args.cameras).app
    def interrupted(signum,frame):
        report['cancellation_reason']='signal_'+str(signum);args.cancelled.set()
    # Kit may install a SIGINT handler that only changes app.is_running().
    # This reference loop also needs an explicit cancellation boundary.
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted)
    if args.cancelled.is_set() or not app.is_running():
        raise KeyboardInterrupt('Native startup interrupted')
    from labenv.native_lab_runner import run
    run(args, report)
except BaseException as exc:
    report.update(status='failed', error=repr(exc), traceback=traceback.format_exc())
    raise
finally:
    if args.control_bridge is not None:args.control_bridge.close()
    if args.control_bridge is not None and args.control_protocol==2:
        (args.output/'public-control-final.json').write_text(json.dumps(args.control_bridge.public_snapshot(),indent=2)+'\n')
        (args.output/'terminal-evaluations.json').write_text(json.dumps(list(args.control_bridge.results.values()),indent=2)+'\n')
    for name, data in sources.items():
        (args.output/name).write_bytes(data)
    (args.output/'station-network.json').write_bytes(args.network.read_bytes())
    (args.output/'backend-config.json').write_bytes(args.backend_config.read_bytes())
    (args.output/'qualification.json').write_text(json.dumps(report, indent=2)+'\n')
    if args.process_provider=='spatial':from labenv.room_scientific import public_room_evidence as public_rehearsal_evidence
    else:from labenv.native_scientific_plan import public_rehearsal_evidence
    (args.output/'public-observations.json').write_text(json.dumps(public_rehearsal_evidence(report),indent=2)+'\n')
    print('NATIVE LABS', report['status'], str(args.output), flush=True)
    if app is not None:
        # Isaac Sim terminates via os._exit; preserve the qualification outcome
        # rather than its default zero exit code on an exception path.
        app.close(exit_code=1 if report['status']=='failed' else 0)
    lease.close()
