"""Pure standard-library deepcopy of an own strictly builtin alias-preserving fixture pickle."""
import sys,os,json,pickle,copy,time,hashlib,gc,traceback,dis
from pathlib import Path
OUT=Path(sys.argv[1]).resolve();BUDGET=float(sys.argv[2]);BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE));from topology import graph
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def modules():return {n:str(Path(m.__file__).resolve())for n,m in tuple(sys.modules.items())if getattr(m,'__file__',None)}
def assert_stdlib():
    bad=[n for n,p in modules().items()if 'site-packages'in Path(p).parts or n.split('.')[0]in('numpy','torch','pxr','warp','newton','labenv','isaaclab')]
    if bad:raise RuntimeError('Non-stdlib/application imports:'+repr(bad))
class OwnBuiltinUnpickler(pickle.Unpickler):
    def find_class(self,module,name):raise ValueError('Fixture may not instantiate classes or globals')
def save():
    p=OUT/'diagnostic.tmp';p.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');p.replace(OUT/'diagnostic.json')
report=dict(status='starting',scope=__doc__,iterations=0,progress=[],root_cause_identified=False,repair_established=False,full_software_qualified=False,
 environment={k:os.environ.get(k)for k in('PYTHONMALLOC','MALLOC_CHECK_','PYTHONPATH','CUDA_VISIBLE_DEVICES')},runtime=dict(version=sys.version,executable=sys.executable,flags=str(sys.flags),executable_sha256=sha(Path(sys.executable).resolve())))
save()
try:
    if not sys.flags.no_site:raise RuntimeError('Pure diagnostic requires -S')
    assert_stdlib();capture=json.loads((BASE/'capture.json').read_bytes());raw=(BASE/'fixture.pickle').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=capture['fixture_pickle_sha256']:raise RuntimeError('Own captured fixture changed')
    (OUT/'fixture.pickle').write_bytes(raw)
    with (OUT/'fixture.pickle').open('rb')as f:value=OwnBuiltinUnpickler(f).load()
    initial=graph(value)
    if initial['container_graph_sha256']!=capture['container_graph_sha256']:raise RuntimeError('Restored topology differs from captured actual fixture')
    report.update(status='stress_running',fixture_pickle_sha256=capture['fixture_pickle_sha256'],container_graph_sha256=initial['container_graph_sha256'],
      all_object_count=initial['all_object_count'],all_alias_references=initial['all_alias_references'],graph_scope=initial['graph_scope'],full_identity_graph_sha256=initial['full_identity_graph_sha256'],container_count=initial['container_count'],container_alias_references=initial['container_alias_references'],cycles=initial['cycles'],strict_exact_builtin_types=True,
      initial_loaded_modules=modules(),source_sha256={str(p.resolve()):sha(p)for p in(BASE/'driver.py',BASE/'topology.py',Path(copy.__file__),Path(pickle.__file__))},budget_seconds=BUDGET);save()
    started=time.monotonic();n=0;verified=0
    while n<1000000 and time.monotonic()-started<BUDGET:
        clone=copy.deepcopy(value)
        if n%128==0:
            if graph(clone)['container_graph_sha256']!=initial['container_graph_sha256']:raise RuntimeError('Deepcopy changed container alias/cycle topology or values')
            verified+=1
        del clone;n+=1
        if n%250==0:
            gc.collect();report.update(iterations=n,seconds=time.monotonic()-started,verified_copies=verified);report['progress'].append(dict(iterations=n,seconds=report['seconds']));save()
    assert_stdlib();report.update(status='completed_without_reproduction',iterations=n,deepcopy_calls=n,seconds=time.monotonic()-started,verified_copies=verified,final_loaded_modules=modules(),actual_stdlib_only=True,
       specialized_deepcopy_list_disassembly=dis.Bytecode(copy._deepcopy_list,adaptive=True,show_caches=True).dis(),specialized_deepcopy_dict_disassembly=dis.Bytecode(copy._deepcopy_dict,adaptive=True,show_caches=True).dis())
except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save();raise
finally:save()
