"""Compose larger room scenes from the same facility manifests as the runtime.

Geometry dimensions are explicit design assumptions. The mobile base is a
visual prototype, not a wheel/contact-qualified robot. Existing instrument
assets are reused without changing the validated small-cell configurations.
"""
import argparse
import math
import sys
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics, UsdShade, UsdLux, Gf, Sdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.facility import load_facility
from build_assets import Asset


def printer():
    a = Asset('fdm_printer')
    a.body('Base', mass=35, anchored=True)
    a.box('Base/plinth', (0, 0, .045), (.58, .53, .09), 'dark')
    a.box('Base/top', (0, 0, .66), (.58, .53, .04), 'shell')
    for i, x in enumerate((-.27, .27)):
        a.box(f'Base/side{i}', (x, .015, .35), (.035, .50, .60), 'shell')
        a.cylinder(f'Base/zrail{i}', (x*.78, .08, .34), .009, .52, 'metal')
    a.box('Base/back', (0, .25, .35), (.52, .018, .60), 'dark')
    a.box('Base/heater', (0, -.01, .17), (.38, .36, .025), 'metal')
    a.box('Base/buildplate', (0, -.01, .186), (.36, .34, .007), 'black')
    a.box('Base/xrail', (0, .04, .46), (.48, .025, .025), 'metal')
    a.box('Base/toolhead', (.06, .02, .43), (.075, .07, .075), 'blue')
    a.cylinder('Base/nozzle', (.06, .02, .383), .009, .025, 'metal')
    for i, x in enumerate((-.275, .275)):
        a.box(f'Base/frontPost{i}', (x, -.26, .35), (.025, .025, .60), 'dark')
    a.box('Base/doorHandle', (.23, -.28, .32), (.022, .035, .14), 'metal')
    a.box('Base/control', (0, -.27, .065), (.25, .025, .08), 'blue')
    a.panel('Base', (0, -.286, .068), .14)
    # Filament reel, mounted horizontally above the rear of the enclosure.
    a.cylinder('Base/reel', (0, .08, .75), .105, .09, 'dark')
    for z in (.703, .797):
        a.cylinder('Base/reelRim'+str(int(z*1000)), (0, .08, z), .12, .012, 'metal')
    for i in range(14):
        a.box(f'Base/rearVent{i}', (-.21+i*.032, .261, .56), (.012, .003, .065), 'black', False)
    a.frame('Base', 'load', (0, -.01, .19))
    a.root.GetPrim().SetCustomDataByKey('scope', 'FDM process geometry only; no deposition/cooling simulation')
    a.save()


