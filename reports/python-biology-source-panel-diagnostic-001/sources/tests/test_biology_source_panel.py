"""Actual raw/control-panel lineage and optical rereads are distinct from repeats."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from labenv.biology_source_panel import SourcePanel,role_recipes
from labenv.biology_acquisition import RawAcquisition,RecordedReaderSequence,independent_units
from labenv.biology_repeats import SimulatedRepeatPlate

ROOT=Path(__file__).resolve().parents[1];CACHE=ROOT/'.cache/active_learning_cell_free'


class BiologySourcePanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config=json.loads((ROOT/'configs/biology.matched-panels.json').read_text());c=cls.config
        cls.roles=role_recipes((CACHE/c['role_source']['member']).read_bytes(),c['role_source'])

    def panel(self,cohort=0,comparison=False):
        c=self.config['cohorts'][cohort];spec=c['comparisons'][0]if comparison else c['conditioning']
        p=SourcePanel((CACHE/spec['member']).read_bytes(),spec,lysate=c['lysate'],roles=self.roles)
        raw=self.config['acquisitions'][spec['source_plate']]
        return p,RawAcquisition((CACHE/raw['member']).read_bytes(),raw)

    def test_controls_follow_exact_recipe_across_different_well_letters(self):
        source,_=self.panel();target,_=self.panel(comparison=True)
        a=next(r for r in source.formulations if r['role']=='background');b=next(r for r in target.formulations if r['role']=='background')
        self.assertEqual(a['candidate_wells'],['A6','A12','A18']);self.assertEqual(b['candidate_wells'],['C6','C12','C18'])
        self.assertEqual(a['composition'],b['composition']);self.assertEqual(len(source.formulations),13)
        self.assertEqual(sum('exclusion'in r for r in source.rows),102)

    def test_all_selected_endpoint_groups_bind_the_original_fifth_raw_acquisition(self):
        for cohort in self.config['cohorts']:
            for spec in [cohort['conditioning'],*cohort['comparisons']]:
                p=SourcePanel((CACHE/spec['member']).read_bytes(),spec,lysate=cohort['lysate'],roles=self.roles)
                a=self.config['acquisitions'][spec['source_plate']];raw=RawAcquisition((CACHE/a['member']).read_bytes(),a)
                self.assertEqual(len(raw.bind_endpoint(p)['groups']),13)

    def test_each_new_job_is_another_technical_scan_and_same_job_is_cached(self):
        p,a=self.panel();reader=RecordedReaderSequence(p,a)
        first=reader.result('plate','job-1');again=reader.result('plate','job-1');self.assertEqual(first,again)
        scans=[first,*[reader.result('plate',f'job-{i}')for i in range(2,6)]]
        self.assertNotEqual(scans[0]['groups'][0]['observations'][0]['fluorescence_au'],scans[-1]['groups'][0]['observations'][0]['fluorescence_au'])
        units=independent_units(scans+[again]);self.assertEqual(units['distinct_reaction_wells'],39)
        self.assertEqual(units['technical_observations'],195);self.assertEqual(units['ordered_source_readouts'],5)
        self.assertEqual(units['new_preparations_generated'],0);self.assertIsNone(units['independent_lysate_batches'])
        with self.assertRaisesRegex(ValueError,'exhausted'):reader.result('plate','job-6')
        with self.assertRaisesRegex(ValueError,'another sample'):reader.result('another-plate','job-1')

    def test_panel_views_on_one_source_plate_do_not_become_independent_plates(self):
        reads=[]
        for i in range(3):
            p,a=self.panel(i,True);reads.append(RecordedReaderSequence(p,a).result('panel-'+str(i),'read'))
        units=independent_units(reads);self.assertEqual(units['source_acquisition_records'],1)
        self.assertEqual(units['ordered_source_readouts'],1);self.assertEqual(units['distinct_reaction_wells'],117)

    def test_source_checksum_lysate_and_control_recipe_substitution_are_rejected(self):
        c=self.config['cohorts'][0];spec=c['conditioning'];raw=(CACHE/spec['member']).read_bytes()
        with self.assertRaisesRegex(ValueError,'checksum'):SourcePanel(raw+b' ',spec,lysate='AB',roles=self.roles)
        with self.assertRaisesRegex(ValueError,'Lysate identity'):SourcePanel(raw,spec,lysate='PS',roles=self.roles)
        roles=deepcopy(self.roles);roles['reference']=tuple('999'for _ in roles['reference'])
        with self.assertRaisesRegex(ValueError,'exactly one'):SourcePanel(raw,spec,lysate='AB',roles=roles)

    def test_changed_raw_or_reaction_ancestry_is_rejected(self):
        p,a=self.panel();reader=RecordedReaderSequence(p,a);row=reader.result('plate','read');other=deepcopy(row)
        other['groups'][0]['observations'][0]['reaction_id']='invented-new-reaction'
        with self.assertRaisesRegex(ValueError,'Reaction identity'):independent_units([other])
        other=deepcopy(row);other['groups'][0]['observations'][0]['fluorescence_au']+=1
        with self.assertRaisesRegex(ValueError,'Conflicting'):independent_units([row,other])
        other=deepcopy(row);other['groups'][0]['observations'][0]['fluorescence_au']=float('nan')
        with self.assertRaisesRegex(ValueError,'finite value'):independent_units([other])
        changed=deepcopy(a);well=p.formulations[0]['candidate_wells'][0];changed.wells[well][-1]['fluorescence_au']+=1
        with self.assertRaisesRegex(ValueError,'fifth raw'):changed.bind_endpoint(p)

    def test_source_panel_works_with_existing_fresh_preparation_sampler(self):
        panel,_=self.panel();a=SimulatedRepeatPlate(panel,preparation_id='fresh-a',seed=17);b=SimulatedRepeatPlate(panel,preparation_id='fresh-b',seed=17)
        first=a.result('plate','read-1');reread=a.result('plate','read-2')
        self.assertEqual(first['formulations'],reread['formulations']);self.assertNotEqual(first['sha256'],b.result('plate','read')['sha256'])
        self.assertEqual(first['provenance'],'simulated_repeat');self.assertEqual(first['parent_source']['sha256'],panel.raw_sha256)


if __name__=='__main__':unittest.main()
