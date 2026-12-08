"""Dependency-free regression tests; supplied verdicts are synthetic fixtures."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from stateabi.canonical import canonical_bytes, digest
from stateabi.research_tools import coverage, explain, select_shadow, evaluate_shadow, measure_shadow
from stateabi.reproduce import Recipe, load_bundle, write_bundle, reduce_recipe, main
from stateabi.scalar_reference import full, metrics, norm, linear

D = 'sha256:' + '1' * 64


def recipe(**changes):
    return Recipe(**{'version': 'synthetic-recipe.v1', 'seed': 42, 'prefix': (1, 3, 5),
        'continuation': (2, 4), 'protocol': 'continuation', 'fault': 'value_shift',
        'tolerance': '0.0001', 'kl_limit': '0.0000001', 'clean_repeats': 2, **changes})


class DiagnosticsTests(unittest.TestCase):
    def test_observed_not_inferred_and_private(self):
        report = {'reason': 'E_NUMERIC', 'first_failing_step': 2, 'prefix': [1, 2],
                  'message': 'private prompt', 'import_proven': True,
                  'metrics': {'max_centered_error': 0.1, 'raw_logits': [42]}}
        before = json.dumps(report)
        view = explain(report)
        self.assertEqual(view['observed']['first_failing_step'], 2)
        self.assertEqual(view['suspected_causes'], [])
        self.assertFalse(view['root_cause_established'])
        self.assertNotIn('private', json.dumps(view))
        self.assertNotIn('raw_logits', json.dumps(view))
        self.assertEqual(json.dumps(report), before)

    def test_no_false_step_or_nonfinite_fact(self):
        self.assertEqual(explain({'first_failing_step': True, 'metrics': {'kl': float('nan')}})['observed'], {})
        self.assertEqual(explain({'reason': 'untrusted text'})['reason'], 'E_EVIDENCE')

    def test_coverage_clusters_and_holes(self):
        scope = dict.fromkeys(('model_revision', 'source_fingerprint_id', 'destination_fingerprint_id',
                               'dtype', 'policy_id', 'harness_digest'), D)
        scope['dtype'] = 'float32'
        row = dict(test_id='one', prefix_digest=D, prefix_length=8, steps=2,
                   protocol='continuation', fault='valid', verdict='qualified')
        view = coverage(scope, [row, {**row, 'test_id': 'two', 'fault': 'swap_kv'}],
                        required_ids=['one', 'two', 'three'], unresolved=['independent engines'])
        self.assertEqual(view['distinct_prefix_clusters'], 1)
        self.assertEqual(view['missing_test_ids'], ['three'])
        self.assertFalse(view['independent_trial_count_established'])
        with self.assertRaises(ValueError):
            coverage(scope, [row, row], required_ids=['one'], unresolved=[])
        with self.assertRaises(ValueError):
            coverage(scope, [{**row, 'protocol': 'first-token-boundary'}], required_ids=['one'], unresolved=[])
        with self.assertRaises(ValueError):
            coverage({}, [], required_ids=['one'], unresolved=[])
        with self.assertRaises(ValueError):
            coverage(scope, [{**row, 'prefix_digest': 'raw prompt'}], required_ids=['one'], unresolved=[])


class SelectorTests(unittest.TestCase):
    def setUp(self):
        self.old = dict(schema='1', policy='1', harness='1', runtime='1', render='1')
        self.new = {**self.old, 'render': '2'}
        self.catalog = {'numeric': ['runtime'], 'render': ['render'], 'smoke': ['runtime']}

    def plan(self, **changes):
        params = dict(mandatory=['smoke'], prior_valid=list(self.catalog), shared=['runtime'])
        params.update(changes)
        return select_shadow(self.old, self.new, self.catalog, **params)

    def test_report_only_selection_and_mandatory(self):
        self.assertEqual(self.plan()['selected'], ['render', 'smoke'])

    def test_unknown_and_shared_select_all(self):
        for field in ('runtime', 'schema', 'policy', 'harness', 'unobserved'):
            with self.subTest(field=field):
                self.new = {**self.old, field: 'new'}
                self.assertTrue(self.plan()['full_retest'])
                self.assertEqual(set(self.plan()['selected']), set(self.catalog))

    def test_missing_coverage_and_wildcard(self):
        self.catalog['numeric'] = []
        self.assertTrue(self.plan()['full_retest'])
        self.catalog['numeric'] = ['*']
        self.assertIn('numeric', self.plan()['selected'])

    def test_stale_prior_selected_even_unchanged(self):
        self.new = dict(self.old)
        self.assertEqual(self.plan(prior_valid=['render'])['selected'], ['numeric', 'smoke'])

    def test_missed_rejection_and_inconclusive_count(self):
        for verdict in ('rejected', 'inconclusive'):
            result = evaluate_shadow(self.plan(), lambda name: verdict if name == 'numeric' else 'qualified')
            self.assertEqual(result['missed_nonpasses'], ['numeric'])
            self.assertEqual(len(result['full']), 3)
            self.assertFalse(result['qualification_authority'])

    def test_invalid_or_tampered_plan_refused(self):
        plan = self.plan()
        plan['selected'] = []
        with self.assertRaises(ValueError): evaluate_shadow(plan, lambda _: 'qualified')
        plan['plan_id'] = digest({k: v for k, v in plan.items() if k != 'plan_id'})
        with self.assertRaises(ValueError): evaluate_shadow(plan, lambda _: 'qualified')

    def test_disagreement_and_no_invented_savings(self):
        counts = {}
        def run(name):
            counts[name] = counts.get(name, 0) + 1
            return 'rejected' if counts[name] > 1 else 'qualified'
        result = measure_shadow(self.old, self.new, self.catalog, run,
            mandatory=['smoke'], prior_valid=list(self.catalog), shared=['runtime'])
        self.assertEqual(result['disagreements'], ['render', 'smoke'])
        self.assertTrue(result['selection_overhead_included'])
        self.assertGreaterEqual(result['selection_wall_ns'], 0)
        self.assertEqual(result['total_delta_ns'], result['full_wall_ns'] - result['selected_total_wall_ns'])
        self.assertFalse(result['savings_claim_established'])

    def test_exceptions_never_become_passes(self):
        def broken(_): raise RuntimeError('measurement failed')
        with self.assertRaises(RuntimeError): evaluate_shadow(self.plan(), broken)
        with self.assertRaises(ValueError): evaluate_shadow(self.plan(), lambda _: 'pass')


class ReproducerTests(unittest.TestCase):
    def setUp(self):
        storage = Path('.check-runs/refinement-unit')
        storage.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=storage)
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / 'bundle'
        self.result = {'verdict': 'rejected', 'reason': 'E_NUMERIC'}

    def save(self, **kwargs):
        return write_bundle(self.path, recipe(), self.result, D, D, **{'synthetic': True, **kwargs})

    def test_roundtrip_and_no_overwrite(self):
        self.save()
        self.assertEqual(Recipe(**load_bundle(self.path)['recipe']), recipe())
        with self.assertRaises(FileExistsError): self.save()
        self.assertFalse(load_bundle(self.path)['qualification_authority'])

    def test_explicit_synthetic_required(self):
        with self.assertRaises(ValueError): self.save(synthetic=False)
        self.assertFalse(self.path.exists())

    def test_incomplete_and_tampered_refused(self):
        self.save()
        raw = self.path / 'recipe.json'
        raw.write_bytes(raw.read_bytes() + b' ')
        with self.assertRaises(ValueError): load_bundle(self.path)
        (self.path / 'COMPLETE').unlink()
        with self.assertRaises(ValueError): load_bundle(self.path)

    def test_extra_and_duplicate_fields_refused(self):
        self.save()
        body = load_bundle(self.path)
        for raw in (canonical_bytes({**body, 'execute': 'bad'}), b'{"x":1,"x":2}'):
            (self.path / 'recipe.json').write_bytes(raw)
            (self.path / 'COMPLETE').write_text(hashlib.sha256(raw).hexdigest(), encoding='ascii')
            with self.assertRaises(ValueError): load_bundle(self.path)

    def test_recipe_limits_strict(self):
        for changes in ({'seed': True}, {'prefix': [False]}, {'prefix': []}, {'continuation': [64]},
                        {'tolerance': 'nan'}, {'kl_limit': '1e-999'}, {'clean_repeats': 1},
                        {'fault': 'shell'}, {'protocol': 'first-token-boundary'}, {'version': 'v2'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError): recipe(**changes)

    def test_owned_inputs(self):
        tokens = [1, 2]
        r = recipe(prefix=tokens)
        tokens.append(3)
        self.assertEqual(r.prefix, (1, 2))

    def test_reducer_preserves_failure_and_original(self):
        original = recipe()
        attempted = []
        def oracle(r):
            attempted.append(r)
            return self.result if 3 in r.prefix else {'verdict': 'qualified', 'reason': 'OK'}
        reduced, trace = reduce_recipe(original, oracle)
        self.assertEqual(reduced.prefix, (3,))
        self.assertEqual(len(reduced.continuation), 1)
        self.assertEqual(original, recipe())
        self.assertEqual(len(attempted), len(trace))
        self.assertTrue(all(r.fault == original.fault and r.tolerance == original.tolerance for r in attempted))

    def test_reducer_budget_and_exception(self):
        reduced, trace = reduce_recipe(recipe(), lambda _: self.result, max_evaluations=1)
        self.assertEqual(reduced, recipe())
        self.assertEqual(len(trace), 1)
        with self.assertRaises(ValueError):
            reduce_recipe(recipe(), lambda _: {'verdict': 'inconclusive', 'reason': 'E_IO'})
        def broken(_): raise OSError('failed prefill')
        with self.assertRaises(OSError): reduce_recipe(recipe(), broken)

    def test_replay_rejects_changed_lock_before_native_import(self):
        self.save()
        lock = self.path.parent / 'lock.txt'
        lock.write_text('different')
        with self.assertRaises(SystemExit) as error:
            main(['replay', '--bundle', str(self.path), '--lock', str(lock)])
        self.assertEqual(error.exception.code, 2)


class ScalarTests(unittest.TestCase):
    def test_linear_normalization_known_answer(self):
        self.assertEqual(linear([2, 3], [[4, 5]], [6]), [29])
        self.assertEqual(norm([7, 7], [2, 3], [1, -1]), [1, -1])

    def test_metric_known_answers_and_offset_invariance(self):
        self.assertEqual(metrics([1, 2], [11, 12]),
            dict(max_raw_error=10, max_centered_error=0, kl=0, top1_equal=True))
        result = metrics([0, 0], [0, 2])
        self.assertAlmostEqual(result['kl'], 0.4337808304830272)
        self.assertEqual(result['max_centered_error'], 1)
        self.assertFalse(result['top1_equal'])

    def test_metric_nonfinite_and_shape(self):
        for values in ([], [1], [float('nan'), 0], [float('inf'), 1], [1e308, -1e308]):
            with self.assertRaises(ValueError): metrics([0, 0], values)

    def test_scalar_zero_model_known_output(self):
        weights = {'tokens.weight': [[0.0] * 32 for _ in range(64)],
                   'positions.weight': [[0.0] * 32 for _ in range(272)]}
        for name in ('output.0', 'blocks.0.norm', 'blocks.1.norm', 'blocks.0.ff.0', 'blocks.1.ff.0'):
            weights[name + '.weight'] = [1.0] * 32
            weights[name + '.bias'] = [0.0] * 32
        for name, ins, outs in [('output.1', 32, 64)] + [
                (f'blocks.{layer}.{name}', ins, outs) for layer in range(2)
                for name, ins, outs in [('qkv', 32, 96), ('proj', 32, 32), ('ff.1', 32, 64), ('ff.3', 64, 32)]]:
            weights[name + '.weight'] = [[0.0] * ins for _ in range(outs)]
            weights[name + '.bias'] = [0.0] * outs
        weights['output.1.bias'] = list(range(64))
        self.assertEqual(full(weights, [1, 2, 3]), [list(range(64))] * 3)
        with self.assertRaises(ValueError): full(weights, [True])


if __name__ == '__main__':
    unittest.main()
