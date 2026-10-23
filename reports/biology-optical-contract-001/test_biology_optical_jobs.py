"""Source scan state and ancestry survive actual public device-job boundaries."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from labenv import LabEnvironment,load_scenario
from labenv.biology_optical import optical_sources,public_optical_result
from labenv.biology_optical_audit import assess_reads
from labenv.isaac_backend import IsaacBackend
from labenv.measurement_tools import PublicMeasurementStore
from labenv.symbolic_backend import SymbolicBackend

ROOT=Path(__file__).resolve().parents[1]


class OpticalContractBackend(SymbolicBackend):
    def reset(self,*args):
        super().reset(*args);IsaacBackend.configure_sources(self,self.config)
    def result(self,sid,step,jid,device):
        if step in self.sample_sources[sid]:return self.sample_sources[sid][step].result(sid,jid)
        return super().result(sid,step,jid,device)


class BiologyOpticalJobTests(unittest.TestCase):
    def config(self):return load_scenario(ROOT/'configs/biology.optical.environment.json')

    def test_steps_share_finite_scanner_and_same_job_does_not_advance(self):
        sources=optical_sources(self.config()['providers']);a,b=sources['read_first'],sources['read_second']
        self.assertIs(a,b);one=a.result('plate','job-1');self.assertEqual(one,b.result('plate','job-1'))
        self.assertEqual(b.result('plate','job-2')['scan_index'],2)
        for i in range(3,6):a.result('plate','job-'+str(i))
        with self.assertRaisesRegex(ValueError,'exhausted'):b.result('plate','job-6')

    def test_public_ancestry_stable_across_jobs_without_source_paths_or_hashes(self):
        reader=optical_sources(self.config()['providers'])['read_first']
        raw=reader.result('plate','job-1');a=public_optical_result(raw);b=public_optical_result(reader.result('plate','job-2'))
        self.assertEqual(a['plate_record_id'],b['plate_record_id']);self.assertNotEqual(a['readout_id'],b['readout_id'])
        self.assertEqual([v['reaction_id']for g in a['groups']for v in g['observations']],
                         [v['reaction_id']for g in b['groups']for v in g['observations']])
        serialized=json.dumps(a);self.assertNotIn(raw['raw_acquisition_sha256'],serialized)
        for key in ('source_member','source_revision','endpoint_source_sha256','raw_acquisition_sha256','source_csv_line','source_text'):
            self.assertNotIn(key,serialized)
        self.assertEqual(a['new_preparations_generated'],0);self.assertIsNone(a['independent_lysate_batches'])
        store=PublicMeasurementStore();summary=store.capture(a);self.assertEqual(summary['groups']['rows'],13)
        page=store.read_page(summary['groups']['measurement_handle'],'groups',limit=2)
        self.assertEqual(page['rows'],a['groups'][:2]);self.assertEqual(page['next_offset'],2)

    def test_source_plate_views_share_record_identity(self):
        sources=optical_sources({'a':dict(kind='cell_free_optical',panel='AB-ORI-controls'),
                                 'b':dict(kind='cell_free_optical',panel='PS-ORI-controls')})
        a=public_optical_result(sources['a'].result('a','a'));b=public_optical_result(sources['b'].result('b','b'))
        self.assertEqual(a['plate_record_id'],b['plate_record_id']);self.assertEqual(a['readout_id'],b['readout_id'])
        self.assertNotEqual(a['groups'][0]['lysate'],b['groups'][0]['lysate'])

    def test_independent_reader_audit_reconstructs_sources_and_rejects_changed_ancestry(self):
        config=json.loads((ROOT/'configs/biology.matched-panels.json').read_text());cohort=config['cohorts'][0];spec=cohort['comparisons'][0]
        acquisition=config['acquisitions'][spec['source_plate']];base=ROOT/'.cache/active_learning_cell_free'
        reader=optical_sources(self.config()['providers'])['read_first'];raw=[reader.result('plate','job-'+str(i))for i in (1,2)]
        public=[p for r in raw for p in (public_optical_result(r),public_optical_result(r))]
        def assess(a,b):return assess_reads(a,b,sample='plate',lysate=cohort['lysate'],spec=spec,acquisition=acquisition,
            endpoint_bytes=(base/spec['member']).read_bytes(),raw_bytes=(base/acquisition['member']).read_bytes(),
            role_bytes=(base/config['role_source']['member']).read_bytes(),role_spec=config['role_source'])
        self.assertTrue(assess(raw,public)['passed']);self.assertEqual(assess(raw,public)['distinct_reaction_wells'],39)
        altered=deepcopy(raw);altered[0]['groups'][0]['observations'][0]['fluorescence_au']+=1
        self.assertFalse(assess(altered,public)['passed'])
        altered=deepcopy(public);altered[2]['groups'][0]['observations'][0]['reaction_id']='new-preparation'
        self.assertFalse(assess(raw,altered)['passed'])
        altered=deepcopy(raw);altered[1]['new_preparations_generated']=1
        self.assertFalse(assess(altered,public)['passed'])
        self.assertFalse(assess(raw,public[:2])['passed'])

    def test_sample_provider_override_controls_actual_kind_and_duration(self):
        config=self.config();config['samples'][0]['providers']={'read_first':dict(kind='cell_free_optical',panel='PS-ORI-controls',duration_s=7)}
        backend=IsaacBackend.__new__(IsaacBackend);backend.configure_sources(config)
        sid=config['samples'][0]['id'];backend.sample_prims={sid:None};backend.sample_contacts={sid:None}
        result=backend.result(sid,'read_first','job-a','reader')
        self.assertEqual(result['groups'][0]['lysate'],'PS');self.assertEqual(backend.duration('read_first'),7)
        self.assertNotEqual(backend.sample_sources[sid]['read_first'],backend.sample_sources[sid]['read_second'])

    def test_invalid_provider_fields_and_duration_are_rejected(self):
        for update in ({'panel':'missing'},{'member':'../../outside'},{'duration_s':float('nan')},{'duration_s':True},{'duration_s':-1}):
            with self.subTest(update=update):
                provider=dict(kind='cell_free_optical',panel='AB-ORI-controls');provider.update(update)
                with self.assertRaises(ValueError):optical_sources({'read':provider})

    def test_actual_job_api_rereads_do_not_create_preparations(self):
        env=LabEnvironment(self.config(),OpticalContractBackend());env.reset();obs=env.observe();h=obs['samples'][0]['handle']
        def act(**action):
            response=env.step(action)[-1];self.assertEqual(response['outcome'],'accepted',response);return response
        act(action='inspect',sample=h)
        reads=[]
        for step in obs['task']['steps']:
            if 'capability'in step:
                device=obs['task']['capability_bindings'][step['capability']][0]
                # Keep the plate loaded for the second acquisition.
                if step['id']!='read_second':
                    act(action='pick',sample=h);act(action='place',sample=h,destination=device)
                job=act(action='start_job',sample=h,step=step['id'],device=device)['job_id'];act(action='await_job',job=job)
                data=act(action='read_result',job=job)['result']
                if 'groups'in data:
                    self.assertEqual(data,act(action='read_result',job=job)['result']);reads.append(data)
            elif step.get('skill')=='place':
                act(action='pick',sample=h);act(action='place',sample=h,destination='output_rack')
        self.assertTrue(env.evaluator_report()['success']);self.assertEqual([r['scan_index']for r in reads],[1,2])
        self.assertEqual(len({r['plate_record_id']for r in reads}),1)
        self.assertEqual(len({v['reaction_id']for r in reads for g in r['groups']for v in g['observations']}),39)
        self.assertEqual(sum(len(g['observations'])for r in reads for g in r['groups']),78)
        self.assertTrue(all(v['quality']=='raw_reported'for r in reads for g in r['groups']for v in g['observations']))


if __name__=='__main__':unittest.main()
