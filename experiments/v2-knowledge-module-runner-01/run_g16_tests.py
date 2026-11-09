"""Foreground per-file G16 runner: guard first, bounded lifetime, owned fixture cleanup."""
import test_session_guard
import os
os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
import signal
import sys
import time
from pathlib import Path
import pytest
import test_store_pg

BASE = Path(__file__).resolve().parent
FILES = ['test_g16_reading.py', 'test_worker_tools.py', 'test_brief.py', 'test_brief_mapreduce_offline.py', 'test_collect.py', 'test_g16_record.py', 'test_knowledge_cli.py', 'test_subject_dict.py', 'test_subject_merge.py', 'test_subject_route.py',
         'test_domain_router.py', 'test_domain_digest.py', 'test_domain_describe.py',
         'test_digest_driver.py', 'test_fact_form_store.py', 'test_merge3.py',
         'test_merge_form.py', 'test_g16_domain_subject.py', 'test_g16_split.py', 'test_g16_guard.py', 'test_g16_actors.py']


def expired(*_):
    raise KeyboardInterrupt('G16 per-file 180s deadline exceeded')


if __name__ == '__main__':
    selected = sys.argv[1:]
    if len(selected) != 1 or selected[0] not in FILES:
        raise SystemExit('Pass exactly one bounded test file: ' + ', '.join(FILES))
    test_store_pg.NAME = f'lh-g16-test-{os.getpid()}'
    os.chdir(BASE)
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(180)
    start = time.monotonic()
    try:
        code = pytest.main(['-q', '--tb=short', str(BASE / selected[0])])
    finally:
        signal.alarm(0)
        print(f'G16 TIMING {selected[0]} {time.monotonic() - start:.3f}s (limit=180s)', flush=True)
    raise SystemExit(code)
