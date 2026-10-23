"""Interviewer entry; reuses the same seven cross-language cases."""
import os
from pathlib import Path
import runpy
import sys
topic = Path(__file__).resolve().parents[2]
os.environ.setdefault('CANDIDATE_PROJECT_DIR', str(topic / 'nodejs'))
os.environ['CANDIDATE_LANGUAGE'] = 'nodejs'
sys.path.insert(0, str(topic / 'tests/python'))
runpy.run_path(str(topic / 'tests/python/acceptance_test.py'), run_name='__main__')
