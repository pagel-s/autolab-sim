"""Recorded LLM command selection for the qualified mobile cell.

The model chooses public waypoints and transfer skills. It receives odometry and
controller feedback, not hidden future collision outcomes. The controller still
uses privileged IK; this is not a learned navigation or manipulation policy.
"""
import json
from pathlib import Path
from datetime import datetime,timezone
from .remote_model import RemoteTextModel
from .run_events import publish_progress

ROOT=Path(__file__).resolve().parents[1]

class MobileAgent:
    def __init__(self,endpoint,model,revision,output,video,observe,max_calls=16,scientific=False):
        self.model=RemoteTextModel(endpoint,model);self.output=Path(output).resolve()
        self.video=video;self.observe=observe;self.max_calls=max_calls
        self.calls=[];self.trace=[];self.pending=None;self.scientific=scientific
        self.report=dict(status='running',started_at_utc=datetime.now(timezone.utc).isoformat(),remote_model=model,remote_model_revision=revision,
          spec=dict(final_execution='live_isaac_mobile_agent',split='development_mobile_commands',domain='mobile_transport',constrained_choices=True,public_affordance_mask=True,affordance_scope='Transfer-stage mask; every published waypoint remains selectable during navigation',model_call_cap=max_calls),
          limitations=['Authored differential-drive cell and waypoint set, not general room navigation.','Odometry is exact simulator pose; transfer skills use privileged IK.','Agent chooses commands; mechanics, contact checks and scoring are independent.','Transport task only: no scientific measurement or discovery score.'],episodes=[])
        source=self.output/'source';source.mkdir(exist_ok=True)
        for path in (Path(__file__),ROOT/'labenv/remote_model.py'):(source/path.name).write_bytes(path.read_bytes())
        if scientific:
            self.report['spec']['domain']='mobile_elastic_assay'
            self.report['limitations'][-1]='Contact weighing and an authored event-level axial elastic solver; no deformable robot contact or material discovery.'
        self.save()

    def save(self):
        self.report['episodes']=[dict(condition='llm_mobile_skills',fixture='mobile_manipulator',initial_state='origin_reset',calls=self.calls,trace=self.trace,
          score=dict(operational_success=self.report['status']=='completed',scientifically_valid=(bool(self.report.get('qualification',{}).get('scientific_process',{}).get('scientifically_valid')) and self.report['status']=='completed') if self.scientific and self.report['status']!='running' else None),video=str((self.output/'execution.mp4').relative_to(ROOT)))]
        temp=self.output/'results.tmp';temp.write_text(json.dumps(self.report,indent=2)+'\n');temp.replace(self.output/'results.json')

    def choose(self,options):
        if self.pending is not None:raise RuntimeError('Previous command has no feedback')
        while True:
            if len(self.calls)>=self.max_calls:raise RuntimeError('Mobile agent exhausted its call budget')
            choices=[*options,dict(action='inspect'),dict(action='stop')]
            observation=self.observe()
            messages=[dict(role='system',content=(
              'Deliver the specimen from the workstation to its target tray. Choose one JSON object {"choice": i}. '+
              ('After delivery, complete contact weighing, a valid small-strain elastic test and accept the result. Do not accept a rejected or out-of-domain assay. ' if self.scientific else '')+
              'You control waypoint navigation and physical transfer skills. Navigation turns toward the chosen point then drives toward it; it does not plan around obstacles. '
              'Docking includes support deployment and a small arm settling check. '
              'Use the public footprint, bench geometry and approach locations when choosing a safe route. Docking aligns yaw to zero. '
              'An inspect action returns current odometry and controller state. Repeating it does not advance the task. '
              'Contact and tracking failures can terminate the episode. Do not assume a command succeeded without feedback.')),
              dict(role='user',content=json.dumps(dict(observation=observation,recent_commands=self.trace[-6:],remaining_calls=self.max_calls-len(self.calls),choices=[dict(choice=i,command=c) for i,c in enumerate(choices)])))]
            publish_progress(self.output,phase='model_inference',model_calls=len(self.calls),physics_steps=observation['physics_steps'])
            call=self.model.infer(messages,max_tokens=128,allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(choices))]);call['messages']=messages;self.calls.append(call)
            decoded=json.loads(call['text'])
            if not isinstance(decoded,dict) or set(decoded)!={'choice'}:raise ValueError('One numbered command required')
            index=decoded['choice']
            if type(index)is not int or not 0<=index<len(choices):raise ValueError('Invalid mobile command choice')
            command=choices[index];call['selected_choice']=index
            self.video.label='LLM command | '+json.dumps(command)
            self.pending=dict(action=command['action'],request=command,observation=observation,video_start_s=self.video.seconds)
            publish_progress(self.output,phase='executing_command',command=command,model_calls=len(self.calls),physics_steps=observation['physics_steps']);self.save()
            print('MOBILE_AGENT',len(self.calls),command,flush=True)
            if command['action']=='inspect':self.finish(dict(outcome='accepted',observation=self.observe()));continue
            if command['action']=='stop':self.finish(dict(outcome='stopped'));raise RuntimeError('Mobile agent chose to stop')
            return command

    def finish(self,feedback):
        if self.pending is None:raise RuntimeError('No pending mobile command')
        self.pending.update(feedback=feedback,video_end_s=self.video.seconds);self.trace.append(self.pending);self.pending=None
        self.save();publish_progress(self.output,phase='command_completed',feedback=feedback,model_calls=len(self.calls),physics_steps=self.observe()['physics_steps'])

    def close(self,qualification):
        if self.pending is not None:self.finish(dict(outcome='failed',error=qualification.get('error','Physical qualification incomplete')))
        self.report.update(status='completed' if qualification['status']=='passed' else 'failed',finished_at_utc=datetime.now(timezone.utc).isoformat(),qualification=qualification,video=qualification.get('video'))
        if qualification.get('error'):self.report['error']=qualification['error']
        self.save();publish_progress(self.output,phase=self.report['status'],model_calls=len(self.calls),physics_steps=self.observe()['physics_steps'])
