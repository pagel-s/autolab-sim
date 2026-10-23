import hashlib,json,tempfile,unittest
from pathlib import Path
from labenv import program_observer
from labenv.native_program_observer import backend

ROOT=Path(__file__).resolve().parents[1]


class NativeProgramObserverTests(unittest.TestCase):
    def test_native_catalog_extension_does_not_mutate_the_old_live_backend(self):
        name='native-quantized-program-campaign-001';extended=backend(str(ROOT))
        self.assertIsNone(program_observer.RUN.fullmatch(name));self.assertIsNotNone(extended.RUN.fullmatch(name))
        for bad in ('../'+name,name+'/../x',name+'?' ,'native-quantized-program-campaign-'+'a'*80):self.assertIsNone(extended.RUN.fullmatch(bad))

    def test_pending_phase_is_explicit_projection_and_never_a_report_mutation(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);name='native-quantized-program-campaign-001';folder=root/'reports'/name;folder.mkdir(parents=True)
            path=folder/'campaign.json';raw=json.dumps(dict(status='planning',phases=[],frozen_input_sha256={})).encode();path.write_bytes(raw)
            _,record,_=backend(str(ROOT)).run_record(root,name)
            self.assertEqual(record['data']['phases'][0]['status'],'not_requested');self.assertEqual(record['data']['phases'][0]['name'],'final-execution')
            self.assertEqual(path.read_bytes(),raw);self.assertEqual(record['sha256'],hashlib.sha256(raw).hexdigest())

    def test_existing_selected_phase_is_never_replaced_by_a_placeholder(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);name='native-quantized-program-campaign-001';folder=root/'reports'/name;folder.mkdir(parents=True);phases=[dict(name='rehearsal-000',status='executing')]
            (folder/'campaign.json').write_text(json.dumps(dict(status='physical_execution',phases=phases)))
            _,record,_=backend(str(ROOT)).run_record(root,name);self.assertEqual(record['data']['phases'],phases)


if __name__=='__main__':unittest.main()
