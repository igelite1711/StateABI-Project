"""Declared synthetic records test the experimental rules, not model accuracy."""
from copy import deepcopy
import unittest

from stateabi.canonical import canonical_bytes, digest
from stateabi.selection import CRITICAL, catalog, compare_full, observation, plan_selection, snapshot
from stateabi.selection_protocol import (SCENARIOS, STUDY_VERSION, expected_outcomes,
    holdout_setup, make_design, validate_design, validate_setup)
from stateabi.selection_study import measure_trial, research_gate, summarize

STAMP = '2026-12-07T00:00:00Z'


def comparison_fixture():
    old = snapshot({**{k: digest(k) for k in CRITICAL}, 'payload': digest('one')})
    cat = catalog({t: {'definition_id': digest(t), 'dependencies': ['payload'], 'mandatory': t == 'smoke'}
                   for t in ('smoke', 'numeric')}, review_id=digest('synthetic test only'))
    def records(run, verdicts):
        return [observation(cat, old, t, run_id=run, executed_at_utc=STAMP,
                            verdict=v, result_id=digest({'verdict': v})) for t, v in verdicts.items()]
    # Missing original smoke observation forces its fresh execution even when
    # values are unchanged. The numerical observation can still be inherited.
    prior = records('prior', {'numeric': 'qualified'})
    plan = plan_selection(old, old, cat, prior)
    return old, cat, prior, plan, records


def timing_fixture():
    # Intentionally fabricated times; no result from this helper is benchmark evidence.
    trial = {'timings': {'full': {'wall_ns': 100, 'cpu_ns': 80},
                         'selected': {'wall_ns': 40, 'cpu_ns': 20}},
             'comparison': {'missed_nonpasses': [], 'disagreements': [], 'shadow_gate_met': True,
                 'full_rejections': ['bad'], 'caught_rejections': ['bad'],
                 'dependency_coverage_complete': True}}
    clean = summarize([deepcopy(trial) for _ in range(5)])
    clean['expected_oracle_outcomes_met'] = True
    families = {name: deepcopy(clean) for name in SCENARIOS['holdout']}
    setup = {'branches': {b: {'wall_ns': 0, 'cpu_ns': 0} for b in ('full', 'selected')},
             'review_cost_known': True}
    return families, setup


def setup_fixture(design):
    def cost(n): return {'wall_ns': n, 'cpu_ns': n}
    return {'version': STUDY_VERSION, 'design_id': digest(design),
            'common_startup': cost(10), 'review_wall_ns': {},
            'splits': {s: {'common_fixtures': cost(20), 'selected_baseline': cost(300),
                'scenarios': {f: cost(1) for f in SCENARIOS[s]}} for s in SCENARIOS}}


