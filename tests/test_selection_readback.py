"""Pure-record v2 campaign fixtures. No model/GPU/benchmark evidence is produced."""
from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import unittest

from stateabi.canonical import canonical_bytes, digest
from stateabi.selection import CRITICAL, catalog, observation, snapshot
from stateabi.selection_protocol import (SCENARIOS, STUDY_VERSION, expected_outcomes,
    holdout_setup, make_design)
from stateabi.selection_study import load_campaign, measure_trial, research_gate, summarize


def campaign_fixture():
    design = make_design(2, 2)
    files, summaries, warmups = {'design.json': design, 'producer.json': {'fixture_only': True}}, {}, {}
    zero = {'wall_ns': 0, 'cpu_ns': 0}
    setup = {'version': STUDY_VERSION, 'design_id': digest(design), 'common_startup': zero,
             'review_wall_ns': {}, 'splits': {}}
    for split in SCENARIOS:
        descriptors = [{'test_id': f'{split}.{i:03d}', 'prefix_digest': digest(f'{split}.prefix.{i}'),
            'prefix_length': 1, 'continuation_digest': digest('fixture tail'), 'steps': 4,
            'protocol': 'continuation'} for i in range(2)]
        tests = {d['test_id']: {'definition_id': digest({'probe': 'reference.study.probe.v1', 'case': d}),
                 'dependencies': ['input.' + d['test_id']], 'mandatory': i == 0}
                 for i, d in enumerate(descriptors)}
        tests['render'] = {'definition_id': digest('render fixture'), 'dependencies': ['render'], 'mandatory': False}
        cat = catalog(tests, review_id=digest('fixture-only review'))
        old = snapshot({**{k: digest(k) for k in CRITICAL}, 'render': digest('compact'),
                        **{'input.' + d['test_id']: digest(d) for d in descriptors}})
        results = {t: {'verdict': 'qualified', 'fixture_only': True} for t in sorted(tests)}
        prior = [observation(cat, old, t, run_id=split + '.baseline', executed_at_utc='2026-12-07T00:00:00Z',
                            verdict='qualified', result_id=digest(r)) for t, r in results.items()]
        files[f'{split}/baseline.json'] = {'snapshot': old, 'catalog': cat, 'prior': prior, 'results': results,
                                         'policy': {'fixture_only': True}, 'case_descriptors': descriptors}
        target = descriptors[-1]['test_id']
        summaries[split] = {}
        setup['splits'][split] = {'common_fixtures': zero, 'selected_baseline': zero,
                                  'scenarios': {f: zero for f in SCENARIOS[split]}}
        for family, spec in SCENARIOS[split].items():
            action = spec['action']
            values = dict(old['values'])
            if action == 'render': values['render'] = digest('pretty')
            if action == 'threads': values['execution'] = digest('threads fixture')
            if action == 'unknown': values['unknown'] = digest('unknown fixture')
            if action in ('value_shift', 'roundtrip', 'swap_kv', 'swap_layers', 'truncated'):
                values['input.' + target] = digest(family)
            new = snapshot(values)
            active = deepcopy(prior)
            if action == 'invalid_prior': active[-1]['result_id'] = digest('corrupt prior seal')
            files[f'{split}/{family}.context.json'] = {'snapshot': new, 'prior': active}
            expected = expected_outcomes(split, family, tests)
            trials = []
            for i in range(6):
                def persist(branch, payload): files[f'{split}/{family}.{i}.{branch}.json'] = payload
                trial = measure_trial(old, new, cat, active,
                    lambda t: {'verdict': expected[t], 'fixture_only': True}, lambda: new,
                    order='full-first' if i % 2 == 0 else 'selected-first',
                    persist=persist, peak_memory=lambda: 123)
                trial.update(warmup=i == 0, expected_oracle_outcomes_met=True)
                files[f'{split}/{family}.{i}.json'] = trial
                if i: trials.append(trial)
                elif split == 'holdout':
                    warmups[family] = {b: {k: trial['timings'][b][k] for k in zero} for b in ('full', 'selected')}
            summary = summarize(trials)
            summary['expected_oracle_outcomes_met'] = True
            summaries[split][family] = summary
    reservation = {'version': STUDY_VERSION, 'design_id': digest(design), 'harness_digest': digest('harness'),
        'case_descriptors': files['holdout/baseline.json']['case_descriptors'],
        'scenarios': SCENARIOS['holdout'], 'review_wall_ns': {}}
    files['holdout-reservation.json'] = reservation
    files['freeze.json'] = {'design_id': digest(design), 'harness_digest': digest('harness'),
        'development_summary_id': digest(summaries['development']), 'holdout_cases_id': digest(reservation['case_descriptors']),
        'reservation_id': digest(reservation), 'review_wall_ns': {},
        'limits': [design['centered_limit'], design['kl_limit']]}
    files['setup.json'] = setup
    files['result.json'] = {'version': STUDY_VERSION, 'design_id': digest(design), 'summaries': summaries,
        'experimental_controls_met': True, 'h2': research_gate(summaries['holdout'], holdout_setup(setup, design, warmups)),
        'native_default_design_completed': False, 'qualification_authority': False,
        'scope': 'tiny reference; trusted batch measurements, not T07 evidence'}
    return files


class ReadbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = campaign_fixture()

    def write_and_read(self, files, missing=None):
        storage = Path(__file__).resolve().parents[1] / '.check-runs/t10-unit'
        storage.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=storage) as path:
            root = Path(path)
            hashes = {}
            for name, value in files.items():
                if name == missing: continue
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                raw = canonical_bytes(value)
                target.write_bytes(raw)
                hashes[name] = hashlib.sha256(raw).hexdigest()
            (root / 'COMPLETE.json').write_bytes(canonical_bytes({'version': STUDY_VERSION, 'files': hashes}))
            return load_campaign(root)

    def test_complete_record_fixture_recomputes_negative_result(self):
        actual = self.write_and_read(self.fixture)
        self.assertEqual(actual, self.fixture['result.json'])
        self.assertTrue(actual['experimental_controls_met'])
        self.assertFalse(actual['h2']['h2_supported_in_study'])
        self.assertEqual(actual['h2']['missed_rejection_observations'], 5)
        self.assertEqual(actual['h2']['unclear_observations'], 10)

    def test_rehashed_success_or_setup_rewrite_is_rejected(self):
        for name, mutate in (
            ('result.json', lambda d: d['h2'].update(h2_supported_in_study=True)),
            ('setup.json', lambda d: d['common_startup'].update(wall_ns=1000)),
            ('setup.json', lambda d: d.update(review_wall_ns={'full': 0, 'selected': 0})),
        ):
            with self.subTest(name=name):
                files = deepcopy(self.fixture)
                mutate(files[name])
                with self.assertRaises(ValueError): self.write_and_read(files)

    def test_rehashed_heldout_intervention_change_is_rejected(self):
        files = deepcopy(self.fixture)
        files['holdout-reservation.json']['scenarios']['observer_omission']['expected'] = 'qualified'
        with self.assertRaises(ValueError): self.write_and_read(files)

    def test_missing_or_rehashed_branch_output_is_rejected(self):
        with self.assertRaises(ValueError): self.write_and_read(self.fixture, missing='holdout/kv_swap.1.full.json')
        files = deepcopy(self.fixture)
        files['holdout/kv_swap.1.full.json']['results']['holdout.001']['verdict'] = 'qualified'
        with self.assertRaises(ValueError): self.write_and_read(files)

    def test_matching_inconclusive_gate_cannot_be_rehashed_to_success(self):
        files = deepcopy(self.fixture)
        files['holdout/thread_change.1.json']['comparison']['shadow_gate_met'] = True
        with self.assertRaises(ValueError): self.write_and_read(files)


if __name__ == '__main__':
    unittest.main()
