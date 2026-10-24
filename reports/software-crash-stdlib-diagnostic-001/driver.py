"""Pure standard-library deepcopy stress; imports no application/native packages."""
import sys,os,json,copy,time,hashlib,gc,sysconfig,traceback,dis
from pathlib import Path

OUT=Path(sys.argv[1]).resolve();BUDGET=float(sys.argv[2]);ROOT=Path(__file__).resolve().parents[2]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(value):
    path=OUT/'diagnostic.tmp';path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');path.replace(OUT/'diagnostic.json')
def canonical(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def module_inventory():
    return {name:str(Path(module.__file__).resolve())for name,module in tuple(sys.modules.items())if getattr(module,'__file__',None)}
report=dict(status='running',scope=__doc__,root_cause_identified=False,interpreter_bug_established=False,
    application_bug_established=False,repair_established=False,full_software_qualified=False,iterations=0,
    environment={name:os.environ.get(name)for name in('PYTHONMALLOC','MALLOC_CHECK_','PYTHONPATH','CUDA_VISIBLE_DEVICES')},
    runtime=dict(version=sys.version,executable=sys.executable,base_executable=getattr(sys,'_base_executable',None),
        prefix=sys.prefix,base_prefix=sys.base_prefix,flags=str(sys.flags),sys_path=sys.path,
        executable_sha256=sha(Path(sys.executable).resolve())),config={name:sysconfig.get_config_var(name)for name in(
            'CONFIG_ARGS','PY_CFLAGS','PY_LDFLAGS','CC','Py_DEBUG','WITH_PYMALLOC','PYTHONFRAMEWORK')},
    progress=[])
save(report)
try:
    if not sys.flags.no_site:raise RuntimeError('This diagnostic requires -S, without site hooks')
    paths=[ROOT/'reports/cfps-transfer-agent-001/initial-public.json',ROOT/'reports/cfps-transfer-agent-001/transcript.json']
    data=[];inputs={}
    for index,path in enumerate(paths):
        raw=path.read_bytes();inputs[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
        target=OUT/f'input-{index}.json';target.write_bytes(raw)
        value=json.loads(raw);data.append(value if index==0 else value['final_observation'])
    synthetic=dict(schema='synthetic-stdlib-only',rows=[dict(key=f'recipe-{i:024x}',x=i/13.,levels=[float(i),None,False,'PS','DH5'],
        nested={'fields':['x','y','z'],'values':(i,i+1,i+2)})for i in range(111)])
    data.append(synthetic)
    fingerprints=[canonical(value)for value in data]
    modules=module_inventory()
    forbidden=[name for name,path in modules.items()if name.split('.')[0]in('numpy','warp','torch','labenv','isaaclab','newton')
        or'site-packages'in Path(path).parts or Path(path).is_relative_to(ROOT/'labenv')]
    if forbidden:raise RuntimeError('Non-stdlib imports detected:'+repr(forbidden))
    sources={str(Path(path).resolve()):sha(path)for path in {__file__,copy.__file__,json.__file__,json.decoder.__file__,dis.__file__}}
    report.update(input_sha256=inputs,source_sha256=sources,initial_loaded_modules=modules,
        payload_fingerprints=fingerprints,iteration_budget_seconds=BUDGET,maximum_iterations=100000)
    save(report)
    started=time.monotonic();n=0;validation_count=0
    while n<100000 and time.monotonic()-started<BUDGET:
        value=data[n%len(data)];clone=copy.deepcopy(value);again=copy.deepcopy(clone)
        if n%16==0:
            if canonical(clone)!=fingerprints[n%len(data)]or canonical(again)!=fingerprints[n%len(data)]:
                raise RuntimeError('Deepcopy changed a plain Python payload')
            validation_count+=2
        del clone,again;n+=1
        if n%250==0:
            gc.collect();report.update(iterations=n,deepcopy_calls=2*n,seconds=time.monotonic()-started,validated_copies=validation_count)
            report['progress'].append(dict(iterations=n,seconds=report['seconds']));save(report)
    modules=module_inventory()
    forbidden=[name for name,path in modules.items()if name.split('.')[0]in('numpy','warp','torch','labenv','isaaclab','newton')or'site-packages'in Path(path).parts]
    if forbidden:raise RuntimeError('Non-stdlib imports detected afterstress:'+repr(forbidden))
    report.update(status='completed_without_reproduction',iterations=n,deepcopy_calls=2*n,
        seconds=time.monotonic()-started,validated_copies=validation_count,final_loaded_modules=modules,
        actual_stdlib_only=True,stdlib_sources_unchanged=all(sha(path)==digest for path,digest in sources.items()),
        final_payload_fingerprints=[canonical(value)for value in data],
        specialized_deepcopy_list_disassembly=dis.Bytecode(copy._deepcopy_list,adaptive=True,show_caches=True).dis(),
        specialized_deepcopy_dict_disassembly=dis.Bytecode(copy._deepcopy_dict,adaptive=True,show_caches=True).dis())
except BaseException as exc:
    report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save(report);raise
finally:save(report)
