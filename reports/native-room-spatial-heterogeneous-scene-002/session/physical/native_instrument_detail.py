"""Original unbranded frame geometry and evidence-driven native instrument display.

Reference proportions/components: public Instron 6800 photographs and 68TM-5
preinstallation documentation. No manufacturer CAD, textures or logos are used.
The existing frame, guard and crosshead collision shapes remain authoritative.
Two additional monitor-arm/housing colliders belong to the monitored Bench3 body.
Decorative screws, trim and rounded surfaces are visual detail, not extra bodies.
"""
import math
import json

from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, Vt


DETAIL = '/World/Bench3/Device/Base/Detail'
DISPLAY = DETAIL + '/Monitor/Readout'
SEGMENTS = {'0': 'abcdef', '1': 'bc', '2': 'abdeg', '3': 'abcdg',
            '4': 'bcfg', '5': 'acdfg', '6': 'acdefg', '7': 'abc',
            '8': 'abcdefg', '9': 'abcdfg', '-': 'g', ' ': ''}
PHASES = ('setup', 'testing', 'complete', 'fault')


def _material(stage, name, color, metallic=0., roughness=.4, emission=False, opacity=1.):
    path='/World/DetailLooks/'+name
    mat=UsdShade.Material.Define(stage,path)
    shader=UsdShade.Shader.Define(stage,path+'/Shader');shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metallic)
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(roughness)
    shader.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity)
    if opacity==0:shader.CreateInput('opacityThreshold',Sdf.ValueTypeNames.Float).Set(.5)
    if emission:shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return mat


def _bind(prim, material):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(material)


def _box(stage,path,position,size,material,collision=False):
    cube=UsdGeom.Cube.Define(stage,path);cube.CreateSizeAttr(1.)
    cube.AddTranslateOp().Set(Gf.Vec3d(*position));cube.AddScaleOp().Set(Gf.Vec3f(*size))
    cube.CreateExtentAttr([Gf.Vec3f(-.5),Gf.Vec3f(.5)]);_bind(cube.GetPrim(),material)
    if collision:UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
    return cube.GetPrim()


def _cylinder(stage,path,position,radius,height,material,axis='Z'):
    shape=UsdGeom.Cylinder.Define(stage,path);shape.CreateRadiusAttr(radius)
    shape.CreateHeightAttr(height);shape.CreateAxisAttr(axis)
    shape.AddTranslateOp().Set(Gf.Vec3d(*position));_bind(shape.GetPrim(),material)
    return shape.GetPrim()


def _rounded_box(stage,path,position,size,radius,material):
    """Beveled box mesh with rounded silhouette; no hidden external geometry."""
    x,y,z=[v/2 for v in size];r=min(radius,x*.8,y*.8,z*.8)
    points=[];rings=[]
    for height,inset in [(-z,r),(-z+r,0),(z-r,0),(z,r)]:
        ring=[]
        for cx,cy,start in [(x-r,y-r,0),(-x+r,y-r,90),(-x+r,-y+r,180),(x-r,-y+r,270)]:
            for k in range(5):
                a=math.radians(start+22.5*k);rad=max(.00001,r-inset)
                ring.append(len(points));points.append((position[0]+cx+rad*math.cos(a),position[1]+cy+rad*math.sin(a),position[2]+height))
        rings.append(ring)
    faces=[list(reversed(rings[0])),rings[-1]]
    for lower,upper in zip(rings,rings[1:]):
        faces.extend([[lower[k],lower[(k+1)%20],upper[(k+1)%20],upper[k]] for k in range(20)])
    mesh=UsdGeom.Mesh.Define(stage,path);mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in points]))
    mesh.CreateFaceVertexCountsAttr([len(f) for f in faces]);mesh.CreateFaceVertexIndicesAttr([v for f in faces for v in f])
    mesh.CreateSubdivisionSchemeAttr('none');_bind(mesh.GetPrim(),material)
    return mesh.GetPrim()


