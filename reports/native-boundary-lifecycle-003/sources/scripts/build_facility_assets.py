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
    # Removable sheets are separate objects, not welded printer geometry.
    for i, x in enumerate((-.18, .18)):
        a.box(f'Base/plateLocator{i}', (x, .15, .19), (.008, .02, .014), 'blue')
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

def handling_assets():
    a = Asset('build_plate')
    a.body('Sample', mass=.25)
    a.box('Sample/sheet', (0, 0, .002), (.36, .34, .004), 'metal')
    a.box('Sample/coating', (0, 0, .0042), (.35, .33, .0004), 'black', False)
    a.box('Sample/graspTab', (0, -.19, .012), (.045, .04, .024), 'blue')
    a.frame('Sample', 'grasp', (0, -.19, .012))
    a.root.GetPrim().SetCustomDataByKey('scope', 'Rigid transport proxy for removable sheet; no elastic release physics')
    a.save()
    a = Asset('release_nest')
    a.body('Base', mass=1, anchored=True)
    a.box('Base/floor', (0, 0, .008), (.24, .14, .016), 'metal')
    for i, x in enumerate((-.11, .11)):
        a.box(f'Base/guide{i}', (x, 0, .024), (.008, .14, .03), 'blue')
    for i, (x, y) in enumerate(((-.085, -.05), (.085, -.05), (-.085, .05), (.085, .05))):
        a.cylinder(f'Base/locator{i}', (x, y, .019), .004, .006, 'dark')
    a.frame('Base', 'load', (0, 0, .016))
    a.frame('Base', 'approach', (0, 0, .22))
    a.save()
    a = Asset('cooling_transfer')
    a.body('Base', mass=18, anchored=True)
    a.box('Base/housing', (0, 0, .05), (.92, .55, .10), 'shell')
    a.box('Base/coolingDeck', (-.20, 0, .111), (.40, .36, .022), 'metal')
    for i in range(10):
        a.box(f'Base/vent{i}', (-.37+i*.038, -.25, .065), (.018, .005, .04), 'dark', False)
    for i, x in enumerate((-.39, -.01)):
        a.box(f'Base/sheetGuide{i}', (x, 0, .13), (.014, .37, .035), 'blue')
    # Proposed flexing fixture and cooled-part nest; actuation/adhesion not simulated.
    for i, x in enumerate((-.35, -.05)):
        a.cylinder(f'Base/releaseRoller{i}', (x, .08, .14), .012, .12, 'metal').AddRotateXOp().Set(90)
    a.box('Base/nest', (.22, -.10, .112), (.24, .14, .024), 'metal')
    for i, x in enumerate((.11, .33)):
        a.box(f'Base/nestGuide{i}', (x, -.10, .13), (.008, .14, .03), 'blue')
    # Two empty-sheet return slots, independent of the occupied transfer nest.
    for i, z in enumerate((.18, .25)):
        a.box(f'Base/returnShelf{i}', (.23, .13, z), (.39, .22, .008), 'dark')
    for i, x in enumerate((.035, .425)):
        a.box(f'Base/returnUpright{i}', (x, .20, .20), (.012, .035, .30), 'metal')
    a.panel('Base', (-.24, -.281, .055), .16)
    a.frame('Base', 'load', (-.20, 0, .122))
    a.frame('Base', 'release', (.22, -.10, .124))
    a.root.GetPrim().SetCustomDataByKey('scope', 'Proposed cooling/release station; no thermal or detachment validation')
    a.save()
    a = Asset('compression_guarded')
    a.root.GetPrim().GetReferences().AddReference('./compression.usda')
    # Existing Base is inherited; guard structure does not alter the legacy asset.
    glass = UsdShade.Material.Define(a.s, '/Asset/Looks/guardGlass')
    shader = UsdShade.Shader.Define(a.s, '/Asset/Looks/guardGlass/Shader')
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set((.35, .65, .72))
    shader.CreateInput('opacity', Sdf.ValueTypeNames.Float).Set(.20)
    shader.CreateInput('roughness', Sdf.ValueTypeNames.Float).Set(.15)
    glass.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), 'surface')
    a.materials['guardGlass'] = glass
    for i, x in enumerate((-.42, .42)):
        a.box(f'Base/guardPost{i}', (x, -.405, .87), (.025, .025, 1.6), 'dark')
        a.box(f'Base/guardSide{i}', (x, 0, .87), (.012, .8, 1.6), 'guardGlass')
    a.box('Base/guardTop', (0, 0, 1.68), (.865, .85, .03), 'dark')
    a.box('Base/guardUpperFront', (0, -.41, 1.29), (.81, .012, .73), 'guardGlass')
    a.body('Guard', (0, -.43, .54), 3)
    a.box('Guard/panel', (0, 0, 0), (.81, .014, .74), 'guardGlass')
    for i, x in enumerate((-.40, .40)):
        a.box(f'Guard/rail{i}', (x, 0, 0), (.02, .025, .74), 'dark')
    a.box('Guard/handle', (0, -.025, -.29), (.22, .03, .02), 'metal')
    a.box('Base/interlock', (.41, -.45, .19), (.025, .035, .04), 'green')
    a.slider('guard', 'Guard', (0, -.43, .54), 'Z', (0, .79))
    a.root.GetPrim().SetCustomDataByKey('scope', 'Reference-inspired shield and sliding access; interlock contract not safety-certified')
    a.save()


