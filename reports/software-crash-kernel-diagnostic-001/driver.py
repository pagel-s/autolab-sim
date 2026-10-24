"""Diagnostic only: debug-Warp immutable CPU fixtures, sentinels, real deepcopy.

No source edits, solver, model inference, GPU work, suite or repair qualification.
"""
from pathlib import Path
import copy,gc,hashlib,importlib.metadata,json,os,sys,time,traceback,unittest

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
OUT=Path(__file__).resolve().parent
from labenv.owned_command import watch_parent
watch_parent()
import numpy as np
import warp as wp
from warp._src.types import type_size_in_bytes
from labenv import contact_force_acquisition_kernels_v1 as kernels
from tests.test_contact_force_acquisition_kernels_v1 import AcquisitionKernelTests
from labenv.diffraction_evidence_import_v1 import DiffractionEvidenceLibrary,DEFAULT_SOURCE

GUARD=256;ROUNDS=3;PAIRS_PER_ROUND=64
checks=[];hashes={};guard_calls=0;kernel_launches=0;rounds=[];metadata=[]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(value):
    temp=OUT/'diagnostic.tmp';temp.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');temp.replace(OUT/'diagnostic.json')
def check(name,value):
    checks.append(dict(name=name,passed=bool(value)))
    if not value:raise RuntimeError(name)
def imported_owned():
    values=set()
    for module in tuple(sys.modules.values()):
        file=getattr(module,'__file__',None)
        if file:
            path=Path(file).resolve()
            if path.suffix=='.py'and path.is_relative_to(ROOT):
                relative=path.relative_to(ROOT)
                if relative.parts[0]in('labenv','scripts','tests','integrations'):values.add(path)
    return values
class Guarded:
    def __init__(self,name,shape,dtype,value=0):
        self.name=name;size=int(np.prod(shape));nbytes=size*type_size_in_bytes(dtype)
        self.backing=np.full(nbytes+2*GUARD,0xA5,dtype=np.uint8)
        self.array=wp.array(ptr=int(self.backing.ctypes.data)+GUARD,shape=shape,dtype=dtype,
            capacity=nbytes,device='cpu')
        scalar=np.int32 if dtype in(wp.int32,wp.vec3i)else np.float32
        components=type_size_in_bytes(dtype)//np.dtype(scalar).itemsize
        full_shape=tuple(shape)+((components,)if components>1 else())
        self.data=np.ndarray(full_shape,dtype=scalar,buffer=self.backing,offset=GUARD)
        self.data[...]=value
        self.meta=dict(name=name,logical_shape=list(shape),numpy_shape=list(self.data.shape),dtype=str(dtype),
            strides_bytes=list(self.array.strides),capacity_bytes=self.array.capacity,guard_bytes_each_side=GUARD)
    def verify(self):
        global guard_calls
        guard_calls+=1
        check('sentinel:'+self.name,np.all(self.backing[:GUARD]==0xA5)and np.all(self.backing[-GUARD:]==0xA5))
def channels():
    global kernel_launches
    buffers=[]
    def a(name,shape,dtype,value=0):
        x=Guarded('channels:'+name,shape,dtype,value);buffers.append(x);return x
    clock=a('clock',(1,),wp.int32,[1]);previous=a('previous',(1,),wp.transform,[[0.,0.,.05,0.,0.,0.,1.]])
    legacy=a('legacy',(1,),wp.spatial_vector,[[0.,0.,1.,0.,0.,0.]])
    corrected=a('corrected',(1,),wp.spatial_vector,[[0.,0.,2.,0.,0.,0.]])
    pose=a('pose',(2,1),wp.transform);old=a('old',(2,1),wp.spatial_vector);new=a('new',(2,1),wp.spatial_vector)
    wp.launch(kernels.record_channels,dim=1,inputs=[x.array for x in(clock,previous,legacy,corrected)],
        outputs=[x.array for x in(pose,old,new)],device='cpu');kernel_launches+=1
    for x in buffers:x.verify()
    check('channels:exact_expected_pose',np.array_equal(pose.data[1],previous.data)and np.all(pose.data[0]==0))
    check('channels:exact_expected_distinct_forces',np.array_equal(old.data[1],legacy.data)and np.array_equal(new.data[1],corrected.data)
        and np.all(old.data[0]==0)and np.all(new.data[0]==0))
    check('channels:clock_unchanged',clock.data.tolist()==[1])
    if not metadata:metadata.extend(x.meta for x in buffers)
