"""One fresh explicit biology-source-panel module; diagnostic only."""
from pathlib import Path
import hashlib,io,json,os,sys,time,unittest
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
watch_parent()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
opened=set()
def audit(event,args):
    if event=='open' and args and isinstance(args[0],(str,bytes)):
        try:
            path=Path(os.fsdecode(args[0])).resolve()
            if path.is_relative_to(ROOT) and not path.is_relative_to(OUT):opened.add(path)
        except (OSError,ValueError):pass
sys.addaudithook(audit)
started=time.monotonic();stream=io.StringIO();result=None;error=None
try:
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_biology_source_panel.py')
    def ids(suite):
        for value in suite:
            if isinstance(value,unittest.TestSuite):yield from ids(value)
            else:yield value.id()
    selected=list(ids(suite));assert len(selected)==7 and all('.BiologySourcePanelTests.' in s for s in selected)
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
except BaseException as exc:
    error=repr(exc);raise
finally:
    (OUT/'unittest.log').write_text(stream.getvalue())
    modules={};extensions={};sdk=[]
    for name,module in list(sys.modules.items()):
        value=getattr(module,'__file__',None)
        if value:
            p=Path(value).resolve()
            if p.exists() and p.is_file():
                if p.is_relative_to(ROOT) and p.suffix=='.py' and not p.is_relative_to(OUT):modules[str(p.relative_to(ROOT))]=sha(p)
                if '.so' in p.name:extensions[name]={'path':str(p),'sha256':sha(p)}
        if name=='warp' or name.startswith('warp.') or name=='newton' or name.startswith('newton.') or name=='torch' or name.startswith('torch.'):sdk.append(name)
    inputs={}
    for p in sorted(opened):
        if p.is_file() and (p.is_relative_to(ROOT/'configs') or p.is_relative_to(ROOT/'.cache/active_learning_cell_free')):inputs[str(p.relative_to(ROOT))]=sha(p)
    for label,pins in [('sources',modules),('inputs',inputs)]:
        for name,digest in pins.items():
            target=OUT/label/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/name).read_bytes());assert sha(target)==digest
    prior=json.loads((ROOT/'reports/software-qualification-171/source-snapshot.json').read_text())
    ordinary={n:d for n,d in modules.items() if Path(n).parts[0] in ('labenv','scripts','tests','integrations')}
    unchanged=all(prior.get(n)==d==sha(ROOT/n) for n,d in ordinary.items())
    report={'schema_version':'fresh-biology-module-diagnostic-1','status':'completed_module_diagnostic' if result is not None and result.wasSuccessful() and unchanged and not sdk else 'failed_module_diagnostic','selected_test_ids':selected if 'selected' in locals() else [],'test_count':result.testsRun if result is not None else None,'failures':len(result.failures) if result is not None else None,'errors':len(result.errors) if result is not None else None,'skipped':len(result.skipped) if result is not None else None,'error':error,'source_sha256':modules,'input_sha256':inputs,'current_and_copied_bytes_unchanged':unchanged,'prior171_source_sha256':sha(ROOT/'reports/software-qualification-171/source-snapshot.json'),'loaded_extension_modules':extensions,'SDK_or_model_modules_loaded':sdk,'SDK_steps':0,'model_calls':0,'whole_suite_qualified':False,'runtime_stability_qualified':False,'cause_identified':False,'executable':sys.executable,'runtime_version':sys.version,'sys_path':sys.path,'environment':{n:os.environ.get(n) for n in ['PYTHONPATH','PYTHONNOUSERSITE','CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','PYTHONFAULTHANDLER']},'wall_seconds':time.monotonic()-started,'limitation':'One explicit module in one fresh process only; cannot establish crash cause, whole-suite stability or a repair.'}
    (OUT/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ('status','test_count','SDK_steps','model_calls','cause_identified')}),flush=True)
raise SystemExit(0 if report['status']=='completed_module_diagnostic' else 1)
