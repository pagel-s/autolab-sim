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
        runs.append(dict(id=path.relative_to(root).as_posix(),status=data.get('status','unknown'),name=path.parent.name,episodes=len(rows),
          started=data.get('started_at_utc') or data.get('finished_at_utc'),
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
        runs.append(dict(id=base.relative_to(root).as_posix(),name=(base.parent.name+'/'+base.name if base.name.startswith('world-') else base.name),status=report.get('status','unfinalized') if report else ('interrupted' if interrupted else 'unfinalized'),
            frame_updated_s=frame.stat().st_mtime if frame.exists() else None,
            scheduler=live,control_service=read('control-service.json'),progress=read('progress.json'),audit=audit,
            final_sample_station=report.get('final_sample_station') if report else None,
            scheduler_success=report.get('facility_scheduler',{}).get('success') if report else None,
            handoffs=report.get('station_handoffs',[]) if report else [],
            science=report.get('scientific_process') if report else None,
            diagnostic_audit=read('diagnostic-audit.json'),visual_diagnostics=read('visual-diagnostic-trace.json'),
            route_planning=network.get('route_planning',[]),
            replay_available=bool(report and (base/'execution.mp4').exists())))
    runs.sort(key=lambda r:(root/r['id']/'station-network.json').stat().st_mtime)
    return dict(runs=runs)