def preparation_assets():
    # Reference-inspired USD proxies, not exports of the earlier browser gallery.
    a = Asset('liquid_handler')
    a.body('Base', mass=45, anchored=True)
    a.box('Base/deck', (0, 0, .04), (.92, .72, .08), 'metal')
    for i, x in enumerate((-.44, .44)):
        a.box(f'Base/post{i}', (x, .32, .42), (.045, .045, .76), 'dark')
        a.box(f'Base/frontPost{i}', (x, -.33, .42), (.035, .035, .76), 'dark')
    a.box('Base/top', (0, 0, .82), (.94, .74, .04), 'shell')
    a.box('Base/rail', (0, .08, .67), (.82, .035, .035), 'metal')
    a.box('Base/carriage', (.15, .055, .64), (.11, .10, .09), 'dark')
    a.box('Base/pipette', (.15, .03, .50), (.09, .09, .25), 'shell')
    for i in range(8):
        a.cylinder(f'Base/tip{i}', (.115+i*.01, .03, .34), .003, .07, 'metal')
    for i, x in enumerate((-.15, .15)):
        a.box(f'Base/plateNest{i}', (x, -.18, .09), (.16, .12, .02), 'blue')
    a.box('Base/tipRack', (-.27, .14, .11), (.15, .11, .06), 'blue')
    for i in range(8):
        for j in range(12):
            a.cylinder(f'Base/rackTip{i}_{j}', (-.32+j*.009, .11+i*.009, .15), .0025, .025, 'metal', False)
    a.box('Base/reagentRack', (0, .20, .11), (.16, .10, .06), 'shell')
    for i in range(4):
        a.cylinder(f'Base/reagent{i}', (-.054+i*.036, .20, .16), .012, .08, 'blue')
    a.box('Base/waste', (.32, .14, .14), (.15, .18, .20), 'dark')
    a.panel('Base', (0, -.366, .045), .20)
    a.frame('Base', 'load', (-.15, -.18, .10))
    a.root.GetPrim().SetCustomDataByKey('scope', 'Dispensing contract proxy; no liquid dynamics or calibrated gantry')
    a.save()
    a = Asset('seal_station')
    a.body('Base', mass=25, anchored=True)
    # Separate sealing and peeling modules share a logical workstation.
    for i, x in enumerate((-.24, .24)):
        a.box(f'Base/chassis{i}', (x, .10, .25), (.40, .36, .50), 'shell')
        a.box(f'Base/aperture{i}', (x, -.085, .14), (.18, .012, .10), 'dark', False)
        a.box(f'Base/tray{i}', (x, -.22, .08), (.19, .23, .025), 'metal')
        a.box(f'Base/roller{i}', (x, .02, .52), (.30, .12, .09), 'blue')
        a.panel(f'Base/control{i}', (x, -.086, .34), .15)
    a.box('Base/sealWaste', (.24, .32, .10), (.30, .15, .20), 'dark')
    a.frame('Base', 'load', (-.24, -.22, .093))
    a.root.GetPrim().SetCustomDataByKey('scope', 'Two-module seal/unseal process proxy; no film mechanics, heat or internal transfer validation')
    a.save()
    a = Asset('supply_rack')
    a.body('Base', mass=5, anchored=True)
    for i, z in enumerate((.02, .22, .42)):
        a.box(f'Base/shelf{i}', (0, 0, z), (.70, .45, .025), 'metal')
        for j, x in enumerate((-.22, 0, .22)):
            a.box(f'Base/bin{i}_{j}', (x, 0, z+.06), (.18, .30, .10), 'blue')
    for i, x in enumerate((-.34, .34)):
        a.box(f'Base/post{i}', (x, .18, .25), (.025, .025, .50), 'dark')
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
            if station['device'] in ('plate_storage', 'specimen_storage'):
                for i, slot in enumerate(station['slots']):
                    self.reference(f'Stations/{sid}/{slot}', asset, (x+(i-(len(station['slots'])-1)/2)*.30, y, z), station['yaw_deg'])
            else:
                self.reference(f'Stations/{sid}', asset, (x, y, z), station['yaw_deg'])
            if station['device'] == 'cooling_transfer':
                self.shape(f'Inspection/{sid}/Mast', (x+.38, y+.24, z+.35), (.03, .03, .65), 'steel')
                self.shape(f'Inspection/{sid}/Crossbar', (x+.30, y+.24, z+.65), (.19, .03, .03), 'steel')
                self.shape(f'Inspection/{sid}/Bracket', (x+.22, y+.17, z+.65), (.03, .17, .03), 'steel')
                self.shape(f'Inspection/{sid}/Camera', (x+.22, y+.10, z+.65), (.12, .14, .07), 'dark')
                self.shape(f'Inspection/{sid}/Light', (x+.22, y+.10, z+.61), (.15, .16, .01), 'white', collision=False)
            if station['role'] == 'quarantine':
                self.shape(f'Quarantine/{sid}/Marker', (x, y, z+.005), (1.20, .80, .01), 'orange', collision=False)
            if station.get('identification_scanner'):
                self.shape(f'Scanners/{sid}/Foot', (x+.35, y, z+.015), (.15, .15, .03), 'dark')
                self.shape(f'Scanners/{sid}/Mast', (x+.35, y, z+.19), (.035, .035, .35), 'steel')
                self.shape(f'Scanners/{sid}/Head', (x+.28, y, z+.37), (.18, .09, .06), 'dark')
                self.shape(f'Scanners/{sid}/Lens', (x+.22, y-.045, z+.36), (.05, .007, .03), 'green', collision=False)
            dock = self.c['layout']['nodes'][station['dock_node']]
            self.shape(f'Docks/{sid}', (*dock, .008), (.72, 1.1, .012), 'blue', collision=False)
            for k in (-1, 1):
                self.shape(f'Docks/{sid}Marker{k+1}', (dock[0]+k*.27, dock[1], .017), (.025, .40, .004), 'white', collision=False)
        for i, sample in enumerate(self.c['samples']):
            station = self.c['layout']['stations'][sample['station']]
            x, y, z = station['position_m']
            dev = station['device']
            if dev == 'printer':
                z += .183
                self.reference(f'BuildPlates/Plate{i}', 'build_plate.usda', (x, y-.01, z), station['yaw_deg'])
                z += .005
            elif dev == 'liquid_handler':
                x += -.15 if sample['slot'] == 'a' else .15
                y -= .18
                z += .10
            else:
                slot_i = station['slots'].index(sample['slot'])
                x += (slot_i-(len(station['slots'])-1)/2)*.30
                z += .016
            asset = 'specimen.usda' if sample['carrier'] in ('specimen_carrier', 'build_plate') else 'plate384_carrier.usda'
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
        # Rear cradle has raised perimeter and retention stops for a build-plate carrier.
        self.shape('Mobile/Tray', (bx, by+.36, .46), (.44, .42, .035), 'bench')
        for i, dx in enumerate((-.215, .215)):
            self.shape(f'Mobile/TrayRail{i}', (bx+dx, by+.36, .50), (.012, .42, .06), 'blue')
        for i, dy in enumerate((.155, .565)):
            self.shape(f'Mobile/TrayStop{i}', (bx, by+dy, .50), (.44, .012, .06), 'blue')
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
    handling_assets()
    preparation_assets()
    print(Room(load_facility(args.config)).build())
