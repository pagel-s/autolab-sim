"""Import-only native-extension groups followed by plain-container deepcopy stress. No application imports or computation on a GPU."""
import sys, os, json, copy, time, hashlib, gc, sysconfig, traceback, dis, importlib
from pathlib import Path
OUT=Path(sys.argv[1]).resolve(); BUDGET=float(sys.argv[2]); GROUP=sys.argv[3]; SITE=Path(sys.argv[4]).resolve(); ROOT=Path(__file__).resolve().parents[2]
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()
def save(value):
    p=OUT/'diagnostic.tmp'; p.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n'); p.replace(OUT/'diagnostic.json')
def canonical(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def modules():return {n:str(Path(m.__file__).resolve())for n,m in tuple(sys.modules.items())if getattr(m,'__file__',None)}
def maps():
    raw=Path('/proc/self/maps').read_text(); paths=set()
    for row in raw.splitlines():
        fields=row.split(maxsplit=5)
        if len(fields)==6 and fields[5].startswith('/') and not fields[5].endswith(' (deleted)'):
            path=Path(fields[5])
            if path.is_file():paths.add(str(path.resolve()))
    return raw,sorted(paths)
def assert_no_application():
    bad=[n for n,p in modules().items()if n.split('.')[0]in('labenv','warp','newton','isaaclab','isaaclab_arena')]
    if bad:raise RuntimeError('Unexpected application/physics import:'+repr(bad))
report=dict(status='initializing',scope=__doc__,group=GROUP,root_cause_identified=False,interpreter_bug_established=False,application_bug_established=False,repair_established=False,full_software_qualified=False,iterations=0,progress=[],gpu_execution_performed=False,
 environment={k:os.environ.get(k)for k in('PYTHONMALLOC','MALLOC_CHECK_','PYTHONPATH','CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS')},
 runtime=dict(version=sys.version,executable=sys.executable,base_executable=getattr(sys,'_base_executable',None),flags=str(sys.flags),prefix=sys.prefix,base_prefix=sys.base_prefix,executable_sha256=sha(Path(sys.executable).resolve())),
 config={n:sysconfig.get_config_var(n)for n in('CONFIG_ARGS','PY_CFLAGS','PY_LDFLAGS','CC','Py_DEBUG','WITH_PYMALLOC')})
save(report)
try:
    if not sys.flags.no_site or os.environ.get('PYTHONMALLOC')!='debug' or os.environ.get('CUDA_VISIBLE_DEVICES')!='':raise RuntimeError('Diagnostic startup environment differs')
    report['before_import_modules']=modules(); before_raw,before_paths=maps(); (OUT/'maps-before-import.txt').write_text(before_raw)
    sys.path.insert(0,str(SITE)); report['explicit_site_packages']=str(SITE); report['sys_path']=sys.path
    imports={'numpy':['numpy'],'torch':['torch'],'usd':['pxr.Usd','pxr.UsdGeom','pxr.UsdPhysics'],'numpy-torch-usd':['numpy','torch','pxr.Usd','pxr.UsdGeom','pxr.UsdPhysics']}[GROUP]
    report['declared_import_order']=imports; report['import_events']=[]; save(report)
    for name in imports:
        t=time.monotonic();module=importlib.import_module(name)
        report['import_events'].append(dict(module=name,wall_seconds=time.monotonic()-t,file=getattr(module,'__file__',None),version=getattr(module,'__version__',None)));save(report)
    assert_no_application();report['after_import_modules']=modules()
    after_raw,after_paths=maps();(OUT/'maps-after-import.txt').write_text(after_raw)
    files=set(report['after_import_modules'].values())|set(after_paths)|{str(Path(__file__).resolve()),str(Path(sys.executable).resolve())}
    report['pinned_imported_files']={p:dict(sha256=sha(p),size_bytes=Path(p).stat().st_size)for p in sorted(files)if Path(p).is_file()}
    paths=[ROOT/'reports/cfps-transfer-agent-001/initial-public.json',ROOT/'reports/cfps-transfer-agent-001/transcript.json'];data=[];inputs={}
    for i,path in enumerate(paths):
        raw=path.read_bytes();inputs[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest();(OUT/f'input-{i}.json').write_bytes(raw)
        value=json.loads(raw);data.append(value if i==0 else value['final_observation'])
    data.append(dict(schema='synthetic-stdlib-only',rows=[dict(key=f'recipe-{i:024x}',x=i/13.,levels=[float(i),None,False,'PS','DH5'],nested={'fields':['x','y','z'],'values':(i,i+1,i+2)})for i in range(111)]))
    fingerprints=[canonical(v)for v in data];report.update(status='stress_running',input_sha256=inputs,payload_fingerprints=fingerprints,iteration_budget_seconds=BUDGET,maximum_iterations=100000);save(report)
    started=time.monotonic();n=0;valid=0
    while n<100000 and time.monotonic()-started<BUDGET:
        value=data[n%len(data)];clone=copy.deepcopy(value);again=copy.deepcopy(clone)
        if n%16==0:
            if canonical(clone)!=fingerprints[n%len(data)]or canonical(again)!=fingerprints[n%len(data)]:raise RuntimeError('Deepcopy changed payload')
            valid+=2
        del clone,again;n+=1
        if n%250==0:
            gc.collect();report.update(iterations=n,deepcopy_calls=2*n,seconds=time.monotonic()-started,validated_copies=valid);report['progress'].append(dict(iterations=n,seconds=report['seconds']));save(report)
    assert_no_application();final_raw,final_paths=maps();(OUT/'maps-after-stress.txt').write_text(final_raw)
    report.update(status='completed_without_reproduction',iterations=n,deepcopy_calls=2*n,seconds=time.monotonic()-started,validated_copies=valid,final_loaded_modules=modules(),final_mapped_files=final_paths,
       new_mapped_files_after_stress=sorted(set(final_paths)-set(after_paths)),final_payload_fingerprints=[canonical(v)for v in data],
       specialized_deepcopy_list_disassembly=dis.Bytecode(copy._deepcopy_list,adaptive=True,show_caches=True).dis(),specialized_deepcopy_dict_disassembly=dis.Bytecode(copy._deepcopy_dict,adaptive=True,show_caches=True).dis())
except BaseException as exc:
    report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save(report);raise
finally:save(report)
