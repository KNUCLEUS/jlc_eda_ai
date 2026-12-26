# -*- coding: utf-8 -*-
"""Build all RC-lab Multisim circuits (variants of the 1000pF step-response base)."""
import json, copy, os
from multisimforge import builder, check

BASE = os.environ.get('MULTISIMFORGE_RC_DIR', os.path.dirname(os.path.abspath(__file__)))
base = json.load(open(os.path.join(BASE, 'spec_rc1000p.json'), encoding='utf-8'))


def variant(name, netlist, instruments=None, sim_time=None):
    s = copy.deepcopy(base)
    s['netlist'] = netlist
    s['output'] = 'work/rc_sim/' + name + '.ms14'
    if instruments:
        s['instruments'] = instruments
    if sim_time:
        s['sim_time'] = sim_time
    json.dump(s, open(os.path.join(BASE, 'spec_' + name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    try:
        r = builder.build(s)
    except Exception as e:
        print('FAIL', name, repr(e)[:300]); return None
    rep = check.check_file(r['ms14'])
    print(name, 'warnings', len(r.get('warnings', [])), len(rep['warnings']), 'problems', len(rep['problems']))
    for w in r.get('warnings', [])[:5]: print('   W', w[:200])
    for w in rep['warnings'][:5]: print('   W2', w[:200])
    for w in rep['problems'][:5]: print('   P', w[:200])
    return r['ms14']


STEP_NET = ('* RC step response: R=10k C=%s, square 0-3V 1kHz\n'
            'V1 vin 0 PULSE(0 3 0 100n 100n 0.5m 1m)\n'
            'R1 vin vout 10k\nC1 vout 0 %s\n'
            'XSC1 vin vout 0 nc1 0 nc2 OSCILLOSCOPE\n')

# zoom of the 1000p case
variant('rc_1000p_zoom', STEP_NET % ('1000pF', '1000p'),
        {'XSC1': {'timebase': '10us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}, '2.12ms')

# 3300p
variant('rc_3300p', STEP_NET % ('3300pF', '3300p'),
        {'XSC1': {'timebase': '100us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}, '2ms')
variant('rc_3300p_zoom', STEP_NET % ('3300pF', '3300p'),
        {'XSC1': {'timebase': '20us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}, '2.12ms')

# 10000p (0.01uF)
variant('rc_10000p', STEP_NET % ('10000pF', '10000p'),
        {'XSC1': {'timebase': '100us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}, '2ms')
variant('rc_10000p_zoom', STEP_NET % ('10000pF', '10000p'),
        {'XSC1': {'timebase': '20us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}, '2.12ms')

# 0.1uF (tau = 1ms)
variant('rc_100n', STEP_NET % ('100nF', '100n'),
        {'XSC1': {'timebase': '200us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}, '3ms')

# differentiator: C=3300p series, R=30k to ground, output across R
DIFF_NET = ('* RC differentiator: C=3300p, R=30k, square 0-3V 1kHz\n'
            'V1 vin 0 PULSE(0 3 0 100n 100n 0.5m 1m)\n'
            'C1 vin vout 3300p\nR1 vout 0 30k\n'
            'XSC1 vin vout 0 nc1 0 nc2 OSCILLOSCOPE\n')
diff_spec = copy.deepcopy(base)
diff_spec['netlist'] = DIFF_NET
diff_spec['layout'] = {'V1': [108, 216], 'C1': [252, 180], 'R1': [396, 252, 90], 'XSC1': [540, 126],
                       'GND': [[108, 306], [396, 342], [612, 198]]}
diff_spec['instruments'] = {'XSC1': {'timebase': '50us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}
diff_spec['sim_time'] = '2.5ms'
for nm, inst, st in [('rc_diff', {'XSC1': {'timebase': '50us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}, '2.5ms'),
                     ('rc_diff_zoom', {'XSC1': {'timebase': '20us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}, '2.12ms')]:
    s = copy.deepcopy(diff_spec); s['output'] = 'work/rc_sim/' + nm + '.ms14'; s['instruments'] = inst; s['sim_time'] = st
    json.dump(s, open(os.path.join(BASE, 'spec_' + nm + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    try:
        r = builder.build(s)
        rep = check.check_file(r['ms14'])
        print(nm, 'warnings', len(r.get('warnings', [])), 'problems', len(rep['problems']))
        for w in r.get('warnings', [])[:6]: print('   W', w[:200])
        for w in rep['warnings'][:6]: print('   W2', w[:200])
    except Exception as e:
        print('FAIL', nm, repr(e)[:300])

# integrator extension: same RC series topology but R=10k, C=1uF (tau=10ms >> T/2)
INT_NET = ('* RC integrator: R=10k, C=1uF, tau=10ms >> T/2\n'
           'V1 vin 0 PULSE(0 3 0 100n 100n 0.5m 1m)\n'
           'R1 vin vout 10k\nC1 vout 0 1u\n'
           'XSC1 vin vout 0 nc1 0 nc2 OSCILLOSCOPE\n')
variant('rc_integrator', INT_NET,
        {'XSC1': {'timebase': '200us', 'a_scale': '1V', 'b_scale': '1V', 'trigger': 'none'}}, '4ms')
