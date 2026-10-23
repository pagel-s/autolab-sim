"""Serve a live, physically executed robot cell to human operators on localhost."""
import argparse
from http.server import HTTPServer
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment,load_scenario
from labenv.robot_cell_console import RobotCellConsole,cell_handler
p=argparse.ArgumentParser()
p.add_argument('--domain',choices=['materials','biology'],default='materials')
p.add_argument('--port',type=int,default=8786)
p.add_argument('--seed',type=int,default=301)
a=p.parse_args()
if a.domain=='biology':
    from labenv.biology_backend import BiologyBackend as Backend
else:
    from labenv.isaac_backend import IsaacBackend as Backend
backend=Backend()
try:
    env=LabEnvironment(load_scenario(ROOT/f'configs/{a.domain}.multi.environment.json'),backend)
    console=RobotCellConsole(env,a.seed)
    with HTTPServer(('127.0.0.1',a.port),cell_handler(console)) as server:
        print(f'Live {a.domain} robot cell: http://127.0.0.1:{a.port}/',flush=True)
        server.serve_forever()
finally:
    backend.close()
