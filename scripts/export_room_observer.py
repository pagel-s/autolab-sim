"""Create a freely orbitable room observer from completed native evidence."""
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_observer import export_run

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--physical',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=export_run(a.physical,a.output);print(result['status'],result['num_worlds'],'worlds')
