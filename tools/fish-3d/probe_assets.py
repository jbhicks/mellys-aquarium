import re

data = open('tools/sim/web/lib/brs.api.js', encoding='utf8').read()
pat = re.compile(r'assets["\']?\s*[:=]\s*[^,;\n]{0,80}')
hits = []
for m in pat.finditer(data):
    start = max(0, m.start() - 170)
    seg = data[start:m.end() + 170]
    low = seg.lower()
    if any(k in low for k in ('postmessage', 'fetch(', 'deviceinfo', 'assets:', 'buffer')):
        hits.append(seg)
for h in hits[:25]:
    print(repr(h))
    print('----')
