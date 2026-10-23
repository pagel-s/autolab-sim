"""Human-operated real Isaac cell using the same public robot/device action API."""
import io
import json
from urllib.parse import urlparse
from .research_viewer import ROOT, handler_for
from .public_affordances import available_actions
from .measurement_tools import PublicMeasurementStore


class RobotCellConsole:
    def __init__(self, env, seed):
        self.env=env
        self.seed=seed
        self.reset()

    def reset(self):
        self.env.reset(seed=self.seed)
        self.store=PublicMeasurementStore()
        self.trace=[]
        self.finished=False
        self.outcome=None
        return self.state()

    def state(self):
        obs=self.env.observe()
        return dict(mode='live_isaac_robot_cell',observation=obs,
                    choices=[] if self.finished else available_actions(obs),
                    trace=self.trace,finished=self.finished,outcome=self.outcome,
                    assistance='Choices filtered by public preconditions; physical checks remain active.')

    def action(self, command):
        if not isinstance(command,dict):raise ValueError('command must be a JSON object')
        obs,_,done,truncated,info=self.env.step(command)
        self.finished=done or truncated
        self.trace.append(dict(request=command,feedback=self.store.feedback(info)))
        if self.finished:self.outcome=dict(operational_success=info.get('code')=='task_completed',code=info.get('code'))
        return self.state()

    def image(self):
        import numpy as np
        from PIL import Image
        backend=self.env._backend
        for _ in range(4):backend.world.render()
        pixels=backend.camera.get_rgba()
        if pixels is None or not pixels.size:raise ValueError('Camera not ready')
        stream=io.BytesIO()
        Image.fromarray(pixels[:,:,:3].astype(np.uint8)).save(stream,format='PNG')
        return stream.getvalue()


def cell_handler(console):
    Base=handler_for(console)
    class Handler(Base):
        def do_GET(self):
            if not self.allowed_host():return self.reply({'error':'Local host required'},403)
            if urlparse(self.path).path=='/':
                return self.reply((ROOT/'viewer/robot-cell.html').read_bytes(),content_type='text/html; charset=utf-8')
            return super().do_GET()

        def do_POST(self):
            origin=self.headers.get('Origin')
            if not self.allowed_host() or (origin and origin!='http://'+self.headers['Host']):
                return self.reply({'error':'Local same-origin requests only'},403)
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=16384:raise ValueError('Invalid body length')
                body=json.loads(self.rfile.read(length))
                if not isinstance(body,dict):raise ValueError('JSON object required')
                if self.path=='/api/reset':return self.reply(console.reset())
                if self.path=='/api/action':return self.reply(console.action(body.get('command')))
                return self.reply({'error':'Not found'},404)
            except (ValueError,TypeError,RuntimeError) as exc:
                return self.reply({'error':str(exc)},400)
    return Handler
