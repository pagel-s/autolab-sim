"""Current OpenUSD validators for non-packaged lab stages; no simulator launch."""
from pathlib import Path
import json
from pxr import Usd,UsdValidation
root=Path(__file__).resolve().parents[1];registry=UsdValidation.ValidationRegistry()
names=[m.name for m in registry.GetAllValidatorMetadata() if not m.name.startswith('usdUtilsValidators:') or m.name in ['usdUtilsValidators:MissingReferenceValidator','usdUtilsValidators:FileExtensionValidator']]
context=UsdValidation.ValidationContext([registry.GetOrLoadValidatorByName(n) for n in names]);results=[]
for f in sorted((root/'assets').glob('*.usda')):
 try:results.append({'file':f.name,'issues':[e.GetErrorAsString() for e in context.Validate(Usd.Stage.Open(str(f)))]})
 except Exception as exc:results.append({'file':f.name,'issues':[str(exc)],'status':'validator_environment_failure'})
report={'validators':names,'results':results};(root/'reports'/'usd-current-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
assert not any(r['issues'] for r in results)