def contacts():
    global kernel_launches
    buffers=[]
    def a(name,shape,dtype,value=0):
        x=Guarded('contacts:'+name,shape,dtype,value);buffers.append(x);return x
    clock=a('clock',(1,),wp.int32,[0]);count=a('count',(1,),wp.int32,[3])
    indices=a('indices',(3,),wp.vec3i,[[0,-1,-1],[1,-1,-1],[2,-1,-1]])
    bary=a('bary',(3,),wp.vec3,[[1.,0.,0.]]*3);shape=a('shape',(3,),wp.int32,[0,1,0])
    vectors=a('vectors',(3,),wp.vec3);normal=a('normal',(3,),wp.vec3,[[0.,0.,1.]]*3)
    penalty=a('penalty',(3,),wp.float32,[1000.,2000.,3000.]);kd=a('kd',(3,),wp.float32,[.001]*3);mu=a('mu',(3,),wp.float32,[.05]*3)
    counts=a('counts',(1,),wp.int32);idx=a('indexrows',(1,2),wp.vec3i,-1);br=a('baryrows',(1,2),wp.vec3)
    sr=a('shaperows',(1,2),wp.int32,-1);pos=a('posrows',(1,2),wp.vec3);vel=a('velrows',(1,2),wp.vec3);nr=a('normalrows',(1,2),wp.vec3)
    kr=a('penaltyrows',(1,2),wp.float32);kdr=a('kdrows',(1,2),wp.float32);mur=a('murows',(1,2),wp.float32)
    inputs=[clock,count,indices,bary,shape,vectors,vectors,normal,penalty,kd,mu]
    outputs=[counts,idx,br,sr,pos,vel,nr,kr,kdr,mur]
    wp.launch(kernels.record_contacts,dim=2,inputs=[x.array for x in inputs],outputs=[x.array for x in outputs],device='cpu');kernel_launches+=1
    for x in buffers:x.verify()
    check('contacts:unclipped_count_and_unchanged_clock',counts.data.tolist()==[3]and clock.data.tolist()==[0]and count.data.tolist()==[3])
    for out,source in[(idx,indices),(br,bary),(sr,shape),(pos,vectors),(vel,vectors),(nr,normal),(kr,penalty),(kdr,kd),(mur,mu)]:
        check('contacts:exact_values:'+out.name,np.array_equal(out.data[0],source.data[:2]))
    if len(metadata)==7:metadata.extend(x.meta for x in buffers)

report=dict(status='running',scope=__doc__,root_cause_identified=False,memory_safety_qualified=False,
    full_software_qualified=False,repair_established=False,checks=checks,rounds=rounds)
