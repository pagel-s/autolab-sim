import unittest
from labenv.mpm_contact_capacity import summarize_arrays


class ContactCapacityAccountingTests(unittest.TestCase):
    def test_omitted_particle_is_not_automatically_a_lost_force(self):
        row=summarize_arrays([0,3,5],[0,1,2,3,4],[0,1,3,4],[0,0,0,1,1],[0,1,3,4],[0,-1,2,2],[-.001,1.,.002,-.002])
        self.assertEqual(row['omitted_particle_ids'],[2]);self.assertEqual(row['raster_candidates'],3)
        self.assertEqual(row['raster_nonpositive_distance_candidates'],2)
        self.assertEqual(row['worlds'][0]['omitted'],1);self.assertEqual(row['worlds'][1]['omitted'],0)

    def test_duplicate_missing_and_cross_identity_arrays_refused(self):
        for args in (
            ([0,3],[0,1,1],[0,1],[0,0,0],[0,1],[0,0],[0.,0.]),
            ([0,3],[0,1,2],[0,0],[0,0,0],[0,0],[0,0],[0.,0.]),
            ([0,3],[0,1,2],[0,1],[0,0,0],[0,2],[0,0],[0.,0.]),
            ([0,2],[0,1,2],[0,1],[0,0,0],[0,1],[0,0],[0.,0.]),
        ):
            with self.assertRaises(ValueError):summarize_arrays(*args)


if __name__=='__main__':unittest.main()
