"""Export frozen room assets for read-only live native-pose inspection."""
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_live_observer import export_live

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--physical',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=export_live(ROOT,args.physical,args.output);print('LIVE ROOM',result['num_worlds'],'frozen rooms; no qualification inferred')
