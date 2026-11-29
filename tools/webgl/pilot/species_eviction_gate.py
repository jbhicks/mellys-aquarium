#!/usr/bin/env python3
"""species_eviction_gate — FAIL if live fish-art exceeds 40 MiB budget."""
import os, re, sys

BUDGET_KIB = 40 * 1024  # 40 MiB in KiB


def load_catalog():
    path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'source', 'fish_catalog.brs')
    sec = open(path).read().split('function fishCatalog')[1].split('end function')[0]
    return set(re.findall(r'file:\s*"([a-z0-9_]+)"', sec))


def main():
    logfile = sys.argv[1] if len(sys.argv) > 1 else \
        os.path.join(os.path.dirname(__file__), 'fixtures', 'v30-console-night.log')
    try:
        lines = open(logfile).readlines()
    except Exception:
        sys.exit(2)
    cat = load_catalog()
    over_pat = re.compile(r'fish art: over budget\s+(\d+)KiB, retiring\s+([a-z0-9_]+)')
    stats_pat = re.compile(r'\[aquarium\] stats t=(\d+)s fps=([0-9.]+)')
    evictions = []
    stats_found = False
    max_over = 0
    for line in lines:
        if stats_pat.search(line):
            stats_found = True
        m = over_pat.search(line)
        if m:
            kib = int(m.group(1))
            evictions.append(m.group(2))
            over = kib - BUDGET_KIB
            if over > max_over:
                max_over = over
    if not stats_found:
        print("GATE FAIL: no stats lines found")
        sys.exit(1)
    bad = [e for e in evictions if e not in cat]
    if bad or (evictions and max_over > 0):
        for sp in sorted(set(evictions)):
            print(f"EVICTED {sp}")
        if evictions:
            print(f"OVER-BY {max_over}KiB")
        print("GATE FAIL: fish art exceeded budget")
        sys.exit(1)
    print("GATE PASS")
    sys.exit(0)


if __name__ == '__main__':
    main()
