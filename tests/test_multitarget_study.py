from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from run_multitarget_study import build_cases, target_groups


def test_multitarget_design_uses_disjoint_prefixes_and_non_smoke_targets():
    cases = build_cases()
    groups = target_groups(cases)
    descriptors = [case.descriptor() for case in cases]
    prefixes = [descriptor.prefix_digest for descriptor in descriptors]

    assert len(cases) == 25
    assert len(set(prefixes)) == 25
    assert cases[0].test_id == 'mt.000'
    assert set(groups) == {'truncated', 'swap_kv', 'swap_layers'}
    assert all(len(targets) == 8 for targets in groups.values())
    assert all(cases[0] not in targets for targets in groups.values())
    assert len({case.test_id for targets in groups.values() for case in targets}) == 24
    assert sum(case.protocol == 'first-token-boundary' for case in cases) == 3


def test_multitarget_cases_are_reproducible():
    assert build_cases() == build_cases()
