"""Bounded atomic/geometry diagnostic, not an XRD provider or phase inference."""
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import hashlib,inspect,itertools,json,math,os,sys,time,warnings
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
BUNDLE=ROOT/'reports/phase-benchmark-source-research-001/tio2-public-domain-bundle'
NEW=ROOT/'.cache/diffraction-physics-001';MANIFEST=json.loads((BUNDLE/'manifest.json').read_text())
CHECKS=[]
def save(n,v):(OUT/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def check(n,p):
 CHECKS.append({'name':n,'passed':bool(p)})
 if not p:raise ValueError('Atomic/geometry diagnostic rejected:'+n)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 if not (ROOT/'reports/diffraction-physics-runtime-003/preparation.json').exists():raise ValueError('Exact isolated preparation prerequisite absent')
 raw=Path('/proc/self/stat').read_text();tail=raw[raw.rindex(')')+2:].split()
 save('ready.json',{'pid':os.getpid(),'start_ticks':int(tail[19]),'argv':sys.argv,'executable':sys.executable,'scope':'Wait for independent host generation observation; zero atomic/library operations yet.'})
 until=time.monotonic()+45
 while not (OUT/'continue-after-host-observation').exists():
  if time.monotonic()>until:raise TimeoutError('Host observation gate not released')
  time.sleep(.1)
 import numpy as np
 import gemmi
 import importlib.metadata as metadata
 from pymatgen.io.cif import CifParser
 from pymatgen.analysis.diffraction.xrd import XRDCalculator
 import pymatgen.io.cif as cifmodule
 import pymatgen.analysis.diffraction.xrd as xrdmodule
 check('exact_declared_Gemmi075',gemmi.__version__=='0.7.5')
 check('exact_declared_pymatgen20261024',metadata.version('pymatgen')=='2026.10.24')
 check('package_prefix_isolated',sys.prefix==str(NEW/'venv') and not any('/vendor/IsaacLab'in s or '/vendor/IsaacLab-Arena'in s for s in sys.path))
 modules={}
 for name,module in [('gemmi',gemmi),('pymatgen.io.cif',cifmodule),('pymatgen.analysis.diffraction.xrd',xrdmodule),('numpy',np)]:
  p=Path(module.__file__).resolve();check(name+'_loaded_from_NEW_runtime',p.is_relative_to(NEW/'venv'));modules[name]={'path':str(p),'sha256':sha(p)}
 save('actual-runtime.json',{'python':sys.version,'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'sys_path':sys.path,'modules':modules,'CifParser_signature':str(inspect.signature(CifParser)),'parse_structures_signature':str(inspect.signature(CifParser.parse_structures))})
 wl=1.5406;rows=[];all_hkl=0;all_peaks=0
 for art,label,expect in [(MANIFEST['artifacts'][0],'anatase',{'Ti':4,'O':8}),(MANIFEST['artifacts'][1],'rutile',{'Ti':2,'O':4})]:
  p=BUNDLE/art['path'];check(label+'_exact_original_CIF_sha_size',sha(p)==art['sha256'] and p.stat().st_size==art['bytes'])
  source=p.read_text();check(label+'_public_domain_header','public domain'in source)
  block=gemmi.cif.read_file(str(p)).sole_block();small=gemmi.make_small_structure_from_block(block);expanded=small.get_all_unit_cell_sites();group=gemmi.find_spacegroup_by_name(small.spacegroup_hm)
  check(label+'_source_spacegroup_resolved',group is not None)
  if label=='anatase':check('anatase_origin_choice1_preserved',':1'in small.spacegroup_hm.replace(' ',''))
  source_operations=list(block.find_values('_symmetry_equiv_pos_as_xyz'));check(label+'_symmetry_operation_count',len(source_operations)==(32 if label=='anatase' else 16))
  with warnings.catch_warnings(record=True)as caught:
   warnings.simplefilter('always');parser=CifParser(str(p),frac_tolerance=0);structures=parser.parse_structures(primitive=False,symmetrized=False,on_error='raise')
  check(label+'_single_pymatgen_structure',len(structures)==1);structure=structures[0]
  amounts=structure.composition.get_el_amt_dict();gemmi_counts=Counter(site.element.name for site in expanded)
  check(label+'_expected_TiO2_formula_multiplicity',dict(gemmi_counts)==expect and amounts==expect and len(expanded)==len(structure)==sum(expect.values()))
  check(label+'_occupancies_unit',all(abs(site.occ-1)<1e-12 for site in expanded)and all(abs(sum(site.species.values())-1)<1e-12 for site in structure))
  atoms=[{'element':site.element.name,'fractional':[site.fract.x%1,site.fract.y%1,site.fract.z%1],'occupancy':site.occ}for site in expanded]
  periodic_max=0.
  for atom in atoms:
   candidates=[site for site in structure if site.specie.symbol==atom['element']]
   periodic_max=max(periodic_max,min(float(np.max(np.abs((np.asarray(atom['fractional'])-site.frac_coords+.5)%1-.5)))for site in candidates))
  check(label+'_independent_expanded_coordinates_agree',periodic_max<1e-8)
  a,b,c=small.cell.a,small.cell.b,small.cell.c;volume=a*b*c
  check(label+'_tetragonal_metric_and_volume_agree',abs(a-b)<1e-12 and all(abs(x-90)<1e-12 for x in[small.cell.alpha,small.cell.beta,small.cell.gamma])and abs(small.cell.volume-volume)<1e-10 and abs(structure.lattice.volume-volume)<1e-8)
  # Systematic extinction algebra uses independent pymatgen coordinates, not atomic scattering tables.
  absent=0;absence_max=0.
  for hkl in itertools.product(range(-3,4),repeat=3):
   if hkl==(0,0,0):continue
   all_hkl+=1
   if group.operations().is_systematically_absent(hkl):
    absent+=1
    for symbol in expect:
     q=np.asarray([s.frac_coords for s in structure if s.specie.symbol==symbol]);amplitude=np.exp(2j*np.pi*(q@np.asarray(hkl))).sum();absence_max=max(absence_max,float(abs(amplitude)))
  check(label+'_forbidden_reflection_species_sums_cancel',absent>0 and absence_max<1e-8)
  # Calculator intensities are not used or validated; only its peak/hkl geometry is compared.
  calculator=XRDCalculator(wavelength=wl,symprec=0)
  pattern=calculator.get_pattern(structure,scaled=False,two_theta_range=(15,80));check(label+'_bounded_nonempty_peak_geometry',0<len(pattern.x)<200)
  peaks=[];max_angle=max_d=0.
  for angle,d,groups in zip(pattern.x,pattern.d_hkls,pattern.hkls,strict=True):
   for family in groups:
    hkl=tuple(int(x)for x in family['hkl']);gd=small.cell.calculate_d(hkl);analytic=1/math.sqrt((hkl[0]**2+hkl[1]**2)/(a*a)+hkl[2]**2/(c*c));theta=math.degrees(2*math.asin(wl/(2*analytic)))
    max_angle=max(max_angle,abs(float(angle)-theta));max_d=max(max_d,abs(float(d)-gd),abs(gd-analytic));check(label+'_published_calc_peak_not_symmetry_forbidden_'+str(hkl),not group.operations().is_systematically_absent(hkl))
   peaks.append({'two_theta_degree':float(angle),'d_angstrom':float(d),'hkls':[list(x['hkl'])for x in groups]})
  all_peaks+=len(peaks);check(label+'_independent_library_and_analytic_Bragg_geometry_agree',max_angle<1e-6 and max_d<1e-8)
  rows.append({'phase_label':label,'source_file':str(p.relative_to(ROOT)),'source_sha256':art['sha256'],'spacegroup_HM':small.spacegroup_hm,'resolved_Hall':group.hall,'source_operations':len(source_operations),'source_Z':int(block.find_value('_cell_formula_units_Z')),'expanded_formula':dict(gemmi_counts),'expanded_site_count':len(expanded),'expanded_atoms':atoms,'occupancies_all_one':True,'max_periodic_coordinate_difference':periodic_max,'cell_angstrom':[a,b,c],'computed_volume_angstrom3':volume,'source_reported_volume_angstrom3':float(block.find_value('_cell_volume')),'parser_warnings':[str(w.message)for w in caught],'forbidden_hkls_checked':absent,'maximum_forbidden_species_sum':absence_max,'actual_pymatgen_peak_positions':peaks,'max_Bragg_angle_difference_degree':max_angle,'max_dspacing_difference_angstrom':max_d,'intensities_used_or_qualified':False})
 check('only_bounded684_hkl_geometries',all_hkl==684)
 check('no_SDK_model_framework_import',not any(name.startswith(('torch','warp','newton','isaaclab','cupy'))for name in sys.modules))
 check('CIFs_unchanged_after_diagnostic',all(sha(BUNDLE/a['path'])==a['sha256']for a in MANIFEST['artifacts'][:2]))
 before=json.loads((ROOT/'reports/diffraction-physics-runtime-001/existing-runtime-selected-before.json').read_text());check('selected_existing_runtime_metadata_and_binaries_unchanged',all(sha(ROOT/p)==h for p,h in before.items()))
 report={'schema_version':'isolated-diffraction-atomic-geometry-diagnostic-1','status':'passed_bounded_atomic_and_peak_geometry_checks','utc':datetime.now(timezone.utc).isoformat(),'checks':CHECKS,'cases':rows,'declared_geometry_wavelength_angstrom':wl,'bounded_hkl_cases':all_hkl,'calculated_geometry_peaks':all_peaks,'scope':'Two exact retained public-domain prototype CIFs; independentexpandedcoordinate/cell/symmetry-extinction and peakgeometry checks. No phase identification, observed counts, phase fractions, fullstructurefactor intensity validation, calibration result, synthetic provider or benchmark is qualified.','neutral_formfactor_intensity_scope':'pymatgen computes intensities internally to select nonzero peaks, but they are neither used for fitting nor independentlyqualified here.','source_anatase_thermal_displacement_absent':'Any future zero-temperature/Debye–Waller assumption mustbeexplicit.','empirical_validation':False,'PG_AIF_structure_mapping':False,'forward_provider_implemented':False,'phase_benchmark_qualified':False,'model_calls':0,'SDK_steps':0,'GPU_used':False,'figures_or_videos_created':False}
 save('diagnostic.json',report);print(json.dumps({'status':report['status'],'checks':len(CHECKS),'peaks':all_peaks,'hkl_cases':all_hkl}),flush=True)
try:main()
except BaseException as error:
 save('failure.json',{'status':'failed_diagnostic','error':repr(error),'utc':datetime.now(timezone.utc).isoformat(),'checks':CHECKS,'SDK_steps':0,'model_calls':0,'provider_qualified':False});raise
