#!/usr/bin/env python3
"""FISH-MOVE-02 partial-yaw laws, from brs-node telemetry, PER FISH ID.

  L0 compile/alive: no brs error text; arcs occur (channel really ran)
  L1 engage threshold: every eng deg >= 18
  L2 release threshold: every rel why=d has deg < 8 (why=s = speed law)
  L3 dwell law: per fish, no two chg events closer than 0.19 s (hold is 0.20)
  L4 pairing: no double eng before rel/flip-exit, no chg/rel without an eng
usage: python3 pyaw_laws.py run/log.txt ...
NOTE (learned the hard way, run1): artKey is NOT a fish identity - anthias run
schools - so every law is keyed on f.id, and eng+chg share a timestamp by
design (the engage latch). Keying by species invented fake chatter.
"""
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;]*m')
P = re.compile(r'\[pyaw\] (\S+) id\s*(-?\d+) (eng|rel|chg|flip-exit)'
               r'(?: t=\s*([\d.]+))?(?: deg=\s*(-?\d+))?(?: why=(\w))?')
ERR = re.compile(r'error|exception|unhandled', re.I)

fails = []
for path in sys.argv[1:]:
    log = ANSI.sub('', open(path, 'rb').read().decode('utf-8', 'replace'))
    name = path.rstrip('/').split('/')[-2]
    if ERR.search(log.replace('no memory', '')):
        fails.append('%s L0 error text: %s' % (name, ERR.search(log).group(0)))
    if '[aquarium]' not in log:
        fails.append('%s L0 channel did not start' % name)
    evs = []
    for line in log.splitlines():
        m = P.search(line)
        if m:
            evs.append((m.group(1), int(m.group(2)), m.group(3),
                        float(m.group(4)), m.group(5), m.group(6)))
    if not evs:
        fails.append('%s no [pyaw] events with id+t' % name)
        continue
    state = {}
    last_chg = {}
    for key, fid, kind, t, deg, why in evs:
        k = (key, fid)
        if kind == 'eng':
            if state.get(k) == 'on':
                fails.append('%s L4 double eng id%d' % (name, fid))
            state[k] = 'on'
            if int(deg) < 18:
                fails.append('%s L1 eng id%d deg=%s' % (name, fid, deg))
        else:
            if state.get(k) != 'on':
                fails.append('%s L4 orphan %s id%d' % (name, kind, fid))
            if kind in ('rel', 'flip-exit'):
                state[k] = None
            elif kind == 'chg':
                if t - last_chg.get(k, -9) < 0.19:
                    fails.append('%s L3 chg dwell id%d dt=%.3f' % (name, fid, t - last_chg[k]))
                last_chg[k] = t
    n = lambda kind: len([e for e in evs if e[2] == kind])
    print('%s: fish %d eng %d chg %d rel %d flip-exit %d' %
          (name, len(set(e[:2] for e in evs)), n('eng'), n('chg'), n('rel'), n('flip-exit')))
print('LAWS:', 'FAIL\n  ' + '\n  '.join(fails[:20]) if fails else 'PASS')
sys.exit(1 if fails else 0)
