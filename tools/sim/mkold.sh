#!/bin/bash
# usage: mkold.sh name hour  -> var_name.zip from branch feat/cleaning (v0.15.0)
set -e
d=/workspace/aq-tools/var_$1; rm -rf $d; mkdir -p $d
cd /workspace/roku-aquarium && git archive feat/cleaning manifest source images | tar -x -C $d
sed -i "s/return { forceHour: -1.0, hoursPerSecond: 0.0 }/return { forceHour: $2, hoursPerSecond: 0.0 }/" $d/source/main.brs
cd $d && python3 -c "
import zipfile,os
z=zipfile.ZipFile('/workspace/aq-tools/var_$1.zip','w')
for dd,_,fs in os.walk('.'):
  for f in fs: z.write(os.path.join(dd,f), os.path.relpath(os.path.join(dd,f),'.'))
"
