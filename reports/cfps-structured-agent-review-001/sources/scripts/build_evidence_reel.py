"""Assemble a captioned evidence reel from real, dated simulator recordings.

No generated robot footage, interpolated actions, speech or accelerated clips.
This is a working engineering reel, not a final hackathon submission.
"""
from pathlib import Path
import hashlib,json,subprocess,sys,textwrap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'reports/evidence-reel';out.mkdir(exist_ok=True);parts=out/'parts';parts.mkdir(exist_ok=True)
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();manifest=[]
def encode(args,dest):
 subprocess.run([ffmpeg,'-y','-loglevel','error',*args,'-an','-vf','scale=960:720:force_original_aspect_ratio=decrease,pad=960:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=10','-c:v','libx264','-pix_fmt','yuv420p','-threads','2',str(dest)],check=True)
def card(name,title,lines,seconds,figure=False):
 path=parts/(name+'.png');fig=plt.figure(figsize=(9.6,7.2),dpi=100,facecolor='#f2f6f4')
 fig.text(.07,.87,title,fontsize=25,color='#163d39',weight='bold')
 y=.72
 if figure:
  ax=fig.add_axes([.02,.25,.96,.44]);ax.imshow(plt.imread(ROOT/'reports/expansion-figure/evidence.png'));ax.axis('off');y=.17
 for line in lines:
  wrapped=textwrap.fill(line,68)
  fig.text(.07,y,wrapped,fontsize=15,color='#203d42',linespacing=1.5,va='top');y-=.09+.042*wrapped.count('\n')
 fig.text(.07,.045,'AUTOLAB  |  WORKING EVIDENCE REEL  |  20 OCT 2026',fontsize=10,color='#627574')
 fig.savefig(path,dpi=100);plt.close(fig)
 dest=parts/(name+'.mp4');encode(['-loop','1','-framerate','10','-i',str(path),'-t',str(seconds)],dest)
 manifest.append(dict(kind='caption',part=str(dest.relative_to(ROOT)),seconds=seconds));return dest
def clip(name,source,start,seconds):
 source=ROOT/source;dest=parts/(name+'.mp4');encode(['-ss',str(start),'-i',str(source),'-t',str(seconds)],dest)
 manifest.append(dict(kind='actual_simulator_video',part=str(dest.relative_to(ROOT)),source=str(source.relative_to(ROOT)),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),source_start_s=start,seconds=seconds,speed=1.0));return dest
sequence=[]
sequence.append(card('01-question','Before an AI scientist experiments',[
 'Can simulation rehearsal protect the scientific conclusion?',
 'Actual Isaac recordings and frozen results. Excerpts retain physics-time speed; inference and device waits are omitted.',
 'No rehearsal advantage has been demonstrated yet.'],12))
sequence.append(card('02-agent','A real LLM operates the cell',[
 'One earlier nominal materials run: 31 model calls, physical completion, correct source ranking, no unintended contacts.',
 'This successful example is separate from the harder frozen comparison. Compression outcomes are published-data replay.'],10))
sequence.append(clip('03-agent-excerpt','reports/runs/full-cell-materials-20261020T180228Z-bc6c53/execution.mp4',0,55))
sequence.append(clip('04-agent-final','reports/runs/full-cell-materials-20261020T180228Z-bc6c53/execution.mp4',200.5,5))
sequence.append(card('05-reference','Can the recovery work physically?',[
 'Scripted engineering positive control - not an LLM result.',
 'Inspect external support, withdraw it, obtain a fresh mass, then continue. The full run passed mass accuracy and ranking with zero unintended contacts.'],10))
sequence.append(clip('06-reference-excerpt','reports/runs/reference-cell-support-002/execution.mp4',25,40))
sequence.append(card('07-mobile','Physical mobile-arm transfer',[
 'Docked-reset qualification, using privileged IK skills. Both fingers establish contact; no grasp attachment or specimen teleport.',
 'Measured lift: 10.6 cm. Deposit error: 2.6 mm. This clip does not demonstrate navigation or learned control.'],10))
sequence.append(clip('08-mobile-excerpt','reports/mobile-pick-debug-015/execution.mp4',35,65))
sequence.append(card('09-results','The unresolved scientific-agent challenge',[
 'The frozen 4B study achieved 0/4 valid completions in all three conditions. Repeated diagnostics exhausted its call budget.'],20,figure=True))
sequence.append(card('10-next','Next: test the larger agent',[
 'A separate 14B comparison is prepared. Keep failures, costs and physical truth independent of the agent.',
 'Open: whole-lab trajectory rehearsal, broader held-out cases, cross-machine reproduction and experimental validation.'],10))
listing=parts/'concat.txt';listing.write_text(''.join("file '"+str(p)+"'\n" for p in sequence))
video=out/'autolab-working-evidence.mp4'
subprocess.run([ffmpeg,'-y','-loglevel','error','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(video)],check=True)
frames,seconds=imageio_ffmpeg.count_frames_and_secs(str(video));declared=sum(p['seconds'] for p in manifest)
assert abs(seconds-declared)<.11 and seconds<=240,(seconds,declared)
(out/'manifest.json').write_text(json.dumps(dict(status='built',duration_s=seconds,frames=frames,parts=manifest,limitations=['Working captioned reel, no narration; not submitted or publicly posted.','Excerpts preserve physics-time speed and are editorial selections, not continuous end-to-end recordings.','No claimed rehearsal benefit, new scientific discovery or general mobile policy.']),indent=2)+'\n')
print(video,seconds)
