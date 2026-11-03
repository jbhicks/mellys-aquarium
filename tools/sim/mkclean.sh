#!/bin/bash
# usage: mkclean.sh name hour diagSec -> var_name.zip with demo timing for the cleaning station / feeding
set -e
./mkvariant.sh $1 $2 0 $3
d=/workspace/aq-tools/var_$1; m=$d/source/main.brs
sed -i 's/cd: 12.0 + Rnd(0) \* 10.0,/cd: 2.0,/; s/c.cd = 25.0 + Rnd(0) \* 25.0/c.cd = 3.0/; s/f.grazeCD = 25.0 + Rnd(0) \* 35.0/f.grazeCD = 8.0/; s/Rnd(0) < dt \* 0.05 then/Rnd(0) < dt * 0.4 then/; s/ctx.foodT = 30.0 + Rnd(0) \* 30.0/ctx.foodT = 5.0/; s/ctx.foodT = 55.0 + Rnd(0) \* 50.0/ctx.foodT = 25.0/; s/f.cleanCD = 60.0 + Rnd(0) \* 60.0/f.cleanCD = 20.0/' $m
# demo cast: anthias school + tangs + parrotfish first (weights)
sed -i 's/file: "yellow_tang", group: \[2, 3\], speed: \[38, 58\], weight: 11/file: "yellow_tang", group: [2, 3], speed: [38, 58], weight: 40/; s/file: "parrotfish", group: \[1, 1\], speed: \[36, 52\], weight: 7/file: "parrotfish", group: [1, 1], speed: [36, 52], weight: 40/; s/file: "anthias", group: \[4, 6\], speed: \[55, 85\], weight: 14/file: "anthias", group: [4, 6], speed: [55, 85], weight: 40/' $m
grep -c "weight: 40" $m; grep -c "cd: 2.0," $m
rm -f /workspace/aq-tools/var_$1.zip; cd $d && python3 -c "
import zipfile,os
z=zipfile.ZipFile('/workspace/aq-tools/var_$1.zip','w')
for dd,_,fs in os.walk('.'):
  for f in fs: z.write(os.path.join(dd,f), os.path.relpath(os.path.join(dd,f),'.'))
"
