"""Capture the exact synthetic actor_fixture(root,[0]*14) builtins graph."""
import sys,os,json,pickle,hashlib,traceback,io
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path.insert(0,str(OUT));from topology import graph
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=dict(status='starting',scope=__doc__,scientific_or_model_result=False,source_changed=False)
def save(): (OUT/'capture.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
save()
try:
    from test_native_source_run_assessment_v2 import actor_fixture
    work=OUT/'fixture-files';work.mkdir(exist_ok=False)
    fixture=actor_fixture(work,[0]*14)
    attestation=graph(fixture)
    (OUT/'original-graph.json').write_text(json.dumps(attestation,indent=2,allow_nan=False)+'\n')
    class IdentityPickler(pickle._Pickler):
        dispatch = pickle._Pickler.dispatch.copy()
        def save_float(self, value):
            pickle._Pickler.save_float(self, value)
            self.memoize(value)
        dispatch[float] = save_float
    stream=io.BytesIO();IdentityPickler(stream,protocol=5).dump(fixture)
    raw=stream.getvalue();(OUT/'fixture.pickle').write_bytes(raw)
    (OUT/'fixture.json').write_text(json.dumps(fixture,indent=2,allow_nan=False)+'\n')
    restored=pickle.loads(raw);again=graph(restored)
    (OUT/'restored-graph.json').write_text(json.dumps(again,indent=2,allow_nan=False)+'\n')
    if attestation['graph']!=again['graph']:raise RuntimeError('Pickle changed exact container/tuple alias or cycle graph')
    modules={name:str(Path(m.__file__).resolve())for name,m in tuple(sys.modules.items())if getattr(m,'__file__',None)}
    files={p for p in modules.values()if Path(p).is_file()}
    report.update(status='captured',fixture_pickle_sha256=sha(OUT/'fixture.pickle'),fixture_json_sha256=sha(OUT/'fixture.json'),
      pickle_bytes=len(raw),root_exact_type=type(fixture).__name__,tuple_arity=len(fixture),decisions=len(fixture[0]['decisions']),
      exact_container_alias_cycle_roundtrip=True,exact_all_object_identity_graph_roundtrip=True,full_identity_graph_sha256=attestation['full_identity_graph_sha256'],all_object_count=attestation['all_object_count'],all_alias_references=attestation['all_alias_references'],container_graph_sha256=attestation['container_graph_sha256'],
      container_count=attestation['container_count'],container_alias_references=attestation['container_alias_references'],cycles=attestation['cycles'],
      strict_exact_builtin_types=True,original_scalar_identity_summary=attestation['scalar_identity_summary'],
      restored_scalar_identity_summary=again['scalar_identity_summary'],scalar_identity_note='A stdlib Pickler subclass memoizes atomic floats. The full original/restored ALL-object identity graphs, including numeric/string/container aliases, must match exactly.',
      imported_modules=modules,imported_source_sha256={p:sha(p)for p in sorted(files)},runtime=dict(version=sys.version,executable=sys.executable,executable_sha256=sha(Path(sys.executable).resolve())))
except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save();raise
save();print(report['status'],len(raw),attestation['container_count'],attestation['container_alias_references'],len(attestation['cycles']))