class StrictComparisonTests(unittest.TestCase):
    def test_matching_inconclusive_is_a_failure_even_with_equal_outcomes(self):
        old, cat, prior, plan, records = comparison_fixture()
        actual = compare_full(plan, old, old, cat, prior, records('selected', {'smoke': 'inconclusive'}),
            records('full', {'smoke': 'inconclusive', 'numeric': 'qualified'}),
            selected_run_id='selected', full_run_id='full')
        self.assertTrue(actual['outcomes_agree'])
        self.assertEqual(actual['unclear_tests'], ['smoke'])
        self.assertFalse(actual['shadow_gate_met'])

    def test_inconclusive_is_not_detection_of_a_full_retest_rejection(self):
        old, cat, prior, plan, records = comparison_fixture()
        actual = compare_full(plan, old, old, cat, prior, records('selected', {'smoke': 'inconclusive'}),
            records('full', {'smoke': 'rejected', 'numeric': 'rejected'}),
            selected_run_id='selected', full_run_id='full')
        self.assertEqual(actual['full_rejections'], ['numeric', 'smoke'])
        self.assertEqual(actual['caught_rejections'], [])
        self.assertEqual(actual['missed_rejections'], ['numeric', 'smoke'])
        self.assertEqual(actual['missed_nonpasses'], ['numeric', 'smoke'])
        self.assertFalse(actual['shadow_gate_met'])

    def test_missing_result_is_unclear_and_missing_rejection_is_missed(self):
        old, cat, prior, plan, records = comparison_fixture()
        actual = compare_full(plan, old, old, cat, prior, [], records('full', {'smoke': 'rejected'}),
            selected_run_id='selected', full_run_id='full')
        self.assertEqual(actual['unclear_tests'], ['numeric', 'smoke'])
        self.assertEqual(actual['missed_rejections'], ['smoke'])
        self.assertFalse(actual['shadow_gate_met'])

    def test_false_rejection_is_reported_and_fails_agreement(self):
        old, cat, prior, plan, records = comparison_fixture()
        actual = compare_full(plan, old, old, cat, prior, records('selected', {'smoke': 'rejected'}),
            records('full', {t: 'qualified' for t in cat['tests']}),
            selected_run_id='selected', full_run_id='full')
        self.assertEqual(actual['false_rejections'], ['smoke'])
        self.assertFalse(actual['shadow_gate_met'])

    def test_measured_persistence_is_required_to_complete_both_arms(self):
        old, cat, prior, _, _ = comparison_fixture()
        saved = {}
        def persist(branch, payload): saved[branch] = deepcopy(payload)
        trial = measure_trial(old, old, cat, prior, lambda _: {'verdict': 'qualified'},
                              lambda: old, persist=persist)
        self.assertEqual(saved['selected']['bundle'], trial['comparison']['bundle'])
        self.assertEqual(saved['full']['observations'], trial['comparison']['full_observations'])
        def broken(branch, payload): raise OSError('disk write failed')
        with self.assertRaisesRegex(OSError, 'disk write failed'):
            measure_trial(old, old, cat, prior, lambda _: {'verdict': 'qualified'}, lambda: old, persist=broken)


class FrozenProtocolTests(unittest.TestCase):
    def test_interventions_not_only_prefixes_are_reserved(self):
        dev, hold = SCENARIOS['development'], SCENARIOS['holdout']
        self.assertFalse(set(dev) & set(hold))
        self.assertFalse({s['action'] for s in dev.values()} & {s['action'] for s in hold.values()})
        self.assertIn('observer_omission', hold)
        design = make_design()
        self.assertEqual(design, validate_design(design))
        self.assertIn('not independently blinded', design['holdout_claim'])

    def test_outcome_driven_change_or_legacy_design_is_not_accepted(self):
        for mutate in (lambda d: d.update(version='selection-reference-study.v1'),
                       lambda d: d.update(warmups=True),
                       lambda d: d['scenarios']['holdout'].pop('observer_omission'),
                       lambda d: d.update(centered_limit='0.1'),
                       lambda d: d.update(holdout_seed=1)):
            changed = make_design()
            mutate(changed)
            with self.assertRaises(ValueError): validate_design(changed)

    def test_expected_unclear_control_is_explicit(self):
        expected = expected_outcomes('holdout', 'thread_change', ['holdout.000', 'holdout.001', 'render'])
        self.assertEqual(expected, {'holdout.000': 'inconclusive', 'holdout.001': 'inconclusive', 'render': 'qualified'})

    def test_no_shared_mutable_design_and_invalid_counts(self):
        first = make_design()
        first['scenarios']['holdout'].clear()
        self.assertTrue(make_design()['scenarios']['holdout'])
        for n in (True, 1, 129):
            with self.assertRaises(ValueError): make_design(holdout_count=n)


