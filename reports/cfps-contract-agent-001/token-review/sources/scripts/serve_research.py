"""Interactive localhost console: saved traces, images and balance diagnostics."""
import argparse
import sys
from http.server import HTTPServer
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.research_viewer import Console
from labenv.research_catalog import handler_for

p = argparse.ArgumentParser()
p.add_argument("--port", type=int, default=8785)
p.add_argument("--live", action="store_true", help="Start Isaac physics and a live camera (GPU required)")
p.add_argument("--operator",action="store_true",help="Enable validated local native-job launch/stop controls")
a = p.parse_args()
app = None
try:
    fixture = camera = None
    if a.live:
        from isaacsim import SimulationApp
        app = SimulationApp({"headless": True})
        import numpy as np
        from pxr import UsdLux
        from isaacsim.core.api.materials import PreviewSurface
        from isaacsim.sensors.camera import Camera
        from isaacsim.core.utils.viewports import set_camera_view
        from labenv.isaac_contact_fixture import IsaacContactFixture
        fixture = IsaacContactFixture()
        light = UsdLux.DomeLight.Define(fixture.world.stage, "/World/Light")
        light.CreateIntensityAttr(900)
        for name, color in (("pan", (.25, .36, .45)), ("support", (.55, .58, .62)),
                            ("sample", (.85, .54, .18))):
            material = PreviewSurface("/World/Looks/"+name, color=np.array(color), roughness=.6)
            fixture.world.scene.get_object(name).apply_visual_material(material)
        camera = Camera("/World/Camera", resolution=(800, 600))
        camera.initialize()
        camera.set_clipping_range(.001, 10.)
        camera.prim.GetAttribute("focalLength").Set(18.)
        set_camera_view(eye=np.array([.25, -.32, .22]), target=np.array([0., 0., .025]),
                        camera_prim_path="/World/Camera")
    console = Console(fixture, camera)
    supervisor=None
    if a.operator:
        from labenv.native_supervisor import NativeSupervisor
        supervisor=NativeSupervisor(ROOT);supervisor.refresh()
    class ResearchServer(HTTPServer):
        def service_actions(self):
            if supervisor is not None:supervisor.refresh()
    with ResearchServer(("127.0.0.1", a.port), handler_for(console,supervisor)) as server:
        print(f"Research console: http://127.0.0.1:{a.port}/ (live={a.live})", flush=True)
        server.serve_forever()
finally:
    if app:
        app.close()