class Room:
    def __init__(self, config):
        self.c = config
        self.path = ROOT/'assets'/f"{config['id']}.usda"
        self.s = Usd.Stage.CreateNew(str(self.path))
        UsdGeom.SetStageUpAxis(self.s, 'Z')
        UsdGeom.SetStageMetersPerUnit(self.s, 1)
        UsdPhysics.SetStageKilogramsPerUnit(self.s, 1)
        root = UsdGeom.Xform.Define(self.s, '/World')
        self.s.SetDefaultPrim(root.GetPrim())
        root.GetPrim().SetCustomData({'evidence': 'composed room; mobile manipulation unvalidated',
                                     'configuration': config['id']})
        physics = UsdPhysics.Scene.Define(self.s, '/World/Physics')
        physics.CreateGravityDirectionAttr((0, 0, -1))
        physics.CreateGravityMagnitudeAttr(9.81)
        self.materials = {}
        for name, color, rough, metal in (
            ('floor', (.23, .28, .31), .65, 0), ('white', (.78, .81, .80), .4, .1),
            ('bench', (.15, .20, .23), .25, .3), ('dark', (.025, .04, .05), .4, .2),
            ('steel', (.52, .58, .62), .25, .8), ('blue', (.015, .32, .45), .35, .2),
            ('green', (.12, .8, .5), .25, .2), ('orange', (.95, .45, .08), .4, .1)):
            mat = UsdShade.Material.Define(self.s, '/World/Looks/'+name)
            shader = UsdShade.Shader.Define(self.s, mat.GetPath().AppendChild('Shader'))
            shader.CreateIdAttr('UsdPreviewSurface')
            shader.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set(color)
            shader.CreateInput('roughness', Sdf.ValueTypeNames.Float).Set(rough)
            shader.CreateInput('metallic', Sdf.ValueTypeNames.Float).Set(metal)
            mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), 'surface')
            self.materials[name] = mat

    def shape(self, name, pos, size, material, cylinder=False, collision=True):
        p = (UsdGeom.Cylinder if cylinder else UsdGeom.Cube).Define(self.s, '/World/'+name)
        if cylinder:
            p.CreateRadiusAttr(size[0])
            p.CreateHeightAttr(size[1])
        else:
            p.CreateSizeAttr(1)
            p.AddScaleOp().Set(Gf.Vec3f(*size))
        # Translate before scale in the transform stack.
        translate = p.AddTranslateOp()
        translate.Set(Gf.Vec3d(*pos))
        ops = p.GetOrderedXformOps()
        p.SetXformOpOrder([ops[-1]]+ops[:-1])
        UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(self.materials[material])
        if collision:
            UsdPhysics.CollisionAPI.Apply(p.GetPrim())
        return p

    def reference(self, path, asset, position, yaw=0):
        x = UsdGeom.Xform.Define(self.s, '/World/'+path)
        x.GetPrim().GetReferences().AddReference('./'+asset)
        x.AddTranslateOp().Set(Gf.Vec3d(*position))
        x.AddRotateZOp().Set(yaw)
        return x

    def build(self):
        w, d = self.c['layout']['room_size_m']
        self.shape('Floor', (0, 0, -.06), (w, d, .12), 'floor')
        self.shape('BackWall', (0, d/2, 1.6), (w, .12, 3.2), 'white')
        self.shape('LeftWall', (-w/2, 0, 1.6), (.12, d, 3.2), 'white')
        self.shape('BackTrim', (0, d/2-.08, .12), (w, .05, .24), 'dark')
        self.shape('LeftTrim', (-w/2+.08, 0, .12), (.05, d, .24), 'dark')
        for i in range(int(w)):
            self.shape(f'TileX{i}', (-w/2+i, 0, .001), (.008, d, .002), 'steel', collision=False)
        for i in range(int(d)):
            self.shape(f'TileY{i}', (0, -d/2+i, .001), (w, .008, .002), 'steel', collision=False)
        for sign in (-1, 1):
            self.shape(f'Aisle{sign+1}', (0, sign*.48, .004), (6.5, .035, .004), 'blue', collision=False)
        for i in range(4):
            self.shape(f'WallPanel{i}', (-2.8+i*1.8, d/2-.07, 2.1), (1.55, .02, 1.1), 'bench', collision=False)
            self.shape(f'WallStrip{i}', (-2.8+i*1.8, d/2-.09, 2.65), (1.55, .02, .025), 'blue', collision=False)
        for sid, station in self.c['layout']['stations'].items():
            x, y, z = station['position_m']
            self.shape(f'Benches/{sid}/Top', (x, y, z-.035), (1.25, .9, .07), 'bench')
            for k, (dx, dy) in enumerate(((-.55, -.36), (.55, -.36), (-.55, .36), (.55, .36))):
                self.shape(f'Benches/{sid}/Leg{k}', (x+dx, y+dy, .38), (.055, .055, .76), 'steel')
            self.shape(f'Benches/{sid}/Cabinet', (x-.40, y, .42), (.35, .72, .62), 'white')
            front = -1 if y > 0 else 1
            for k in range(3):
                self.shape(f'Benches/{sid}/Drawer{k}', (x-.40, y+front*.369, .23+k*.18), (.32, .018, .15), 'white')
                self.shape(f'Benches/{sid}/Handle{k}', (x-.40, y+front*.39, .28+k*.18), (.19, .018, .012), 'steel')
            asset = self.c['catalog'][station['device']]['asset']
            if station['role'] in ('archive', 'input'):
                for i, slot in enumerate(station['slots']):
                    self.reference(f'Stations/{sid}/{slot}', asset, (x+(i-(len(station['slots'])-1)/2)*.30, y, z), station['yaw_deg'])
            else:
                self.reference(f'Stations/{sid}', asset, (x, y, z), station['yaw_deg'])
            dock = self.c['layout']['nodes'][station['dock_node']]
            self.shape(f'Docks/{sid}', (*dock, .008), (.65, .60, .012), 'blue', collision=False)
            for k in (-1, 1):
                self.shape(f'Docks/{sid}Marker{k+1}', (dock[0]+k*.27, dock[1], .017), (.025, .40, .004), 'white', collision=False)
        for i, sample in enumerate(self.c['samples']):
            station = self.c['layout']['stations'][sample['station']]
            x, y, z = station['position_m']
            dev = station['device']
            if dev == 'printer':
                z += .19
            else:
                slot_i = station['slots'].index(sample['slot'])
                x += (slot_i-(len(station['slots'])-1)/2)*.30
                z += .016
            asset = 'specimen.usda' if sample['carrier'] == 'specimen_carrier' else 'plate384_carrier.usda'
            self.reference(f'Samples/Sample{i}', asset, (x, y, z), station['yaw_deg'])
        # Mobile base geometry is deliberately static until a validated locomotion adapter exists.
        bx, by = self.c['layout']['nodes'][self.c['robot']['start_node']]
        self.shape('Mobile/Base', (bx, by, .23), (.62, .65, .32), 'white')
        self.shape('Mobile/Bumper', (bx, by, .12), (.66, .69, .10), 'dark')
        self.shape('Mobile/Top', (bx, by, .40), (.60, .63, .04), 'blue')
        self.shape('Mobile/Pedestal', (bx, by, .52), (.22, .22, .24), 'steel')
        for i, (dx, dy) in enumerate(((-.28, -.22), (.28, -.22), (-.28, .22), (.28, .22))):
            wheel = self.shape(f'Mobile/Wheel{i}', (bx+dx, by+dy, .105), (.10, .07), 'dark', cylinder=True)
            wheel.AddRotateYOp().Set(90)
        self.shape('Mobile/Lidar', (bx, by-.30, .43), (.055, .05), 'dark', cylinder=True, collision=False)
        self.shape('Mobile/Tray', (bx, by+.23, .46), (.40, .16, .035), 'bench')
        self.shape('Mobile/Status', (bx, by-.335, .29), (.28, .01, .025), 'green', collision=False)
        mount = UsdGeom.Xform.Define(self.s, '/World/Mobile/ArmMount')
        mount.AddTranslateOp().Set(Gf.Vec3d(bx, by, .65))
        mount.GetPrim().SetCustomDataByKey('role', 'render script adds supported Franka here; no mobile-arm control qualification')
        dome = UsdLux.DomeLight.Define(self.s, '/World/Light')
        dome.CreateIntensityAttr(650)
        for i, x in enumerate((-2, 0, 2)):
            light = UsdLux.RectLight.Define(self.s, f'/World/CeilingLight{i}')
            light.AddTranslateOp().Set(Gf.Vec3d(x, 0, 3.1))
            light.CreateWidthAttr(1.2)
            light.CreateHeightAttr(3)
            light.CreateIntensityAttr(500)
        for name, eye, target in (
            ('Overview', (8, -10, 8), (0, .15, .7)),
            ('Aisle', (5, -4.6, 3.2), (-.4, .8, 1.1)),
            ('Workstations', (4.8, 1.0, 3.8), (0, 1.6, 1.2)),
        ):
            camera = UsdGeom.Camera.Define(self.s, '/World/Cameras/'+name)
            matrix = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*target), Gf.Vec3d(0, 0, 1))
            camera.AddTransformOp().Set(matrix.GetInverse())
            camera.CreateFocalLengthAttr(27)
            camera.CreateClippingRangeAttr((.05, 100))
        self.s.GetRootLayer().Save()
        return self.path


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='configs/facilities/materials.facility.json')
    args = parser.parse_args()
    printer()
    print(Room(load_facility(args.config)).build())
