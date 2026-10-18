import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from recorded_materials import RecordedCompression


class ReplayTests(unittest.TestCase):
    def fixture(self, directory, curve):
        path = Path(directory) / 'data.zip'
        with ZipFile(path, 'w') as z:
            z.writestr('parameterspace.csv',
                       'n,theta,r,t,toughness,mass,printerid,campaignid ,category\n'
                       '8,75,2,0.7,5.7,2.496,5,1,2\n')
            z.writestr('RawData_1/n8_theta75_r2_t0.7.csv', curve)
        return path

    def test_units_identity_and_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.fixture(directory, 'Raw Data\nTime,Displacement,Force\n(s),(mm),(kN)\n0,200,0\n1,201,0.5\n')
            replay = RecordedCompression(path)
            self.assertEqual(replay.curve[-1], (1., .201, 500.))
            self.assertAlmostEqual(replay.mass_kg, .002496)
            result = replay.result('sample-A', 'job-2')
            self.assertEqual(result['sample_id'], 'sample-A')
            self.assertEqual(result['job_id'], 'job-2')
            self.assertEqual(result['provenance'], 'recorded_data')
            self.assertEqual(len(result['curve_sha256']), 64)
            with self.assertRaises(ValueError):
                RecordedCompression(path, campaign=2)

    def test_bad_units_and_nonfinite_measurements_rejected(self):
        for curve in ('Raw Data\nTime,Displacement,Force\n(s),(m),(N)\n0,1,2\n',
                      'Raw Data\nTime,Displacement,Force\n(s),(mm),(kN)\n0,nan,2\n',
                      'Raw Data\nTime,Displacement,Force\n(s),(mm),(kN)\n1,200,0\n0,201,1\n'):
            with self.subTest(curve=curve), tempfile.TemporaryDirectory() as directory:
                with self.assertRaises(ValueError):
                    RecordedCompression(self.fixture(directory, curve))


if __name__ == '__main__':
    unittest.main()
