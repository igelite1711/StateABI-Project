"""Frozen T10 protocols. No models and no outcome-driven selection."""
from .canonical import digest
from .selection import _own, _keys

STUDY_VERSION = 'selection-reference-study.v2'
# These are different intervention operators, not just different input prefixes.
# Existing T08 primitives are known; the reserved realizations are not a claim of
# independently blinded or previously unknown failure mechanisms.
SCENARIOS = {
    'development': {
        'unchanged': {'action': 'none', 'expected': 'qualified'},
        'render_option': {'action': 'render', 'expected': 'qualified'},
        'payload_fault': {'action': 'value_shift', 'expected': 'rejected'},
        'invalid_prior': {'action': 'invalid_prior', 'expected': 'qualified'},
    },
    'holdout': {
        'roundtrip_layout': {'action': 'roundtrip', 'expected': 'qualified'},
        'kv_swap': {'action': 'swap_kv', 'expected': 'rejected'},
        'layer_swap': {'action': 'swap_layers', 'expected': 'rejected'},
        'file_truncated': {'action': 'truncated', 'expected': 'rejected'},
        'thread_change': {'action': 'threads', 'expected': 'inconclusive'},
        'unknown_field': {'action': 'unknown', 'expected': 'qualified'},
        'observer_omission': {'action': 'hidden_swap_heads', 'expected': 'rejected'},
    },
}
DESIGN = {'version': STUDY_VERSION, 'model_seed': 42,
    'development_seed': 1013207, 'holdout_seed': 3013207,
    'development_count': 32, 'holdout_count': 64, 'repetitions': 5, 'warmups': 1,
    'lengths': [1, 8, 32, 64, 128, 256], 'continuation_length': 4,
    'boundary_every': 8, 'centered_limit': '0.0001', 'kl_limit': '0.0000001',
    'scenarios': SCENARIOS, 'target': 'last numerical case; never mandatory smoke',
    'mandatory': 'first numerical case', 'order': 'alternate full-first and selected-first',
    'inheritance': 'only original qualified observations with equal reviewed dependencies',
    'acceptance': 'any missed rejection, disagreement, unknown coverage or unclear result fails; no excluded holdout scenarios',
    'cost': 'paired whole holdout campaign per repetition; setup and warmups charged once per campaign, never amortized across timing repetitions',
    'holdout_claim': 'reserved interventions and inputs; known fault primitives, not independently blinded',
    'h2_minimum_aggregate_reduction_percent': 30}


GUARDED_VERSION = 'selection-reference-study.v3'
GUARDED_DESIGN = {**DESIGN, 'version': GUARDED_VERSION,
    'development_seed': 1313207, 'holdout_seed': 3313207,
    'input_guard': 'runner-owned byte witnesses; observer mismatch forces full retest and unknown coverage',
    'prefix_exclusions': 'all 32 development and 64 holdout v2 prefixes; also disjoint between new splits'}


COVERED_VERSION = 'selection-reference-study.v4'
COVERED_DESIGN = {**GUARDED_DESIGN, 'version': COVERED_VERSION,
    'development_seed': 2113207, 'holdout_seed': 4113207,
    'input_guard': 'audited reference dependency contract; covered report conflicts require fresh full retest; unknown dependencies remain unknown',
    'prefix_exclusions': 'all default v2/v3 prefixes; separate development/holdout and mechanics pools',
    'case_pool': 'native', 'maximum_cases_per_split': 64,
    'runtime_measurement': 'fresh installed bytes every scan; wheel RECORD membership; per-scan duplicate-file reuse only'}

RUNTIME_VERSION = 'selection-reference-study.v5'
RUNTIME_SCENARIOS = {**SCENARIOS, 'holdout': {**SCENARIOS['holdout'],
    'thread_change': {'action': 'threads', 'expected': 'qualified'},
    'thread_change_fault': {'action': 'threads_fault', 'expected': 'rejected'}}}
RUNTIME_DESIGN = {**COVERED_DESIGN, 'version': RUNTIME_VERSION,
    'development_seed': 5113207, 'holdout_seed': 7113207,
    'lengths': [1, 2, 8, 16, 32, 64, 128, 256, 2, 8, 32, 128],
    'scenarios': RUNTIME_SCENARIOS,
    'prefix_exclusions': 'default v2/v3/v4 native and v4 mechanics; separate v5 native/mechanics pools',
    'runtime_transition': 'fresh full directional reference CPU FP32 threads 1 to 2; all other identity fields fixed',
    'runtime_measurement': 'fresh bounded-buffer hashing every scan; no persistent digest cache'}

