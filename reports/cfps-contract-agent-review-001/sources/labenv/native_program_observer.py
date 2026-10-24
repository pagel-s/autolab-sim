"""Versioned read-only operator backend for native-GGUF scientific campaigns.

The established geometry/pose/instrument observer is loaded in an isolated module
namespace, extending its catalog without mutating the older live service. Wire
consistency, current process identity and independent science remain separate.
"""
from functools import lru_cache
import importlib.util
from pathlib import Path
import re
from urllib.parse import unquote,urlparse

from .quantized_cpu_inference import audit_wire


def load_copy(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


@lru_cache(maxsize=2)
def backend(root):
    root=Path(root).resolve();base=load_copy('labenv.native_operator_base',root/'labenv/program_observer.py')
    base.RUN=re.compile('(?:'+base.RUN.pattern+'|native-quantized-program-campaign-[a-z0-9-]{1,70})')
    original_record=base.run_record;original_state=base.state;original_catalog=base.catalog
    def run_record(root,run):
        folder,record,name=original_record(root,run)
        if run.startswith('native-quantized-program-campaign-')and not record['data'].get('phases'):
            # Only a configured, explicitly unrequested placeholder; no report
            # bytes or observations are changed and no physics is inferred.
            record={**record,'data':{**record['data'],'phases':[dict(name='final-execution',role='evaluation',status='not_requested')]}}
        return folder,record,name
    def catalog(root):
        result=original_catalog(root)
        for row in result['runs']:
            if row['id'].startswith('native-quantized-program-campaign-'):row['kind']='native_rehearsal_campaign'
        return result
    def state(root,run,phase=None,world=0):
        view=original_state(root,run,phase,world)
        if not run.startswith('native-quantized-program-campaign-'):return view
        folder,record,_=run_record(root,run);campaign=record['data'];agent=base.snapshot(folder/'agent.json',optional=True)
        view['native_wire']=None;view['campaign_assessment']=None
        if agent:
            calls=[c for row in agent['data']['decisions']for c in row['calls']]
            if calls and all(c['status']=='completed'for c in calls):
                try:
                    review=audit_wire(folder/'model-wire',calls,model=campaign['model'],revision=campaign['model_revision']);proof=base.snapshot(folder/'model-wire/ready-proof.json')['data'];runtime=base.snapshot(folder/'model-wire/runtime.json')['data']
                    live=base.process(proof['pid'],proof['start_ticks'],runtime['native_command'])
                    view['native_wire']=dict(status=review['status'],checks=len(review['checks']),calls=len(calls),
                        generated_tokens=sum(c['inference']['output_tokens']for c in calls),input_tokens=sum(c['inference']['input_tokens']for c in calls),
                        inference_seconds=sum(c['inference']['seconds']for c in calls),current_service_identity_verified=live['verified'],
                        artifact=str((folder/'model-wire'/f'call-{len(calls)-1:03d}/record.json').relative_to(Path(root))),
                        scope='Observer recomputation of recorded native transport and current process identity. Not an independent physical or scientific qualification.')
                except(OSError,ValueError,KeyError,TypeError):pass
        for path in sorted((Path(root)/'reports').glob('native-quantized-program-review-*/qualification.json'),reverse=True):
            value=base.snapshot(path)['data']
            if str(folder.relative_to(Path(root)))+'/campaign.json'not in value.get('input_sha256',{}):continue
            bound=base.bound_inputs(Path(root),value['input_sha256']);passed=bound and value.get('execution_integrity_passed')is True
            view['campaign_assessment']=dict(status=value['status'],bound_to_inputs=bound,execution_integrity_passed=passed,
                scientific_success_qualified=passed and value.get('scientific_success_qualified')is True,
                artifact=str(path.relative_to(Path(root))),checks=len(value.get('checks',[])))
            break
        return view
    base.run_record=run_record;base.catalog=catalog;base.state=state;return base


def handler_for(root):
    root=Path(root).resolve();transport=load_copy('labenv.native_operator_http',root/'labenv/program_observer_http.py');transport.observer=backend(root);parent=transport.handler_for(root)
    class NativeHandler(parent):
        def do_GET(self):
            if unquote(urlparse(self.path).path)=='/programs.js':
                if not self.local():return self.reply(dict(error='Local observer host required'),403)
                return self.reply((root/'viewer/programs-native.js').read_bytes(),mime='text/javascript; charset=utf-8')
            return super().do_GET()
    return NativeHandler
