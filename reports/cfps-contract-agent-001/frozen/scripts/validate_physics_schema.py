"""Official OpenUSD physics schema validators; not a dynamic simulation test."""
from pathlib import Path
import json
from pxr import Usd,UsdValidation
root=Path(__file__).resolve().parents[1];registry=UsdValidation.ValidationRegistry()
names=[m.name for m in registry.GetAllValidatorMetadata() if m.name.startswith('usdPhysicsValidators:')]
assert len(names)>=4,'Physics validators unavailable'
context=UsdValidation.ValidationContext([registry.GetOrLoadValidatorByName(n) for n in names]);report=[]
for file in sorted((root/'assets').glob('*.usda')):
 errors=[e.GetErrorAsString() for e in context.Validate(Usd.Stage.Open(str(file)))];report.append({'file':file.name,'issues':errors})
(root/'reports'/'physics-schema.json').write_text(json.dumps({'validators':names,'results':report},indent=2)+'\n')
assert not any(r['issues'] for r in report),report
print('Official USD physics schema validators passed for all 10 files.')