def _label(stage,path,text,position,pixel,material):
    """Original UI text baked into plain USD polygons; no font/texture dependency."""
    from PIL import Image,ImageDraw,ImageFont
    font=ImageFont.load_default(size=14);box=font.getbbox(text)
    image=Image.new('1',(box[2]-box[0]+2,box[3]-box[1]+2))
    ImageDraw.Draw(image).text((1-box[0],1-box[1]),text,font=font,fill=1)
    points=[];faces=[]
    for row in range(image.height):
        col=0
        while col<image.width:
            if not image.getpixel((col,row)):col+=1;continue
            start=col
            while col<image.width and image.getpixel((col,row)):col+=1
            x=position[0]+start*pixel;z=position[2]-row*pixel;y=position[1]
            first=len(points);points.extend([(x,y,z),(x+(col-start)*pixel,y,z),(x+(col-start)*pixel,y,z-pixel),(x,y,z-pixel)])
            faces.append([first,first+1,first+2,first+3])
    mesh=UsdGeom.Mesh.Define(stage,path);mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in points]))
    mesh.CreateFaceVertexCountsAttr([4]*len(faces));mesh.CreateFaceVertexIndicesAttr([v for f in faces for v in f])
    mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True);_bind(mesh.GetPrim(),material)


def _digits(stage,path,z,material):
    locations={'a':(0,.031,.017,.0025),'b':(.009,.023,.0025,.014),
               'c':(.009,.007,.0025,.014),'d':(0,0,.017,.0025),
               'e':(-.009,.007,.0025,.014),'f':(-.009,.023,.0025,.014),
               'g':(0,.0155,.017,.0025)}
    for digit in range(4):
        x=-.105+.029*digit
        for name,(dx,dz,width,height) in locations.items():
            _box(stage,f'{path}/Digit{digit}/{name}',(x+dx,-.075,z+dz),(width,.001,height),material)
        _cylinder(stage,f'{path}/Digit{digit}/point',(x+.013,-.075,z),.0016,.001,material,axis='Y')


