#!/bin/bash
# usage: mkocto.sh name hour hoursPerSec diagSec waitScale  -> var_name.zip with short octopus waits
set -e
./mkvariant.sh $1 $2 $3 $4
d=/workspace/aq-tools/var_$1
sed -i "/^function octoWaitScale/,/^end function/s/return 1.0/return $5/" $d/source/main.brs
grep -A1 "^function octoWaitScale" $d/source/main.brs | grep -q "return $5"
rm -f var_$1.zip; cd $d && python3 -c "
import zipfile,os
z=zipfile.ZipFile('/workspace/aq-tools/var_$1.zip','w')
for dd,_,fs in os.walk('.'):
  for f in fs: z.write(os.path.join(dd,f), os.path.relpath(os.path.join(dd,f),'.'))
"
