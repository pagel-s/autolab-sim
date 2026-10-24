from pxr import UsdUtils
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1];results=[]
for file in sorted((root/'assets').glob('*.usda')):
 try:
  c=UsdUtils.ComplianceChecker(skipARKitRootLayerCheck=True);c.CheckCompliance(str(file));results.append(dict(file=file.name,errors=c.GetErrors(),failed_checks=c.GetFailedChecks(),warnings=c.GetWarnings()))
 except Exception as exc:
  results.append(dict(file=file.name,errors=[str(exc)],failed_checks=[],warnings=[],status='checker_environment_failure'))
(root/'reports'/'usd-compliance.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
assert not any(r['errors'] or r['failed_checks'] for r in results)