def add_detail(stage):
    """Enrich the native stage, preserving all original physical primitives."""
    if not stage.GetPrimAtPath('/World/CompressionCrosshead'):raise ValueError('Spatial room crosshead required')
    looks={name:_material(stage,name,*args) for name,args in {
        'Graphite':((.035,.042,.052),.25,.28),'Silver':((.55,.62,.67),.85,.22),
        'RedAnodized':((.48,.025,.035),.65,.29),'OffWhite':((.72,.75,.77),.15,.38),
        'Black':((.007,.012,.015),0.,.38),'Green':((.12,.85,.5),0.,.3,True),
        'Amber':((1.,.48,.07),0.,.3,True),'Red':((.95,.035,.02),0.,.3,True),
        'Ink':((.53,.8,.77),0.,.45,True),'Mask':((0.,0.,0.),0.,.4,False,0.)}.items()}
    base='/World/Bench3/Device/Base';UsdGeom.Xform.Define(stage,DETAIL)
    # Rounded visual skins stay attached to the existing compound frame.
    for i,x in enumerate((-.3,.3)):
        _bind(stage.GetPrimAtPath(f'{base}/column{i}'),looks['Mask'])
        _rounded_box(stage,f'{DETAIL}/Column{i}',(x,.07,.91),(.104,.159,1.399),.011,looks['Graphite'])
        for dx in (-.04,.04):_box(stage,f'{DETAIL}/Column{i}Trim{int(dx>0)}',(x+dx,-.011,.91),(.006,.003,1.35),looks['Silver'])
        for z in (.28,1.50):
            _cylinder(stage,f'{DETAIL}/Bearing{i}_{int(z*100)}',(x,-.025,z),.034,.055,looks['Silver'])
        _box(stage,f'{DETAIL}/Scale{i}',(x+.058,-.016,.94),(.014,.002,1.15),looks['OffWhite'])
        for k in range(58):_box(stage,f'{DETAIL}/ScaleTick{i}_{k}',(x+.058,-.0175,.37+k*.02),(.012 if k%5==0 else .006,.001,.0008),looks['Graphite'])
    for name in ('plinth','bed','top'):
        p=stage.GetPrimAtPath(base+'/'+name);_bind(p,looks['Mask'])
        _rounded_box(stage,f'{DETAIL}/{name}Skin',p.GetAttribute('xformOp:translate').Get(),p.GetAttribute('xformOp:scale').Get(),.012,looks['Graphite'])
    _box(stage,DETAIL+'/BedInsert',(0,-.0975,.236),(.47,.37,.002),looks['Silver'])
    # Housing/arm are two explicit additional colliders under monitored Bench3.
    _box(stage,DETAIL+'/MonitorArm',(.48,.07,1.13),(.36,.045,.045),looks['Graphite'],True)
    panel=UsdGeom.Xform.Define(stage,DETAIL+'/Monitor');panel.AddTranslateOp().Set(Gf.Vec3d(.61,-.055,1.13))
    _box(stage,DETAIL+'/Monitor/Housing',(0,-.035,0),(.30,.06,.25),looks['Graphite'],True)
    _rounded_box(stage,DETAIL+'/Monitor/Bezel',(0,-.036,0),(.299,.059,.249),.014,looks['Graphite'])
    _box(stage,DETAIL+'/Monitor/Screen',(0,-.068,0),(.27,.004,.217),looks['Black'])
    _label(stage,DISPLAY+'/Title','COMPRESSION',(-.124,-.075,.099),.0009,looks['Ink'])
    _label(stage,DISPLAY+'/ForceLabel','FORCE / N',(-.124,-.075,.071),.0007,looks['Ink'])
    _label(stage,DISPLAY+'/HeightLabel','HEIGHT / mm',(-.124,-.075,-.006),.0007,looks['Ink'])
    _digits(stage,DISPLAY+'/Force',.026,looks['Green']);_digits(stage,DISPLAY+'/Height',-.053,looks['Green'])
    for i,phase in enumerate(PHASES):
        x=-.109+i*.064
        _cylinder(stage,DISPLAY+'/Phase/'+phase,(x,-.075,-.087),.004,.002,looks[{'setup':'Ink','testing':'Amber','complete':'Green','fault':'Red'}[phase]],'Y')
        _label(stage,DISPLAY+'/PhaseLabel/'+phase,phase.upper(),(x-.017,-.075,-.098),.00042,looks['Ink'])
    # The load cell, shaft and platen stay on the actual moving crosshead.
    cross='/World/CompressionCrosshead';UsdGeom.Xform.Define(stage,cross+'/Detail')
    _bind(stage.GetPrimAtPath(cross+'/beam'),looks['Mask'])
    _rounded_box(stage,cross+'/Detail/Beam',(0,.035,0),(.659,.189,.089),.01,looks['Graphite'])
    for z in (-.06,-.09):_cylinder(stage,cross+'/Detail/LoadCellBand'+str(abs(int(z*100))),(0,-.0975,z),.037,.012,looks['RedAnodized'])
    for k in range(8):
        a=k*math.tau/8
        _cylinder(stage,cross+f'/Detail/CellBolt{k}',(.026*math.cos(a),-.0975+.026*math.sin(a),-.096),.0024,.003,looks['Silver'])
    for i,x in enumerate((-.28,.28)):
        for j,z in enumerate((-.025,.025)):_cylinder(stage,cross+f'/Detail/Bolt{i}_{j}',(x,-.061,z),.004,.004,looks['Silver'],'Y')
    guard='/World/CompressionGuard';UsdGeom.Xform.Define(stage,guard+'/Detail')
    for i,z in enumerate((-.36,.36)):_box(stage,guard+f'/Detail/Seal{i}',(0,-.01,z),(.79,.008,.012),looks['Graphite'])
    for i,x in enumerate((-.085,.085)):_cylinder(stage,guard+f'/Detail/HandleMount{i}',(x,-.024,-.29),.012,.027,looks['Silver'],'Y')
    _label(stage,guard+'/Detail/Label','INTERLOCKED TEST SPACE',(-.18,-.009,.315),.00075,looks['Ink'])
    stage.GetPrimAtPath(DETAIL).SetCustomDataByKey('scope',__doc__)
    stage.GetPrimAtPath(DETAIL).SetCustomDataByKey('additional_monitored_colliders',2)
    update_readout(stage,'/World',phase='setup')
    return dict(visual_gprims=sum(p.IsA(UsdGeom.Gprim) for p in Usd.PrimRange(stage.GetPrimAtPath(DETAIL))),additional_colliders=2,
                monitor_root=DETAIL+'/Monitor',display_path=DISPLAY)


