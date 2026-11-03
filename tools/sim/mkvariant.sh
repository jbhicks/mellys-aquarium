#!/bin/bash
# usage: mkvariant.sh name forceHour hoursPerSecond [diagSeconds]
set -e
d=/workspace/aq-tools/var_$1; rm -rf $d; mkdir -p $d
cd /workspace/roku-aquarium && cp -r manifest source images $d/
sed -i "s/return { forceHour: -1.0, hoursPerSecond: 0.0 }/return { forceHour: $2, hoursPerSecond: $3 }/" $d/source/main.brs
grep -q "forceHour: $2, hoursPerSecond: $3" $d/source/main.brs
if [ -n "$4" ]; then sed -i "s/diagTimer = 60.0/diagTimer = $4/" $d/source/main.brs; fi
cd $d && python3 -c "
import zipfile,os
z=zipfile.ZipFile('/workspace/aq-tools/var_$1.zip','w')
for dd,_,fs in os.walk('.'):
  for f in fs: z.write(os.path.join(dd,f), os.path.relpath(os.path.join(dd,f),'.'))
"