COLD_VERSION = 'selection-reference-study.v6'
COLD_DESIGN = {**RUNTIME_DESIGN, 'version': COLD_VERSION,
    'development_seed': 6113207, 'holdout_seed': 8113207,
    'lengths': [2, 8, 16, 32, 64, 128, 256, 2, 8, 32, 128, 64],
    'prefix_exclusions': 'default v2/v3/v4/v5 native and v4/v5 mechanics; separate v6 native/mechanics pools',
    'length_note': 'no one-token prefixes; the finite 64-token vocabulary is exhausted by prior versions',
    'measurement': 'one fresh arm process per campaign sample; per-arm cold setup and process-lifetime peak memory',
    'sample_cost': 'common parent startup/fixtures/per-scenario setup + warmup arm process + measured arm process + recorded operator review; selection-only baseline preparation charged to selected',
    'planning_charge': 'each fresh arm process pays the scenario setup and planning it executes; selected also pays the parent baseline preparation once per sample'}

# v7 keeps the frozen scenarios, thresholds and cold-process accounting. It only
# removes repeated identity measurement inside the existing setup: the producer
# is measured once per process and the reviewed threads-1-to-2 candidate once per
# campaign/worker. The baseline uses the already measured producer identity. This
# is an implementation optimization, not a new detection rule or workload.
V7_VERSION = 'selection-reference-study.v7'
V7_DESIGN = {**COLD_DESIGN, 'version': V7_VERSION,
    'development_seed': 9113207, 'holdout_seed': 10113207,
    'prefix_exclusions': 'default v2/v3/v4/v5/v6 native and v4/v5/v6 mechanics; separate v7 native/mechanics pools',
    'measurement': 'v6 cold arm processes with one producer measurement and one reviewed thread candidate reused inside each process',
    'sample_cost': COLD_DESIGN['sample_cost'],
    'planning_charge': COLD_DESIGN['planning_charge'],
    'optimization': 'identity reuse only; detection protocol, scenarios, thresholds and setup charges unchanged'}


# V8 is a new frozen protocol: preserve cases/scenarios, thresholds and v6
# allocation, explicitly label the within-case stopping rule in both arms.
V8_VERSION = 'selection-reference-study.v8'
V8_DESIGN = {**COLD_DESIGN, 'version': V8_VERSION,
    'development_seed': 12113207, 'holdout_seed': 14113207,
    'prefix_exclusions': 'default v2/v3/v4/v5/v6/v7 native and v4/v5/v6/v7 mechanics; separate v8 native/mechanics pools',
    'measurement': 'cold arm processes; fresh byte identities bracket each batch; no cross-process digest cache',
    'sample_cost': COLD_DESIGN['sample_cost'],
    'planning_charge': 'selected-only planning; fresh closing identity verification included in common preparation and worker wall',
    'optimization': 'batch scope validation; on-demand case execution; identical within-case numeric failure stopping in both arms',
    'probe_protocol': 'reference.study.probe.v3',
    'case_generation': 'bounded memoization of immutable synthetic input recipes only; no cached outcomes or runtime identity',
    'stopping': 'all clean controls first; stop only a confirmed failed candidate suffix; all required cases still execute',
    'reuse_boundary': 'producer and reviewed thread identities reused only within a batch, with fresh closing byte measurements',
    'review_measurement': 'actual operator records only; missing review stays unknown',
    'precision': 'five measured pairs plus one warmup matched to v6; no precise tail or independent-population claim'}


def scenarios_for(version):
    return (RUNTIME_SCENARIOS if version in (RUNTIME_VERSION, COLD_VERSION, V7_VERSION, V8_VERSION)
            else SCENARIOS)


