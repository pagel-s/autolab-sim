from copy import deepcopy
from pathlib import Path
import unittest
from labenv.native_campaign_strict import admitted_budgets, budget_checks, compose

ROOT = Path(__file__).resolve().parents[1]


class NativeStrictCampaignTests(unittest.TestCase):
    def admitted(self):
        folder = ROOT/'reports/native-quantized-program-campaign-001/sources'
        return admitted_budgets((folder/'scripts/run_native_quantized_program_campaign.py').read_text(),
                                (folder/'labenv/program_rehearsal_agent.py').read_text(), ['python', 'campaign.py', '--output', 'out'])

    def test_budgets_are_reconstructed_from_actual_captured_admission(self):
        expected = self.admitted()
        self.assertEqual(expected, dict(max_decisions=12, max_rehearsals=2, max_proposals=3))
        campaign = dict(max_decisions=12)
        proposal = dict(selected=dict(tool='revise_program'), calls=[{}, {}, {}])
        agent = dict(**expected, decisions=[proposal]*3+[{}]*9, rehearsals=[{}]*2)
        self.assertTrue(all(c['passed'] for c in budget_checks(expected, campaign, agent)))
        for key in expected:
            bad = dict(agent, **{key: expected[key]+1})
            self.assertFalse(all(c['passed'] for c in budget_checks(expected, campaign, bad)))
        # A fourth refused request is allowed by the complete unmasked menu;
        # only an actual third generation call would overspend proposal credit.
        refused = dict(selected=dict(tool='revise_program'), calls=[{}, {}])
        agent['decisions'][-1] = refused
        self.assertTrue(all(c['passed'] for c in budget_checks(expected, campaign, agent)))
        agent['decisions'][-1] = proposal
        self.assertFalse(all(c['passed'] for c in budget_checks(expected, campaign, agent)))

    def test_failure_of_any_component_masks_every_top_level_qualification(self):
        base = dict(status='passed', execution_integrity_passed=True, scientific_success_qualified=True,
                    fresh_rehearsals_qualified=True, final_transfer_qualified=True)
        token = dict(status='passed', token_text_integrity_passed=True)
        self.assertTrue(compose(base, token, [dict(name='budgets', passed=True)])['scientific_success_qualified'])
        for kind in ('campaign', 'tokens', 'budgets'):
            b, t, checks = deepcopy(base), deepcopy(token), [dict(name='budgets', passed=True)]
            if kind == 'campaign': b['execution_integrity_passed'] = False
            elif kind == 'tokens': t['token_text_integrity_passed'] = False
            else: checks[0]['passed'] = False
            result = compose(b, t, checks)
            self.assertFalse(any(v for k, v in result.items() if k.endswith(('_qualified', '_verified', '_passed', '_established')) and type(v) is bool))
            self.assertEqual(result['status'], 'not_qualified')


if __name__ == '__main__':
    unittest.main()
