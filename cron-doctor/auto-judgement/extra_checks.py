"""Additional trusted probes for stats and structured next output."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def run_checks(project, language):
    project = Path(project).resolve()
    command = [sys.executable, str(project / 'main.py')] if language == 'python' else ['node', str(project / 'index.js')]
    results = []
    with tempfile.TemporaryDirectory(prefix='cron-extra-') as temp:
        source = Path(temp) / 'input.crontab'
        source.write_text('*/15 * * * * /bin/echo tick\n', encoding='utf-8')

        def run(*args):
            result = subprocess.run(command + list(args), cwd=project, capture_output=True, encoding='utf-8', errors='replace', timeout=5,
                                    env=dict(os.environ, PYTHONIOENCODING='utf-8'))
            assert result.returncode == 0, result.stderr
            return result.stdout

        def stats():
            output = run('stats', str(source), '--from', '2026-01-01T00:00:00Z', '--window', '1')
            assert re.search(r'\bcount\b', output, re.I) and re.search(r'\b4\b', output), output

        def next_json():
            value = json.loads(run('next', str(source), '1', '--from', '2026-01-01T00:00:00Z', '--count', '3', '--format', 'json'))
            records = []
            def walk(item):
                if isinstance(item, dict):
                    if {'trigger', 'index', 'command'} <= item.keys():
                        records.append(item)
                    for child in item.values():
                        walk(child)
                elif isinstance(item, list):
                    for child in item:
                        walk(child)
            walk(value)
            assert len(records) == 3, value
            for record, minute in zip(records, (15, 30, 45)):
                assert record['index'] == 1 and record['command'] == '/bin/echo tick', record
                assert record['trigger'] in (f'2026-01-01T00:{minute}:00Z', f'2026-01-01T00:{minute}:00+00:00'), record

        for name, fn in [('stats 一小时精确计数', stats), ('next JSON 严格晚于基准且字段完整', next_json)]:
            try:
                fn()
                results.append((True, name))
            except (AssertionError, ValueError, TypeError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
                results.append((False, name + ': ' + str(exc)))
    return results
