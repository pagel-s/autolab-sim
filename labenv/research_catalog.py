"""Viewer compatibility for remote models, running episodes and non-science tasks.

Kept separate from the frozen experiment runtime. The viewer-only handler
normalizes report metadata; it never changes reports, agent inputs or scores.
"""
import json
from pathlib import Path
from urllib.parse import unquote,urlparse
from .research_viewer import ROOT,handler_for as legacy_handler_for

def catalog(root=ROOT):
    paths=[root/'reports/contact-agent/results.json',root/'reports/contact-agent-live/results.json',
           *sorted((root/'reports/runs').glob('*/results.json')),
           *sorted((root/'reports/planning').glob('**/results.json')),
           *sorted((root/'reports/launches').glob('*/planning/**/results.json'))]
    runs=[]
    for path in paths:
        if not path.exists():continue
        try:data=json.loads(path.read_text())
        except (OSError,json.JSONDecodeError):continue
        rows=data.get('episodes',[]);scores=[e.get('score') or {} for e in rows]
        runs.append(dict(id=str(path.relative_to(root)),status=data.get('status','unknown'),name=path.parent.name,episodes=len(rows),
          valid=sum(bool(s.get('scientifically_valid')) for s in scores),scientific_scored=any(s.get('scientifically_valid') is not None for s in scores),
          operational=sum(bool(s.get('operational_success')) for s in scores),operational_scored=any(s.get('operational_success') is not None for s in scores),
          mode=data.get('spec',{}).get('final_execution','measured_contact_replay' if path.parent.name=='contact-agent' else 'unspecified'),
          split=data.get('spec',{}).get('split','exploratory'),model=data.get('remote_model') or Path(data.get('model_path') or '').parent.parent.name or 'reference / unspecified'))
    runs.sort(key=lambda r:(root/r['id']).stat().st_mtime)
    image_manifest=root/'reports/contact-vision/public/observations.json'
    return dict(runs=runs,images=json.loads(image_manifest.read_text()) if image_manifest.exists() else [])

def handler_for(console):
    class CatalogHandler(legacy_handler_for(console)):
        def do_GET(self):
            if unquote(urlparse(self.path).path)=='/api/biology-repeats':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply(biology_repeat_catalog())
            if unquote(urlparse(self.path).path)=='/api/facilities':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply(facility_catalog())
            if unquote(urlparse(self.path).path)=='/api/catalog':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply(catalog())
            return super().do_GET()
    return CatalogHandler


def facility_catalog(root=ROOT):
    """Unfinalized means no final report; it is not a claim a process is alive."""
    runs=[]
    configs=list((root/'reports').glob('*/station-network.json'))+list((root/'reports').glob('*/world-*/station-network.json'))
    for config in configs:
        base=config.parent
        def read(name):
            try:return json.loads((base/name).read_text())
            except (OSError,json.JSONDecodeError):return None
        network=read('station-network.json')
        if not network:continue
        interrupted=read('interruption.json')
        report=read('qualification.json');live=read('scheduler-live.json');audit=read('handoff-audit.json')
        frame=base/'live-frame.png'
        runs.append(dict(id=str(base.relative_to(root)),name=(base.parent.name+'/'+base.name if base.name.startswith('world-') else base.name),status=report.get('status','unfinalized') if report else ('interrupted' if interrupted else 'unfinalized'),
            frame_updated_s=frame.stat().st_mtime if frame.exists() else None,
            scheduler=live,control_service=read('control-service.json'),progress=read('progress.json'),audit=audit,
            final_sample_station=report.get('final_sample_station') if report else None,
            scheduler_success=report.get('facility_scheduler',{}).get('success') if report else None,
            handoffs=report.get('station_handoffs',[]) if report else [],
            science=report.get('scientific_process') if report else None,
            navigation_contact=dict(peak_N=report.get('peak_obstacle_contact_N'),threshold_N=report.get('configuration',{}).get('unintended_contact_threshold_N'),collision=report.get('collision'),scope='Navigation obstacle contacts only; other hazards are not assessed') if report else None,
            diagnostic_audit=read('diagnostic-audit.json'),visual_diagnostics=read('visual-diagnostic-trace.json'),
            diagnostic_frames=[p.name for p in sorted(base.glob('diagnostic-camera-*.png'))],
            route_planning=network.get('route_planning',[]),
            replay_available=bool(report and (base/'execution.mp4').exists())))
    runs.sort(key=lambda r:(root/r['id']/'station-network.json').stat().st_mtime)
    return dict(runs=runs)


def biology_repeat_catalog(root=ROOT):
    runs=[]
    for base in sorted((root/'reports').glob('biology-fresh-repeats-*')):
        path=base/'qualification.json'
        if not path.exists():path=base/'progress.json'
        try:data=json.loads(path.read_text())
        except (OSError,ValueError):continue
        frames=sorted((base/'frames').glob('*.png'),key=lambda p:p.stat().st_mtime)
        runs.append(dict(id=str(base.relative_to(root)),name=base.name,status=data.get('status','unfinalized'),error=data.get('error'),
            repeat_requests=data.get('repeat_requests',[]),independent_preparations_analyzed=data.get('independent_preparations_analyzed'),
            episodes=[dict(index=e['index'],provenance=e['provenance'],preparation_id=e['preparation_id'],physical_success=e['physical_success'],physics_steps=e['backend'].get('physics_steps'),peak_contact_N=e['backend'].get('peak_unintended_contact_N')) for e in data.get('episodes',[])],
            frames=[str(p.relative_to(root)) for p in frames[-4:]],analysis_available=(base/'repeat-analysis.json').exists()))
    return dict(runs=runs)
