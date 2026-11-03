#!/bin/bash
# usage: mkterr.sh name hour diagSec -> var_name.zip with demo timing for v0.16 territory / hiding
set -e
./mkvariant.sh $1 $2 0 $3
d=/workspace/aq-tools/var_$1; m=$d/source/main.brs
sed -i 's/terrCD: 5.0 + Rnd(0) \* 10.0,/terrCD: 1.0,/; s/if Rnd(0) > dt \* 0.12 \* f.terr then return/if Rnd(0) > dt * 1.5 then return/; s/f.terrCD = 40.0 + Rnd(0) \* 40.0/f.terrCD = 6.0/; s/dur: 25.0 + Rnd(0) \* 20.0, zone: best/dur: 16.0, zone: best/' $m
sed -i 's/file: "humuhumu", group: \[1, 1\], speed: \[28, 42\], weight: 9,/file: "humuhumu", group: [1, 1], speed: [28, 42], weight: 40,/; s/file: "achilles_tang", group: \[1, 1\], speed: \[45, 65\], weight: 8,/file: "achilles_tang", group: [1, 1], speed: [45, 65], weight: 40,/; s/file: "anthias", group: \[4, 6\], speed: \[55, 85\], weight: 14/file: "anthias", group: [4, 6], speed: [55, 85], weight: 40/' $m
python3 - $m <<'PY'
import re,sys
p=sys.argv[1]; t=open(p).read()
t=re.sub(r'(file: "(?!humuhumu|achilles_tang|anthias)[a-z_]+", group: \[[0-9, ]+\], speed: \[[0-9, ]+\], weight: )[0-9]+', r'\g<1>1', t)
open(p,"w").write(t)
PY
grep -c "weight: 40" $m; grep -c "terrCD: 1.0," $m
rm -f /workspace/aq-tools/var_$1.zip; cd $d && python3 -c "
import zipfile,os
z=zipfile.ZipFile('/workspace/aq-tools/var_$1.zip','w')
for dd,_,fs in os.walk('.'):
  for f in fs: z.write(os.path.join(dd,f), os.path.relpath(os.path.join(dd,f),'.'))
"
