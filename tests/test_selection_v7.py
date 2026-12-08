"""v7 identity-reuse design and campaign boundary are checked without running models."""
import json

import pytest

from stateabi.canonical import digest
from stateabi.selection_cold_v7 import load_campaign_v7
from stateabi.selection_protocol import (COLD_VERSION, V7_DESIGN, V7_VERSION,
    make_design, scenarios_for, validate_design)


def test_v7_is_a_frozen_v6_compatible_design_with_new_seeds():
    design = make_design(32, 64, 5, version=V7_VERSION)
    v6 = make_design(32, 64, 5, version=COLD_VERSION)
    assert design['version'] == V7_VERSION
    assert design['development_seed'] == 9113207
    assert design['holdout_seed'] == 10113207
    assert design['model_seed'] == v6['model_seed'] == 42
    assert design['lengths'] == v6['lengths']
    assert design['repetitions'] == v6['repetitions'] == 5
    assert design['sample_cost'] == v6['sample_cost']
    assert design['planning_charge'] == v6['planning_charge']
    assert digest(design) != digest(v6)
    assert validate_design(design) == design


def test_v7_keeps_the_frozen_scenarios_and_lengths():
    assert scenarios_for(V7_VERSION) == scenarios_for(COLD_VERSION)
    assert len(V7_DESIGN['lengths']) == 12
    assert max(V7_DESIGN['lengths']) == 256
    assert 1 not in V7_DESIGN['lengths']


def test_v7_mechanics_seeds_differ_from_v6():
    design = make_design(2, 2, 5, version=V7_VERSION, case_pool='mechanics')
    v6 = make_design(2, 2, 5, version=COLD_VERSION, case_pool='mechanics')
    assert (design['development_seed'], design['holdout_seed']) == (9413207, 10413207)
    assert (design['development_seed'], design['holdout_seed']) != (
        v6['development_seed'], v6['holdout_seed'])
    assert design['case_pool'] == 'mechanics'


def test_v7_rejects_an_invalid_case_scope():
    with pytest.raises(ValueError):
        make_design(3, 2, 5, version=V7_VERSION, case_pool='mechanics')
    with pytest.raises(ValueError):
        make_design(32, 64, 4, version=V7_VERSION)
    with pytest.raises(ValueError):
        validate_design({**V7_DESIGN, 'version': COLD_VERSION})


def test_v7_readback_rejects_a_v6_campaign_marker(tmp_path):
    (tmp_path / 'COMPLETE.json').write_text(json.dumps(
        {'version': COLD_VERSION, 'files': {}}), encoding='utf-8')
    with pytest.raises(ValueError, match='Unsupported cold campaign marker'):
        load_campaign_v7(tmp_path)
