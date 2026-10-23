"""Export the authored mobile laboratory for native Isaac Lab scene cloning.

Called inside the existing simulator only. Export is a topology bridge, not
qualification of manipulation or of the new batched physics backend.
"""
import hashlib


def export_template(stage, destination):
    from pxr import Usd, UsdPhysics, UsdLux, PhysxSchema
    clone = Usd.Stage.Open(stage.Flatten())
    root = clone.GetPrimAtPath('/World')
    if not root:
        raise ValueError('Expected the existing laboratory World root')
    clone.SetDefaultPrim(root)
    remove = []
    for prim in clone.Traverse():
        path = str(prim.GetPath())
        if (prim.IsA(UsdPhysics.Scene) or prim.IsA(UsdLux.DomeLight)
                or path == '/World/Camera' or path == '/World/defaultGroundPlane'
                or not path.startswith('/World')):
            remove.append(path)
    for path in sorted(remove, key=len, reverse=True):
        clone.RemovePrim(path)
    support = clone.GetPrimAtPath('/World/DiagnosticSupport')
    if support:
        UsdPhysics.RigidBodyAPI.Apply(support).CreateKinematicEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(support).CreateMassAttr(1.)
    sample = clone.GetPrimAtPath('/World/PickSample')
    if not sample:
        raise ValueError('A physical specimen is required in the native template')
    PhysxSchema.PhysxContactReportAPI.Apply(sample).CreateThresholdAttr(0.)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not clone.GetRootLayer().Export(str(destination)):
        raise RuntimeError('Native scene export failed')
    return dict(path=str(destination), sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                changes=['Global ground, camera and simulation settings supplied by native runner',
                         'External diagnostic support converted to an independently driven kinematic rigid body'],
                scope=__doc__)
