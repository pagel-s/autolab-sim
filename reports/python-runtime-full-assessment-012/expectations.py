"""Read-only dynamic175 inventory; no test imports or source mutations."""
import ast, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.qualify_software import source_manifest
from labenv.software_module_qualification_v1 import module_inventory
BASELINE="reports/software-qualification-174/qualification.json"
BASELINE_SHA="b10b57e019359ced727a06ba50266e49ac018eed4961ae09015a8810e756d4fb"
PROMOTION="reports/native-corrected-provider-promotion-design-001/actual-promotion-v3.json"
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(ok,why):
    if not ok:raise ValueError(why)
def current_expectations():
    require(sha(ROOT/BASELINE)==BASELINE_SHA,"Exact original passed174 baseline required")
    prior=json.loads((ROOT/BASELINE).read_text())
    require(prior["status"]=="passed" and prior["production_full_suite_qualified"] is True,"Original174 did not pass")
    ids=prior["test_ids"]
    require(len(ids)==prior["test_count"]==len(set(ids)),"Exact unique174 test IDs required")
    sources=source_manifest(ROOT);modules=module_inventory(ROOT)
    require(all(sources.get(n)==h for n,h in prior["source_sha256"].items()),"An original174 source/membership changed")
    require(set(prior["module_inventory"])<=set(modules),"An original174 module omitted")
    added=[]
    for name in modules:
        if name in prior["module_inventory"]:continue
        tree=ast.parse((ROOT/name).read_text())
        for cls in tree.body:
            if isinstance(cls,ast.ClassDef):
                for node in cls.body:
                    if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                        added.append(Path(name).stem+"."+cls.name+"."+node.name)
    expected=[*ids,*added]
    require(len(expected)==len(set(expected)),"Duplicate expected IDs; never prune")
    promotion=json.loads((ROOT/PROMOTION).read_text())
    require(promotion["status"]=="new_sources_promoted_not_qualified" and len(promotion["files"])==12,"Exact actual reviewed source promotion required")
    require(all(sources.get(row["target"])==row["target_sha256"] for row in promotion["files"]),"Promoted source bytes absent/changed")
    return dict(schema_version="software175-dynamic-prior174-inventory-1", prior_qualification=dict(path=BASELINE,sha256=BASELINE_SHA),
        prior_test_count=len(ids),prior_test_ids=ids,prior_module_inventory=prior["module_inventory"],
        current_source_count=len(sources),source_sha256=sources,module_inventory=modules,
        expected_module_count=len(modules),additional_test_ids=added,expected_test_ids=expected,expected_test_count=len(expected),
        actual_promotion=dict(path=PROMOTION,sha256=sha(ROOT/PROMOTION)),
        qualification_mode="fresh_process_per_test_module_v1",no_retries=True,
        baseline1311_preserved_by_immutable_qualifier=True,prior174_complete_ID_coverage_additionally_required=True,
        no_SDK_model_or_native_execution_authorized=True)