def make_design(development_count=32, holdout_count=64, repetitions=5, *, version=STUDY_VERSION, case_pool='native'):
    if any(type(n) is not int or not 2 <= n <= 128 for n in (development_count, holdout_count)):
        raise ValueError('Expected 2-128 cases per split')
    if type(repetitions) is not int or not 5 <= repetitions <= 20:
        raise ValueError('Expected 5-20 repetitions')
    if version not in (STUDY_VERSION, GUARDED_VERSION, COVERED_VERSION, RUNTIME_VERSION, COLD_VERSION, V7_VERSION, V8_VERSION):
        raise ValueError('Unsupported campaign version')
    if version in (COVERED_VERSION, RUNTIME_VERSION, COLD_VERSION, V7_VERSION, V8_VERSION):
        if max(development_count, holdout_count) > 64 or case_pool not in ('native', 'mechanics'):
            raise ValueError('Invalid covered case scope')
        template = {**({COLD_VERSION: COLD_DESIGN, V7_VERSION: V7_DESIGN, V8_VERSION: V8_DESIGN,
                        RUNTIME_VERSION: RUNTIME_DESIGN}.get(version, COVERED_DESIGN)),
                    'case_pool': case_pool}
        if case_pool == 'mechanics':
            if (development_count, holdout_count) != (2, 2):
                raise ValueError('Mechanics pool requires exactly 2/2 cases')
            seeds = {COLD_VERSION: (6413207, 8413207), V7_VERSION: (9413207, 10413207), V8_VERSION: (13113207, 15113207),
                     RUNTIME_VERSION: (5413207, 7413207)}
            template.update(development_seed=seeds.get(version, (2413207, 4413207))[0],
                            holdout_seed=seeds.get(version, (2413207, 4413207))[1])
    else:
        if case_pool != 'native': raise ValueError('Legacy campaign has no mechanics pool')
        template = DESIGN if version == STUDY_VERSION else GUARDED_DESIGN
    return _own({**template, 'development_count': development_count, 'holdout_count': holdout_count,
                 'repetitions': repetitions, 'reduced_scope': (development_count, holdout_count) != (32, 64) or case_pool != 'native'})


def validate_design(design):
    if digest(design) != digest(make_design(design['development_count'], design['holdout_count'], design['repetitions'], version=design['version'], case_pool=design.get('case_pool', 'native'))):
        raise ValueError('Frozen design differs; a revised experiment needs a new version')
    return _own(design)


def expected_outcomes(split, family, test_ids, *, version=STUDY_VERSION):
    spec = scenarios_for(version)[split][family]
    target = sorted(set(test_ids) - {'render'})[-1]
    return {t: (spec['expected'] if t == target or spec['action'] == 'threads' and t != 'render'
                else 'qualified') for t in test_ids}


def clock_cost(value):
    _keys(value, ('wall_ns', 'cpu_ns'))
    if any(type(v) is not int or v < 0 for v in value.values()):
        raise ValueError('Expected nonnegative measured clock nanoseconds')
    return _own(value)


def validate_setup(setup, design):
    _keys(setup, ('version', 'design_id', 'common_startup', 'splits', 'review_wall_ns'))
    if setup['version'] != design['version'] or setup['design_id'] != digest(design):
        raise ValueError('Setup belongs to another design')
    clock_cost(setup['common_startup'])
    _keys(setup['splits'], ('development', 'holdout'))
    for split, costs in setup['splits'].items():
        _keys(costs, ('common_fixtures', 'selected_baseline', 'scenarios'))
        clock_cost(costs['common_fixtures'])
        clock_cost(costs['selected_baseline'])
        _keys(costs['scenarios'], scenarios_for(design['version'])[split])
        for value in costs['scenarios'].values():
            clock_cost(value)
    review = setup['review_wall_ns']
    # Empty means unknown, never an implicit zero. Explicit zero is a supplied
    # operator assertion, not measured by this program.
    if review:
        _keys(review, ('full', 'selected'))
        if any(type(v) is not int or v < 0 for v in review.values()):
            raise ValueError('Invalid operator-supplied setup time')
    elif type(review) is not dict:
        raise ValueError('Invalid setup time declaration')
    return _own(setup)


def holdout_setup(setup, design, warmups):
    """Charge software setup once to EACH cold campaign repetition."""
    setup = validate_setup(setup, design)
    costs = setup['splits']['holdout']
    _keys(warmups, scenarios_for(design['version'])['holdout'])
    result = {}
    for branch in ('full', 'selected'):
        result[branch] = {}
        for clock in ('wall_ns', 'cpu_ns'):
            common = setup['common_startup'][clock] + costs['common_fixtures'][clock]
            common += sum(c[clock] for c in costs['scenarios'].values())
            result[branch][clock] = common + sum(clock_cost(t[branch])[clock] for t in warmups.values())
            if branch == 'selected':
                result[branch][clock] += costs['selected_baseline'][clock]
            if clock == 'wall_ns' and setup['review_wall_ns']:
                result[branch][clock] += setup['review_wall_ns'][branch]
    return {'branches': result, 'review_cost_known': bool(setup['review_wall_ns']),
            'software_setup_measured_once': True,
            'independent_cold_start_repetitions': False}
