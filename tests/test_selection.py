"""T10 contract/provenance tests. Verdict callbacks here are declared fixtures."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from stateabi.canonical import canonical_bytes, digest
from stateabi.selection import (CRITICAL, VERSION, assemble, catalog, compare_full, main,
    observation, plan_selection, snapshot, validate_catalog, validate_observation, validate_snapshot, json_schema)
from stateabi.selection_study import load_campaign, measure_trial, research_gate, summarize
from stateabi.selection_protocol import SCENARIOS

STAMP = '2026-12-07T00:00:00Z'


class SelectionTests(unittest.TestCase):
    def setUp(self):
        values = {k: digest(k) for k in CRITICAL}
        values.update(render=digest('compact'), payload=digest('payload-1'))
        self.old = snapshot(values)
        self.new = snapshot({**values, 'render': digest('pretty')})
        self.cat = catalog({
            'numeric': {'definition_id': digest('n'), 'dependencies': ['payload'], 'mandatory': False},
            'smoke': {'definition_id': digest('s'), 'dependencies': ['payload'], 'mandatory': True},
            'render': {'definition_id': digest('r'), 'dependencies': ['render'], 'mandatory': False},
        }, review_id=digest('reviewed fixture contract'))
        self.prior = self.records(self.old, 'original', list(self.cat['tests']))

    def records(self, snap, run, ids, verdicts=None):
        return [observation(self.cat, snap, t, run_id=run, executed_at_utc=STAMP,
            verdict=(verdicts or {}).get(t, 'qualified'), result_id=digest({'fixture': t})) for t in ids]

    def plan(self):
        return plan_selection(self.old, self.new, self.cat, self.prior)

    def test_selected_and_inherited_original_provenance(self):
        before = canonical_bytes(self.prior)
        plan = self.plan()
        self.assertEqual(plan['selected'], ['render', 'smoke'])
        bundle = assemble(plan, self.old, self.new, self.cat, self.prior,
            self.records(self.new, 'candidate', plan['selected']), run_id='candidate')
        original = next(r for r in self.prior if r['test_id'] == 'numeric')
        self.assertEqual(bundle['inherited'], [{'test_id': 'numeric', 'original': original}])
        self.assertEqual(bundle['inherited'][0]['original']['run_id'], 'original')
        self.assertEqual(canonical_bytes(self.prior), before)
        self.assertEqual(bundle['missing_tests'], [])
        self.assertFalse(bundle['qualification_authority'])

    def test_every_critical_change_selects_all(self):
        for name in CRITICAL:
            with self.subTest(name=name):
                self.new = snapshot({**self.old['values'], name: digest('changed')})
                self.assertEqual(set(self.plan()['selected']), set(self.cat['tests']))
                self.assertEqual(self.plan()['inherited'], {})

    def test_direction_not_transitive(self):
        for name in ('source', 'destination'):
            with self.subTest(name=name):
                self.new = snapshot({**self.old['values'], name: digest('third environment')})
                self.assertFalse(self.plan()['inherited'])

    def test_unknown_missing_and_empty_coverage_force_all(self):
        values = dict(self.old['values'])
        for changed in ({**values, 'unknown': digest('x')}, {k: v for k, v in values.items() if k != 'runtime'}):
            self.new = snapshot(changed)
            self.assertFalse(self.plan()['coverage_complete'])
            self.assertEqual(set(self.plan()['selected']), set(self.cat['tests']))
        tests = deepcopy(self.cat['tests'])
        tests['numeric']['dependencies'] = []
        self.cat = catalog(tests, review_id=digest('empty coverage review'))
        self.assertFalse(self.plan()['coverage_complete'])

    def test_unknown_scope_can_only_match_oracle_via_fresh_full_fallback(self):
        self.new = snapshot({**self.old['values'], 'unknown': digest('unknown')})
        plan = self.plan()
        result = compare_full(plan, self.old, self.new, self.cat, self.prior,
            self.records(self.new, 'selected', plan['selected']),
            self.records(self.new, 'full', list(self.cat['tests'])),
            selected_run_id='selected', full_run_id='full')
        self.assertTrue(result['full_fallback_verified'])
        self.assertFalse(result['shadow_gate_met'])
        self.assertTrue(result['outcomes_agree'])
        self.assertFalse(result['dependency_coverage_complete'])
        self.assertFalse(result['qualification_authority'])
        self.assertEqual(result['bundle']['inherited'], [])

    def test_wildcard_reruns_when_any_field_changes(self):
        tests = deepcopy(self.cat['tests'])
        tests['numeric']['dependencies'] = ['*']
        self.cat = catalog(tests, review_id=digest('wildcard review'))
        self.prior = self.records(self.old, 'original', list(self.cat['tests']))
        self.assertIn('numeric', self.plan()['selected'])

    def test_bad_prior_forces_full_not_forged_inheritance(self):
        for defect in ('seal', 'run', 'origin', 'snapshot', 'dependency', 'definition'):
            with self.subTest(defect=defect):
                original = self.records(self.old, 'original', list(self.cat['tests']))
                self.prior = deepcopy(original)
                row = self.prior[0]
                if defect == 'seal': row['result_id'] = digest('tampered')
                if defect == 'run': row['run_id'] = ''
                if defect == 'origin': row['origin'] = 'inherited'
                if defect == 'snapshot': row['snapshot_id'] = self.new['snapshot_id']
                if defect == 'dependency': row['dependency_values']['payload'] = digest('wrong')
                if defect == 'definition': row['definition_id'] = digest('other test')
                if defect != 'seal':
                    row['observation_id'] = digest({k: v for k, v in row.items() if k != 'observation_id'})
                plan = self.plan()
                self.assertEqual(set(plan['selected']), set(self.cat['tests']))
                self.assertTrue(plan['invalid_prior_indices'])
                bundle = assemble(plan, self.old, self.new, self.cat, self.prior,
                    self.records(self.new, 'candidate', plan['selected']), run_id='candidate')
                self.assertEqual(bundle['inherited'], [])

    def test_duplicate_prior_is_rerun(self):
        self.prior.append(deepcopy(self.prior[0]))
        self.assertIn(self.prior[0]['test_id'], self.plan()['selected'])
        self.assertEqual(self.plan()['duplicate_prior_tests'], [self.prior[0]['test_id']])

    def test_missing_and_failed_prior_are_not_inherited(self):
        self.new = self.old
        for verdict in ('rejected', 'inconclusive'):
            self.prior = self.records(self.old, 'original', ['numeric'], {'numeric': verdict})
            self.assertEqual(set(self.plan()['selected']), set(self.cat['tests']))

    def test_catalog_change_invalidates_prior(self):
        tests = deepcopy(self.cat['tests'])
        tests['numeric']['definition_id'] = digest('new definition')
        self.cat = catalog(tests, review_id=digest('new review'))
        self.assertEqual(set(self.plan()['selected']), set(self.cat['tests']))

    def test_false_approval_exposed_by_full_oracle(self):
        plan = self.plan()
        comparison = compare_full(plan, self.old, self.new, self.cat, self.prior,
            self.records(self.new, 'selected', plan['selected']),
            self.records(self.new, 'full', list(self.cat['tests']), {'numeric': 'rejected'}),
            selected_run_id='selected', full_run_id='full')
        self.assertEqual(comparison['missed_nonpasses'], ['numeric'])
        self.assertEqual(comparison['disagreements'], ['numeric'])
        self.assertFalse(comparison['shadow_gate_met'])

    def test_inconclusive_oracle_also_counts_as_missed(self):
        plan = self.plan()
        comparison = compare_full(plan, self.old, self.new, self.cat, self.prior,
            self.records(self.new, 'selected', plan['selected']),
            self.records(self.new, 'full', list(self.cat['tests']), {'numeric': 'inconclusive'}),
            selected_run_id='selected', full_run_id='full')
        self.assertEqual(comparison['missed_nonpasses'], ['numeric'])

    def test_empty_partial_and_wrong_run_never_pass(self):
        plan = self.plan()
        comparison = compare_full(plan, self.old, self.new, self.cat, self.prior, [], [],
                                  selected_run_id='selected', full_run_id='full')
        self.assertFalse(comparison['shadow_gate_met'])
        self.assertEqual(len(comparison['missing_oracle_tests']), 3)
        for run in ('original', 'other'):
            with self.assertRaises(ValueError):
                assemble(plan, self.old, self.new, self.cat, self.prior,
                    self.records(self.new, run, plan['selected']), run_id='candidate')
        with self.assertRaises(ValueError):
            compare_full(plan, self.old, self.new, self.cat, self.prior, [], [],
                         selected_run_id='same', full_run_id='same')

    def test_no_relabeling_even_when_everything_inherited(self):
        plan = plan_selection(self.old, self.old, self.cat, self.prior)
        self.assertEqual(plan['selected'], [])
        with self.assertRaises(ValueError):
            assemble(plan, self.old, self.old, self.cat, self.prior, [], run_id='original')

    def test_tampered_plan_and_duplicate_fresh_refused(self):
        plan = self.plan()
        wrong = deepcopy(plan)
        wrong['selected'] = []
        wrong['plan_id'] = digest({k: v for k, v in wrong.items() if k != 'plan_id'})
        with self.assertRaises(ValueError):
            assemble(wrong, self.old, self.new, self.cat, self.prior, [], run_id='candidate')
        fresh = self.records(self.new, 'candidate', plan['selected'])
        with self.assertRaises(ValueError):
            assemble(plan, self.old, self.new, self.cat, self.prior, fresh + fresh[:1], run_id='candidate')

    def test_strict_versions_types_and_owned_inputs(self):
        values = dict(self.old['values'])
        snap = snapshot(values)
        values['policy'] = digest('new')
        self.assertNotEqual(snap['values']['policy'], values['policy'])
        for value in ('0.2', True):
            broken = deepcopy(self.old)
            broken['version'] = value
            broken['snapshot_id'] = digest({k: v for k, v in broken.items() if k != 'snapshot_id'})
            with self.assertRaises(ValueError): validate_snapshot(broken)
        with self.assertRaises(ValueError): snapshot({'runtime': 'not measured'})
        tests = deepcopy(self.cat['tests'])
        tests['numeric']['mandatory'] = 1
        with self.assertRaises(ValueError): catalog(tests, review_id=digest('r'))
        with self.assertRaises(ValueError): validate_catalog({**self.cat, 'extra': 'not allowed'})

    def test_measured_trial_freezes_before_callbacks_and_alternates(self):
        for order in ('full-first', 'selected-first'):
            calls = []
            def execute(test_id):
                calls.append(test_id)
                return {'verdict': 'qualified', 'fixture': test_id}
            result = measure_trial(self.old, self.new, self.cat, self.prior, execute,
                                   lambda: self.new, order=order, peak_memory=lambda: 123)
            self.assertTrue(result['comparison']['shadow_gate_met'])
            self.assertEqual(len(calls), 5)
            self.assertEqual(result['timings']['full']['process_lifetime_peak_bytes'], 123)
            self.assertGreaterEqual(result['timings']['selected']['wall_ns'], result['planning_wall_ns'])

    def test_identity_drift_or_callback_exception_aborts(self):
        snapshots = iter([self.new, self.old])
        with self.assertRaises(ValueError):
            measure_trial(self.old, self.new, self.cat, self.prior,
                lambda _: {'verdict': 'qualified'}, lambda: next(snapshots))
        def failed(_): raise OSError('fixture read failed')
        with self.assertRaises(OSError):
            measure_trial(self.old, self.new, self.cat, self.prior, failed, lambda: self.new)

    def test_summary_retains_negative_savings(self):
        trial = {'timings': {'full': {'wall_ns': 10, 'cpu_ns': 5},
                             'selected': {'wall_ns': 12, 'cpu_ns': 8}},
                 'comparison': {'missed_nonpasses': ['numeric'], 'disagreements': ['numeric'],
                                'shadow_gate_met': False}}
        summary = summarize([deepcopy(trial) for _ in range(5)])
        self.assertEqual(summary['wall_delta_ns'], -10)
        self.assertEqual(summary['wall_reduction_basis_points'], -2000)
        self.assertEqual(summary['missed_nonpasses'], 5)
        with self.assertRaises(ValueError): summarize([trial] * 4)

    def test_report_only_savings_cannot_establish_h2(self):
        self.assertFalse(research_gate({'render_option': {}})['h2_supported_in_study'])
        self.assertFalse(research_gate({'payload_fault': {}})['h2_supported_in_study'])

    def test_h2_threshold_and_failure_gates(self):
        trial = {'timings': {'full': {'wall_ns': 100, 'cpu_ns': 100},
                             'selected': {'wall_ns': 70, 'cpu_ns': 70}},
                 'comparison': {'missed_nonpasses': [], 'disagreements': [], 'shadow_gate_met': True,
                     'full_rejections': ['numeric'], 'caught_rejections': ['numeric'],
                     'dependency_coverage_complete': True}}
        clean = summarize([deepcopy(trial) for _ in range(5)])
        clean['expected_oracle_outcomes_met'] = True
        families = {name: deepcopy(clean) for name in SCENARIOS['holdout']}
        setup = {'branches': {b: {'wall_ns': 0, 'cpu_ns': 0} for b in ('full', 'selected')},
                 'review_cost_known': True}
        self.assertTrue(research_gate(families, setup)['h2_supported_in_study'])
        for field in ('missed_nonpasses', 'disagreements', 'incomplete_or_unknown_trials',
                      'missed_rejections', 'unclear_tests', 'unresolved_dependency_trials'):
            changed = deepcopy(families)
            changed['kv_swap'][field] = 1
            self.assertFalse(research_gate(changed, setup)['h2_supported_in_study'])
        setup['branches']['selected']['wall_ns'] = 1
        self.assertFalse(research_gate(families, setup)['h2_supported_in_study'])

    def test_schema_determinism_and_unknown_fields(self):
        schema = json_schema()
        self.assertEqual(canonical_bytes(schema), canonical_bytes(json_schema()))
        self.assertEqual(set(schema['$defs']), {'snapshot', 'catalog', 'observation', 'plan'})
        for definition in schema['$defs'].values():
            self.assertFalse(definition['additionalProperties'])
            self.assertEqual(set(definition['required']), set(definition['properties']))

    def test_seeded_scope_changes_never_inherit_affected_values(self):
        import random
        rng = random.Random(194)
        fields = sorted(self.old['values'])
        for _ in range(100):
            selected_fields = rng.sample(fields, rng.randrange(len(fields) + 1))
            self.new = snapshot({**self.old['values'], **{f: digest('changed ' + f) for f in selected_fields}})
            plan = self.plan()
            for test_id in plan['inherited']:
                original = next(o for o in self.prior if o['test_id'] == test_id)
                self.assertTrue(all(self.new['values'][k] == v for k, v in original['dependency_values'].items()))
            if selected_fields:
                self.assertIn('smoke', plan['selected'])

    def test_incomplete_campaign_is_not_readable(self):
        storage = Path(__file__).resolve().parents[1] / '.check-runs/t10-unit'
        storage.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=storage) as directory:
            with self.assertRaises(FileNotFoundError): load_campaign(directory)

    def test_cli_roundtrip_overwrite_duplicate_key_and_unknown_field(self):
        storage = Path(__file__).resolve().parents[1] / '.check-runs/t10-unit'
        storage.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=storage) as directory:
            request, out = Path(directory) / 'request.json', Path(directory) / 'plan.json'
            data = {'version': VERSION, 'old': self.old, 'new': self.new, 'catalog': self.cat, 'prior': self.prior}
            request.write_bytes(canonical_bytes(data))
            args = ['--allow-unmeasured-research', '--request', str(request), '--out', str(out)]
            self.assertEqual(main(args), 0)
            self.assertEqual(json.loads(out.read_text()), self.plan())
            before = out.read_bytes()
            with self.assertRaises(SystemExit) as error: main(args)
            self.assertEqual(error.exception.code, 2)
            self.assertEqual(out.read_bytes(), before)
            for raw in (b'{"version":"x","version":"y"}', canonical_bytes({**data, 'unknown': True})):
                request.write_bytes(raw)
                with self.assertRaises(SystemExit): main(['--allow-unmeasured-research', '--request', str(request), '--out', str(out.parent / 'new.json')])
                self.assertFalse((out.parent / 'new.json').exists())


if __name__ == '__main__':
    unittest.main()
