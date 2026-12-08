"""Measured, counterbalanced shadow selection with a fresh full-suite oracle."""
from pathlib import Path
import statistics
import time

from .canonical import digest
from .research_tools import select_shadow
from .workflow_io import write_record


def run_campaign(scenarios,run_arm,out,*,repeats=5):
    """run_arm(scenario, ids) must reconstruct fresh state, returning verdicts.

    All setup/identity cost inside run_arm is timed. Both arms really execute;
    selected execution never substitutes historical outcomes. No qualification.
    """
    if type(repeats) is not int or not 3<=repeats<=30 or not scenarios:
        raise ValueError('Expected scenarios and 3..30 measured repetitions')
    out=Path(out); out.mkdir(parents=True,exist_ok=False)
    plans={}
    for s in scenarios:
        if s['name'] in plans: raise ValueError('Duplicate scenario')
        plans[s['name']]=select_shadow(s['old'],s['new'],s['catalog'],mandatory=s['mandatory'],
                                      prior_valid=s['prior_valid'],shared=s['shared'])
    write_record(out/'design',{'version':'selection-campaign-design.v1','repetitions':repeats,
        'warmups':1,'order':'alternating full-first / selected-first','scenarios':scenarios,'plans':plans})
    rows=[]
    for s in scenarios:
        plan=plans[s['name']]; full_ids=sorted(plan['catalog']); chosen=plan['selected']
        for repeat in range(-1,repeats):
            results={}; times={}
            order=('full','selected') if repeat%2==0 else ('selected','full')
            for arm in order:
                start=time.perf_counter_ns()
                if arm=='selected':
                    actual=select_shadow(s['old'],s['new'],s['catalog'],mandatory=s['mandatory'],
                                         prior_valid=s['prior_valid'],shared=s['shared'])
                    if actual!=plan: raise ValueError('Plan changed')
                ids=full_ids if arm=='full' else chosen
                measured=run_arm(s,tuple(ids))
                times[arm]=time.perf_counter_ns()-start
                if set(measured)!=set(ids) or any(v not in ('qualified','rejected','inconclusive') for v in measured.values()):
                    raise ValueError('Incomplete arm observations')
                results[arm]=measured
            missed=[t for t,v in results['full'].items() if v!='qualified' and t not in results['selected']]
            disagreements=[t for t,v in results['selected'].items() if results['full'][t]!=v]
            rows.append({'scenario':s['name'],'repeat':repeat,'warmup':repeat==-1,'order':list(order),
                'full':results['full'],'selected':results['selected'],'full_wall_ns':times['full'],
                'selected_total_wall_ns':times['selected'],'delta_ns':times['full']-times['selected'],
                'missed_nonpasses':sorted(missed),'disagreements':sorted(disagreements)})
    summaries={}
    for s in scenarios:
        measured=[r for r in rows if r['scenario']==s['name'] and not r['warmup']]
        summaries[s['name']]={'full_median_ns':int(statistics.median(r['full_wall_ns'] for r in measured)),
            'selected_median_ns':int(statistics.median(r['selected_total_wall_ns'] for r in measured)),
            'paired_delta_median_ns':int(statistics.median(r['delta_ns'] for r in measured)),
            'delta_min_ns':min(r['delta_ns'] for r in measured),'delta_max_ns':max(r['delta_ns'] for r in measured),
            'missed_nonpasses':sorted({t for r in measured for t in r['missed_nonpasses']}),
            'disagreements':sorted({t for r in measured for t in r['disagreements']})}
    result={'version':'selection-campaign.v1','summaries':summaries,'observations':rows,
        'qualification_authority':False,'selection_overhead_included':True,
        'savings_claim_established':False,'limits':['same-process CPU measurements','correlated repeated workloads',
        'oracle cost is additional experimental work','reviewed dependency declarations can be wrong; full oracle remains required']}
    write_record(out/'result',result)
    return result


def native_campaign(out,*,lock=None,repeats=5):
    """Concrete local-file fault, shared-runtime and deliberately wrong-catalog cases."""
    from .reference import TinyTransformer
    from .assurance import compare_continuation
    from .fingerprint import fingerprint_producer
    from .study import change_cache
    import torch
    catalog={f'case.{i}':[f'payload.{i}'] for i in range(6)}
    old={**{f'payload.{i}':digest({'fault':'valid'}) for i in range(6)},
         'schema':'0.1','policy':'fixed-1e-4-1e-7','harness':'native-campaign.v1','runtime':'threads=1'}
    scenarios=[]
    for name in ('local-fault','shared-runtime','wrong-catalog-control'):
        new=dict(old); changed=3
        new[f'payload.{changed}']=digest({'fault':'value_shift'})
        if name=='shared-runtime': new['runtime']='threads=2'
        mapping={k:list(v) for k,v in catalog.items()}
        if name=='wrong-catalog-control':
            mapping['case.3'],mapping['case.4']=mapping['case.4'],mapping['case.3']
        scenarios.append({'name':name,'old':old,'new':new,'catalog':mapping,'mandatory':['case.0'],
            'prior_valid':list(catalog),'shared':['runtime'],'changed_case':'case.3',
            'fault':'value_shift','threads':2 if name=='shared-runtime' else 1})
    def arm(s,ids):
        torch.set_num_threads(s['threads']); model=TinyTransformer()
        before=fingerprint_producer(model,dependency_lock=lock); outcomes={}
        for test_id in ids:
            i=int(test_id.split('.')[1]); prefix=[(j+i)%64 for j in range(8*(i+1))]; tail=[i,i+1]
            _,cache=model.full(prefix)
            result=compare_continuation(model,change_cache(cache,s['fault'] if test_id==s['changed_case'] else 'valid'),
                prefix,tail,tolerance=1e-4,kl_limit=1e-7,clean_repeat_count=3,prove_reuse=True)
            outcomes[test_id]=result['verdict']
        if fingerprint_producer(model,dependency_lock=lock)!=before:
            return {test_id:'inconclusive' for test_id in ids}
        return outcomes
    previous=torch.get_num_threads()
    try: return run_campaign(scenarios,arm,out,repeats=repeats)
    finally: torch.set_num_threads(previous)