class SetupAccountingTests(unittest.TestCase):
    def test_apparent_incremental_savings_become_net_loss_after_setup(self):
        families, setup = timing_fixture()
        self.assertTrue(research_gate(families, setup)['h2_supported_in_study'])
        setup['branches']['selected']['wall_ns'] = 1000
        actual = research_gate(families, setup)
        self.assertFalse(actual['h2_supported_in_study'])
        # Seven changes per campaign; five timing repetitions are not 35
        # deployment changes sharing one initialization.
        self.assertEqual(actual['cold_campaign_wall_ns']['full'], [700] * 5)
        self.assertEqual(actual['cold_campaign_wall_ns']['selected'], [1280] * 5)
        self.assertEqual(actual['wall_delta_ns'], -2900)

    def test_shared_setup_and_warmups_charged_both_baseline_selected_only(self):
        design = make_design()
        setup = setup_fixture(design)
        warmups = {f: {b: {'wall_ns': 2, 'cpu_ns': 1} for b in ('full', 'selected')}
                   for f in SCENARIOS['holdout']}
        charged = holdout_setup(setup, design, warmups)
        self.assertEqual(charged['branches']['full'], {'wall_ns': 51, 'cpu_ns': 44})
        self.assertEqual(charged['branches']['selected'], {'wall_ns': 351, 'cpu_ns': 344})
        self.assertFalse(charged['review_cost_known'])
        setup['review_wall_ns'] = {'full': 5, 'selected': 10}
        charged = holdout_setup(setup, design, warmups)
        self.assertEqual(charged['branches']['full']['wall_ns'], 56)
        self.assertEqual(charged['branches']['selected']['wall_ns'], 361)
        self.assertTrue(charged['review_cost_known'])

    def test_missing_review_cost_or_setup_cannot_support_savings_claim(self):
        families, setup = timing_fixture()
        self.assertFalse(research_gate(families)['h2_supported_in_study'])
        setup['review_cost_known'] = False
        self.assertFalse(research_gate(families, setup)['h2_supported_in_study'])

    def test_intentional_observer_miss_cannot_be_excluded_from_final_decision(self):
        families, setup = timing_fixture()
        families['observer_omission']['missed_rejections'] = 1
        self.assertFalse(research_gate(families, setup)['h2_supported_in_study'])
        del families['observer_omission']
        self.assertFalse(research_gate(families, setup)['h2_supported_in_study'])

    def test_expected_control_label_cannot_turn_unclear_into_success(self):
        families, setup = timing_fixture()
        families['thread_change']['unclear_tests'] = 1
        self.assertTrue(families['thread_change']['expected_oracle_outcomes_met'])
        self.assertFalse(research_gate(families, setup)['h2_supported_in_study'])

    def test_absent_rejections_and_unexpected_controls_are_not_evidence(self):
        families, setup = timing_fixture()
        for v in families.values():
            v['full_rejections'] = v['caught_rejections'] = 0
        self.assertFalse(research_gate(families, setup)['h2_supported_in_study'])
        families, setup = timing_fixture()
        families['kv_swap']['expected_oracle_outcomes_met'] = False
        self.assertFalse(research_gate(families, setup)['h2_supported_in_study'])

    def test_average_savings_with_one_slower_repetition_is_not_robust_success(self):
        families, setup = timing_fixture()
        changed = families['kv_swap']
        changed['paired_costs'][0]['selected']['wall_ns'] += 500
        changed['cost']['selected']['wall_ns']['total'] += 500
        actual = research_gate(families, setup)
        self.assertGreater(actual['wall_reduction_basis_points'], 3000)
        self.assertFalse(actual['faster_in_every_repetition'])
        self.assertFalse(actual['h2_supported_in_study'])

    def test_timing_tamper_and_invalid_setup_are_rejected(self):
        families, setup = timing_fixture()
        families['kv_swap']['cost']['full']['wall_ns']['total'] += 1
        with self.assertRaises(ValueError): research_gate(families, setup)
        design = make_design()
        setup = setup_fixture(design)
        setup['common_startup']['wall_ns'] = -1
        with self.assertRaises(ValueError): validate_setup(setup, design)
        setup = setup_fixture(design)
        setup['review_wall_ns'] = {'selected': 0}
        with self.assertRaises(ValueError): validate_setup(setup, design)


if __name__ == '__main__':
    unittest.main()