def _set_digits(stage,path,value):
    text='----' if value is None else value.replace('.','')
    if len(text)!=4 or any(c not in SEGMENTS for c in text):raise ValueError('Four representable display digits required')
    point=-1 if value is None or '.'not in value else value.index('.')-1
    active=[]
    for digit,char in enumerate(text):
        for segment in 'abcdefg':
            prim=stage.GetPrimAtPath(f'{path}/Digit{digit}/{segment}')
            visible=segment in SEGMENTS[char]
            UsdGeom.Imageable(prim).GetVisibilityAttr().Set('inherited' if visible else 'invisible')
            if visible:active.append(f'{digit}/{segment}')
        UsdGeom.Imageable(stage.GetPrimAtPath(f'{path}/Digit{digit}/point')).GetVisibilityAttr().Set('inherited' if digit==point else 'invisible')
    return dict(digits=text,decimal_after=point,segments=active)


def update_readout(stage,world,*,phase,force_N=None,height_m=None):
    """Set actual public process values; missing readings show dashes, not zero."""
    if phase not in PHASES:raise ValueError('Known instrument phase required')
    root=world+DISPLAY.removeprefix('/World')
    if not stage.GetPrimAtPath(root):return None
    for value in (force_N,height_m):
        if value is not None and (type(value)not in(int,float) or not math.isfinite(value)):raise ValueError('Finite process reading required')
    force=None if force_N is None else f'{abs(force_N):05.2f}'
    height=None if height_m is None else f'{height_m*1000:05.1f}'
    # Explicit overload/fault is preferable to showing wrapped or truncated data.
    if ((force is not None and (abs(force_N)>=100 or len(force.replace('.',''))!=4))
            or (height is not None and (not 0<=height_m<1 or len(height.replace('.',''))!=4))):
        phase='fault';force=height=None
    rendered=dict(phase=phase,force_N=force_N,height_m=height_m,
                  force_display=_set_digits(stage,root+'/Force',force),height_display=_set_digits(stage,root+'/Height',height))
    for name in PHASES:UsdGeom.Imageable(stage.GetPrimAtPath(root+'/Phase/'+name)).GetVisibilityAttr().Set('inherited' if name==phase else 'invisible')
    stage.GetPrimAtPath(root).CreateAttribute('autolab:processReadout',Sdf.ValueTypeNames.String).Set(json.dumps(rendered,sort_keys=True))
    return rendered


def read_rendered_readout(stage,world):
    """Read authored scene visibility back, independently of desired UI values."""
    root=world+DISPLAY.removeprefix('/World')
    if not stage.GetPrimAtPath(root):return None
    result={}
    for row in ('Force','Height'):
        digits=[];points=[]
        for i in range(4):
            active=''.join(s for s in 'abcdefg' if UsdGeom.Imageable(stage.GetPrimAtPath(f'{root}/{row}/Digit{i}/{s}')).ComputeVisibility()!='invisible')
            digits.append(next((c for c,segments in SEGMENTS.items() if segments==active),'?'))
            if UsdGeom.Imageable(stage.GetPrimAtPath(f'{root}/{row}/Digit{i}/point')).ComputeVisibility()!='invisible':points.append(i)
        result[row.lower()]=dict(digits=''.join(digits),decimal_after=points)
    result['phase']=[name for name in PHASES if UsdGeom.Imageable(stage.GetPrimAtPath(root+'/Phase/'+name)).ComputeVisibility()!='invisible']
    return result