save(report)
try:
    required=dict(PYTHONMALLOC='debug',MALLOC_CHECK_='3',CUDA_VISIBLE_DEVICES='')
    check('exact_guarded_cpu_environment',all(os.environ.get(k)==v for k,v in required.items()))
    wp.config.kernel_cache_dir=str(OUT/'warp-cache');wp.config.mode='debug'
    wp.init();wp.set_device('cpu');wp.set_module_options({'mode':'debug'},module=kernels)
    check('no_cuda_device_available',wp.get_cuda_devices()==[])
    check('actual_warp_debug_compilation_option',wp.get_module_options(kernels)['mode']=='debug')
    owned=imported_owned();sdk=[Path(wp.__file__).resolve(),Path(wp.__file__).resolve().parent/'_src/context.py',
        Path(wp.__file__).resolve().parent/'_src/types.py',Path(wp.__file__).resolve().parent/'native/array.h',
        Path(wp.__file__).resolve().parent/'native/builtin.h',Path(wp._src.context.runtime.core._name).resolve()]
    sources=sorted(owned|set(sdk)|{Path(__file__).resolve()})
    for path in sources:
        relative=path.relative_to(ROOT);hashes[str(relative)]=sha(path)
        target=OUT/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(path.read_bytes())
    snapshot=json.loads((ROOT/'reports/software-qualification-161/source-snapshot.json').read_bytes())
    check('exact_kernel_and_fixture_bytes_from_failed161',all(hashes[name]==snapshot[name]for name in(
        'labenv/contact_force_acquisition_kernels_v1.py','tests/test_contact_force_acquisition_kernels_v1.py')))
    report.update(runtime=dict(python=sys.version,executable=sys.executable,warp=importlib.metadata.version('warp-lang'),numpy=np.__version__,
        native_core_path=str(sdk[-1].relative_to(ROOT)),native_core_sha256=sha(sdk[-1])),environment=required,
        warp_module_options=wp.get_module_options(kernels),source_sha256=hashes,planned_rounds=ROUNDS,planned_guarded_pairs_per_round=PAIRS_PER_ROUND)
    save(report)
    baseline=unittest.TestResult()
    for name in unittest.defaultTestLoader.getTestCaseNames(AcquisitionKernelTests):
        # The original immutable fixture methods run unchanged. The diagnostic
        # owns wp.init/cache/debug setup instead of deleting generated code.
        AcquisitionKernelTests(name).run(baseline)
    check('original_immutable_fixture_methods_pass',baseline.testsRun==3 and not baseline.failures and not baseline.errors)
    report['original_fixture_results']=dict(test_count=baseline.testsRun,failures=baseline.failures,errors=baseline.errors,
        class_runtime_setup='Diagnostic initialization/cache/debug compilation; original fixture methods unchanged')
    save(report)
    for iteration in range(ROUNDS):
        started=time.monotonic()
        for _ in range(PAIRS_PER_ROUND):channels();contacts()
        library=DiffractionEvidenceLibrary(ROOT/DEFAULT_SOURCE)
        projection=library.project()
        raw=json.dumps(projection,sort_keys=True,separators=(',',':'),allow_nan=False).encode();expected=hashlib.sha256(raw).hexdigest()
        for _ in range(3):
            clone=copy.deepcopy(projection)
            check('actual_diffraction_deepcopy_unchanged',hashlib.sha256(json.dumps(clone,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==expected)
            del clone
        rounds.append(dict(iteration=iteration,guarded_kernel_launches=2*PAIRS_PER_ROUND,projection_sha256=expected,
            seconds=time.monotonic()-started,sentinel_checks=guard_calls))
        del library,projection;gc.collect()
        report.update(actual_guarded_kernel_launches=kernel_launches,sentinel_checks=guard_calls,buffer_metadata=metadata);save(report)
    for name,value in hashes.items():check('source_and_copy_unchanged:'+name,sha(ROOT/name)==value==sha(OUT/'sources'/name))
    generated={}
    for path in(OUT/'warp-cache').rglob('*'):
        if path.is_file():generated[str(path.relative_to(OUT))]=sha(path)
    report.update(status='diagnostic_completed_without_reproduction',generated_kernel_artifact_sha256=generated,
        actual_guarded_kernel_launches=kernel_launches,sentinel_checks=guard_calls,buffer_metadata=metadata,
        actual_original_fixture_tests=baseline.testsRun,root_cause_identified=False,repair_established=False,
        full_software_qualified=False,memory_safety_qualified=False)
except BaseException as exc:
    report.update(status='diagnostic_failed',error=repr(exc),traceback=traceback.format_exc(),
        actual_guarded_kernel_launches=kernel_launches,sentinel_checks=guard_calls)
    save(report);raise
finally:save(report)
