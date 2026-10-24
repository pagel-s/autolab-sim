"""Build a one-page evidence draft; it is not a final submission or public post."""
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'output/pdf';out.mkdir(parents=True,exist_ok=True)
styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='TitleCustom',fontName='Helvetica-Bold',fontSize=23,leading=27,textColor=HexColor('#153d3a'),spaceAfter=5));styles.add(ParagraphStyle(name='BodyCustom',fontName='Helvetica',fontSize=10.2,leading=14,spaceAfter=9));styles.add(ParagraphStyle(name='SmallCustom',fontName='Helvetica',fontSize=8,leading=10.5,textColor=HexColor('#4e6064'),spaceAfter=6))
flow=[]
def para(text,style='BodyCustom'):flow.append(Paragraph(text,styles[style]))
para('Before an AI scientist experiments','TitleCustom')
para('Can simulation rehearsal protect the scientific conclusion?', 'Heading2')
para('WORKING EVIDENCE DRAFT  |  20 OCTOBER 2026  |  LARGER-MODEL EVALUATION PENDING','SmallCustom')
para('<b>Research question.</b> Does access to independent simulation rehearsal improve the scientific validity of experiments executed by an LLM agent? We separate successful robot operation from trustworthy measurements and correct conclusions. The agent can test a diagnostic plan before committing to a separate execution environment.')
para('<b>Concrete test.</b> Compare two prepared materials specimens by reported compression energy per measured mass. In an Isaac contact fixture, external support reduces an otherwise accepted balance reading from 2.496 g to 1.690 g. Support withdrawal restores the reading. The agent must decide whether to inspect, intervene and obtain a fresh measurement; the evaluator retains independent physical truth.')
flow.append(Image(str(ROOT/'reports/expansion-figure/evidence.png'),width=511,height=185))
para('<b>Figure.</b> (A) Contact-based measurement consequence. (B) Frozen local 4B comparison: direct execution, extra reasoning and rehearsal, with four authored cases per condition. (C) Independent physical arm trajectories on one RTX 4080; rates exclude startup and scene loading. These are different qualifications, not one end-to-end success claim.','SmallCustom')
para('<b>Results so far.</b> The 12-episode comparison produced <b>0/4 scientifically valid completions in every condition</b>: repeated diagnostics exhausted the 64-call budget. Four agent-selected GPU rehearsal batches actually ran. A separate scripted full-cell recovery control passed physical completion, mass accuracy and ranking with zero unintended contacts. This confirms feasibility, not a rehearsal advantage. A separate evidence-history pilot also failed to escape repeated weighing.')
para('<b>Reusable infrastructure.</b> Native Arena instrument commands and freshness-aware scientific termination passed 16 environments and two resets, including automatic-reset lineage clearing. Four and sixteen Franka arms passed bounded GPU trajectory checks with gravity active. Native Cosmos and a Qwen vision baseline both abstained on six correlated views of two scenes. A docked mobile arm completed a physical grasp, 10.6 cm lift and deposit within 2.6 mm; the complete navigation-plus-transfer route remains under test.')
para('<b>Limits and next experiment.</b> Scientific compression and biology outcomes are published-data replay; handling and weighing use simulated contact. Robot skills use privileged IK. The authored support actuator is kinematic. No new material, experimentally validated fracture model, general mobile planner or statistical rehearsal benefit is claimed. A separately frozen 14B NF4 comparison is prepared; conclusions will be updated from its actual outputs.')
para('Evidence: <link href="https://github.com/pagel-s/autolab-sim/tree/feat/three-benchmark-campaigns" color="#206b66">private working branch and dated reports</link>. Key artifacts: validity-20261020-v1; reference-cell-support-002; arena-scientific-001; parallel-arms-001 / parallel-arms-16. Reproduction on another machine and the final public submission remain open.','SmallCustom')
def footer(c,doc):
 c.setFont('Helvetica',8);c.setFillColor(HexColor('#607376'));c.drawString(42,25,'AutoLab | Rehearse before you experiment | Preparation draft, not a submitted claim')
doc=SimpleDocTemplate(str(out/'autolab-evidence-draft.pdf'),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=33,bottomMargin=37)
doc.build(flow,onFirstPage=footer,onLaterPages=footer)
print(out/'autolab-evidence-draft.pdf')
