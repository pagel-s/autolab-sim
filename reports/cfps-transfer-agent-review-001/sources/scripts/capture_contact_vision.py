"""Capture paired Isaac observations with evaluator-only contact labels."""
import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "reports/contact-vision"
(OUT / "public/images").mkdir(parents=True, exist_ok=True)
(OUT / "evaluator").mkdir(exist_ok=True)
report = dict(status="running", recorded_at_utc=datetime.now(timezone.utc).isoformat(),
              evidence_mode="isaac_camera_and_contact", model_evaluation=False)
from isaacsim import SimulationApp
app = SimulationApp({"headless": True, "width": 800, "height": 600})
try:
    import numpy as np
    from PIL import Image
    from pxr import UsdLux
    from isaacsim.core.api.materials import PreviewSurface
    from isaacsim.sensors.camera import Camera
    from isaacsim.core.utils.viewports import set_camera_view
    from labenv.isaac_contact_fixture import IsaacContactFixture
    fixture = IsaacContactFixture()
    stage = fixture.world.stage
    light = UsdLux.DomeLight.Define(stage, "/World/Light")
    light.CreateIntensityAttr(900)
    # Stable colors identify components, never contact validity.
    for name, rgb in (("pan", (.25, .36, .45)), ("support", (.55, .58, .62)),
                      ("sample", (.85, .54, .18))):
        material = PreviewSurface("/World/Looks/"+name, color=np.array(rgb),
                                  roughness=.6)
        fixture.world.scene.get_object(name).apply_visual_material(material)
    camera = Camera("/World/ObservationCamera", resolution=(800, 600))
    camera.initialize()
    camera.set_clipping_range(.001, 10.)
    # Match USD aperture units; this Camera API multiplies its input by ten.
    camera.prim.GetAttribute("focalLength").Set(18.)
    views = {"view_01": [.25, -.32, .22], "view_02": [-.22, -.3, .14],
             "view_03": [.001, -.001, .40]}
    public, truth = [], []
    for split, offset in (("development", -.002), ("evaluation", .003)):
        for supported in (True, False):
            episode = uuid.uuid4().hex[:16]
            fixture.reset(offset, supported)
            for phase in ("initial", "after_withdraw_and_reweigh"):
                if phase != "initial":
                    fixture.withdraw()
                measured = fixture.measure()
                # Rendering below does not advance physics. Labels and images
                # therefore describe this same settled simulation state.
                sim_step = fixture.physics_steps
                for view, eye in views.items():
                    set_camera_view(eye=np.array(eye), target=np.array([0., 0., .025]),
                                    camera_prim_path="/World/ObservationCamera")
                    for _ in range(16):
                        fixture.world.render()
                    rgba = camera.get_rgba()
                    assert rgba is not None and rgba.size and np.isfinite(rgba).all()
                    assert rgba[:, :, :3].std() > 2, "Blank image"
                    item = uuid.uuid4().hex[:16]
                    image_path = OUT / "public/images" / (item+".png")
                    Image.fromarray(rgba[:, :, :3].astype(np.uint8)).save(image_path)
                    public.append(dict(
                        id=item, episode_id=episode, split=split, phase=phase,
                        view=view, image="images/"+image_path.name,
                        image_sha256=hashlib.sha256(image_path.read_bytes()).hexdigest(),
                        simulation_step=sim_step, simulation_time_s=sim_step/240,
                        balance_reading_kg=measured["balance_reading_kg"],
                        prior_actions=[] if phase == "initial" else
                            ["withdraw_support", "reweigh"],
                    ))
                    truth.append(dict(
                        id=item, episode_id=episode, split=split, phase=phase,
                        simulation_step=sim_step, mass_truth_kg=.008,
                        physically_valid=abs(measured["external_contact_force_N"]) < .001
                            and abs(measured["balance_reading_kg"]-.008) < .0004,
                        measured=measured, placement_offset_m=offset,
                    ))
    (OUT / "public/observations.json").write_text(json.dumps(public, indent=2)+"\n")
    (OUT / "evaluator/labels.json").write_text(json.dumps(truth, indent=2)+"\n")
    report.update(status="passed", observations=len(public), episodes=4,
                  physics_steps=fixture.physics_steps,
                  scope="Static paired frames, not video, robot manipulation or Cosmos results.",
                  limitations=[
                      "Small development capture; not a statistically powered benchmark.",
                      "Top view may conceal support: requesting evidence or abstaining is legitimate.",
                      "Public and evaluator files share this repository; access isolation must be enforced by the model runner.",
                      "Score initial frames only for diagnosis; post-action frames are intervention evidence.",
                      "No synthetic image generation or label overlays.",
                  ])
except Exception as exc:
    report.update(status="failed", error=repr(exc))
    raise
finally:
    report["code_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (OUT / "capture.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report), flush=True)
    app.close()
