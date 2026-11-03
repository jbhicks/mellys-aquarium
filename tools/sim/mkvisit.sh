#!/bin/bash
# usage: mkvisit.sh name hour diagSec [kindOrder]  -> var_name.zip with demo timing for v0.17 visitors
# visits start 3 s in and follow each other 4 s apart; kinds cycle turtle, ray, shark
set -e
./mkvariant.sh $1 $2 0 $3 >/dev/null
d=/workspace/aq-tools/var_$1; m=$d/source/main.brs
python3 - $m <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
a='''function visitDelay(first as boolean) as float
    if first then return 240.0 + Rnd(0) * 240.0
    return 480.0 + Rnd(0) * 240.0'''
assert a in s
s=s.replace(a,'''function visitDelay(first as boolean) as float
    if first then return 4.0
    return 4.0''')
s=s.replace('    return 90.0 + Rnd(0) * 60.0','    return 6.0')
a='        if ctx.visitT <= 0 then startVisit(ctx, -1)'
assert a in s
s=s.replace(a,'''        if ctx.visitT <= 0 then
            if not ctx.DoesExist("demoK") then ctx.demoK = 0
            startVisit(ctx, ctx.demoK mod 3)
            ctx.demoK = ctx.demoK + 1
        end if''')
s=s.replace('        if Rnd(0) < 0.3 then b = 1','        if ctx.demoK = 2 then b = 1')
s=s.replace('ctx.lightBucket < 2 and Rnd(0) < 0.7 then','ctx.lightBucket < 2 then')
s=s.replace('or v.t > 75 then','or v.t > 3 then')
open(p,'w').write(s)
PY
rm -f /workspace/aq-tools/var_$1.zip; cd $d && python3 -c "
import zipfile,os
z=zipfile.ZipFile('/workspace/aq-tools/var_$1.zip','w')
for dd,_,fs in os.walk('.'):
  for f in fs: z.write(os.path.join(dd,f), os.path.relpath(os.path.join(dd,f),'.'))
"
