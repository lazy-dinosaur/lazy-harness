"""Exclusive local receipts for the historical DATA experiment; no paid routes."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
P=Path(__file__).resolve().parent
E=ROOT/'.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01'
OUT=E/'task326-historical-q10-validation-01'
commands={
 'focused':[sys.executable,'-m','unittest','-v','test_task326_historical_data_offline'],
 'check':[str(ROOT/'.lazy-harness/bin/lazy'),'check'],
 'standard':[str(ROOT/'.lazy-harness/bin/lazy'),'validate','--plan','standard'],
}
if __name__=='__main__':
    stage=sys.argv[1];key=stage.split('-retry')[0]
    cmd=commands[key] if len(sys.argv)==2 else [sys.executable,'-m','unittest','-v',*sys.argv[2:]]
    OUT.mkdir(mode=0o700,exist_ok=True)
    start=time.monotonic()
    with (OUT/(stage+'.log')).open('x') as stream:
        result=subprocess.run(cmd,cwd=ROOT,env={**os.environ,'PYTHONPATH':str(P),'PYTHONDONTWRITEBYTECODE':'1'},
                              stdout=stream,stderr=subprocess.STDOUT,timeout=900)
    text=(OUT/(stage+'.log')).read_text()
    receipt={'profile':'HISTORICAL-DATA-RECONSTRUCTION / NOT-FRESH-MODEL / NO-NEW-PAID-READ',
             'stage':stage,'exit_code':result.returncode,'elapsed_seconds':round(time.monotonic()-start,6),
             'command':cmd,'log':str((OUT/(stage+'.log')).relative_to(ROOT))}
    match=re.search(r'Ran (\d+) tests?',text)
    if match:receipt['tests']=int(match.group(1))
    with (OUT/(stage+'.json')).open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    print(json.dumps(receipt))
    if result.returncode:print(text[-12000:])
    sys.exit(result.returncode)
