"""Regression probes for the four Shenzhen interview families (interviewer only)."""
import collections
import csv
import datetime
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


expense = load('expense_checks_review', 'expense-tracker/auto-judgement/behavior_checks.py')
cron = load('cron_review', 'cron-doctor/auto-judgement/auto_score.py')


class ReferenceCLI:
    """Independent in-memory reference used only to test interviewer assertions."""
    def output(self, source, *args):
        with open(source, newline='', encoding='utf-8') as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            row['amount'] = float(row['amount'])
        amounts = [row['amount'] for row in rows]
        dates = [row['date'] for row in rows]
        total = sum(amounts)
        value = {'summary': {'total': total, 'count': len(rows), 'avgAmount': round(total / len(rows), 2) if rows else 0,
                             'dateRange': {'from': min(dates), 'to': max(dates)} if rows else None}, 'expenses': rows}
        options = dict(zip(args[::2], args[1::2])) if '--dedup' not in args and '--overflow' not in args else {}
        if '--group-by' in args:
            key = 'category' if options['--group-by'] == 'category' else 'paymentMethod'
            grouped = collections.defaultdict(list)
            for row in rows:
                grouped[row[key] or 'unknown'].append(row['amount'])
            value['groups'] = sorted([{'name': key, 'total': sum(values), 'count': len(values), 'avgAmount': sum(values) / len(values)}
                                      for key, values in grouped.items()], key=lambda item: (-item['total'], item['name']))
        if '--budget' in args:
            budgets = json.loads(args[args.index('--budget') + 1])
            items = []
            for key, limit in budgets.items():
                actual = sum(row['amount'] for row in rows if row['category'] == key)
                items.append({'category': key, 'budget': limit, 'actual': actual, 'overBudget': actual > limit, 'overAmount': max(0, actual - limit)})
            value['budget'] = items
        if '--trend' in args:
            mode = args[args.index('--trend') + 1]
            periods = collections.defaultdict(list)
            for row in rows:
                day = datetime.date.fromisoformat(row['date'])
                iso = day.isocalendar()
                label = row['date'][:7] if mode == 'monthly' else f'{iso.year}-W{iso.week:02}'
                periods[label].append(row['amount'])
            value['trend'] = [{'period': key, 'total': sum(values), 'count': len(values)} for key, values in sorted(periods.items())]
        if '--dedup' in args:
            groups = collections.defaultdict(list)
            for row in rows:
                groups[(row['amount'], row['category'], row['date'])].append(row['id'])
            value['duplicates'] = [{'amount': key[0], 'category': key[1], 'date': key[2], 'count': len(ids), 'ids': ids}
                                   for key, ids in groups.items() if len(ids) > 1]
        if '--overflow' in args:
            value['overflow'] = [item for item in value['budget'] if item['overBudget']]
        return value

    def run(self, *args):
        return SimpleNamespace(returncode=2, stderr='--overflow requires --budget')


class QualityTests(unittest.TestCase):
    def test_expense_full_contract_is_42(self):
        result = expense.run_checks('.', runner=ReferenceCLI())
        self.assertEqual(result['score'], 42, result)
        self.assertEqual(result['completed_levels'], ['baseline', 'L1', 'L2', 'L3'])

    def test_expense_full_score_through_real_subprocess_and_json_arguments(self):
        with tempfile.TemporaryDirectory(prefix='candidate with spaces ') as temp:
            script = f'''import sys,json
sys.path.insert(0,{str(Path(__file__).parent)!r})
from test_shenzhen_quality import ReferenceCLI
args=sys.argv[1:]
source=args[args.index('--input')+1]
options=args[3:]
if '--overflow' in options and '--budget' not in options:
 print('--overflow requires --budget',file=sys.stderr); sys.exit(2)
print(json.dumps(ReferenceCLI().output(source,*options)))
'''
            (Path(temp) / 'main.py').write_text(script, encoding='utf-8')
            result = expense.run_checks(temp)
            self.assertEqual(result['score'], 42, result)

    def test_expense_mutations_are_detected_and_prerequisites_gate_score(self):
        for defect in ('sort', 'iso_week', 'dedup', 'overflow', 'regression'):
            with self.subTest(defect=defect):
                class Mutant(ReferenceCLI):
                    def output(self, source, *args):
                        value = super().output(source, *args)
                        if defect == 'sort' and 'groups' in value:
                            value['groups'].reverse()
                        if defect == 'iso_week' and '--trend' in args and 'weekly' in args:
                            value['trend'][0]['period'] = '2024-W01'
                        if defect == 'dedup' and 'duplicates' in value:
                            value['duplicates'] = []
                        if defect == 'overflow' and 'overflow' in value:
                            value['overflow'] = value['budget']
                        if defect == 'regression' and args:
                            value['summary']['total'] = 0
                        return value
                result = expense.run_checks('.', runner=Mutant())
                self.assertLess(result['score'], 42)
                self.assertTrue(any(not check['passed'] for check in result['checks']))
                if defect == 'sort':
                    self.assertTrue(all(check['awarded'] == 0 for check in result['checks'] if check['level'] in ('L2', 'L3')))

    def test_expense_baseline_python_and_node_are_not_awarded_extensions(self):
        for language in ('python', 'nodejs'):
            if language == 'nodejs' and not shutil.which('node'):
                continue
            with self.subTest(language=language):
                result = expense.run_checks(ROOT / 'expense-tracker' / language)
                self.assertEqual(result['score'], 4, result)
                self.assertEqual(result['completed_levels'], ['baseline'])

    def test_expense_missing_project_is_not_zero_as_if_candidate_failed(self):
        with tempfile.TemporaryDirectory() as temp:
            result = expense.run_checks(temp)
        self.assertIsNone(result['score'])
        self.assertEqual(result['status'], 'environment_error')

    def test_cron_scoring_targets_the_given_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(cron.subprocess, 'run', return_value=SimpleNamespace(stdout='', stderr='')) as run, \
                 patch.object(cron._extra, 'run_checks', return_value=[]):
                cron.run_acceptance_tests(temp, 'python')
                self.assertEqual(run.call_args.kwargs['env']['CANDIDATE_PROJECT_DIR'], str(Path(temp).resolve()))

    def test_cron_extra_probes_accept_contract_and_reject_wrong_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            main = Path(temp) / 'main.py'
            source = '''import sys,json
if sys.argv[1]=='stats': print('count: 4')
else: print(json.dumps([dict(trigger=f'2026-01-01T00:{m}:00Z',index=1,command='/bin/echo tick') for m in (15,30,45)]))
'''
            main.write_text(source, encoding='utf-8')
            self.assertTrue(all(ok for ok, _ in cron._extra.run_checks(temp, 'python')))
            main.write_text(source.replace('(15,30,45)', '(0,15,30)'), encoding='utf-8')
            results = cron._extra.run_checks(temp, 'python')
            self.assertTrue(results[0][0])
            self.assertFalse(results[1][0])

    def test_communication_protocol_probes_reject_nul_truncation(self):
        reference = '''
def message_serialize(msg):
    return struct.pack(HEADER_FORMAT,msg.type.value,msg.id,len(msg.payload))+msg.payload
def message_deserialize(data):
    if len(data)<HEADER_SIZE: raise ValueError('short header')
    kind,identifier,size=struct.unpack(HEADER_FORMAT,data[:HEADER_SIZE])
    if size<0 or len(data)<HEADER_SIZE+size: raise ValueError('invalid size')
    return Message(MessageType(kind),identifier,data[HEADER_SIZE:HEADER_SIZE+size])
'''
        with tempfile.TemporaryDirectory() as temp:
            candidate = Path(temp) / 'candidate'
            shutil.copytree(ROOT / 'Comm-Interview/python', candidate, ignore=shutil.ignore_patterns('.venv', '__pycache__'))
            protocol = candidate / 'src/protocol.py'
            original = protocol.read_text(encoding='utf-8')
            runner = "import sys,unittest; sys.path.insert(0,'tests'); import test_basic; result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(test_basic.TestProtocol)); sys.exit(not result.wasSuccessful())"
            protocol.write_text(original + reference, encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', '-c', runner], cwd=candidate, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            protocol.write_text(original + reference.replace('msg.payload\n', "msg.payload.split(b'\\x00')[0]\n"), encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', '-c', runner], cwd=candidate, capture_output=True, timeout=10)
            self.assertNotEqual(result.returncode, 0, 'binary truncation must fail the trusted protocol tests')

    @unittest.skipUnless(shutil.which('node'), 'Node.js unavailable')
    def test_gpa_f_grade_is_valid_but_retake_diagnostic_is_preserved(self):
        source = '''const {GPAStore}=require('./storage/gpastore'); const s=new GPAStore();
s.addCourse('x',4,'F',false,'fall'); if(s.calcGPA().gpa!==0) process.exit(2);
const t=new GPAStore(); t.addCourse('x',4,'B'); t.addCourse('x',4,'A');
if(t.calcGPA().gpa!==3) process.exit(3);'''
        result = subprocess.run(['node', '-e', source], cwd=ROOT / 'gpa-calculator/nodejs', capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_gpa_acceptance_rejects_placeholder_output(self):
        with tempfile.TemporaryDirectory() as temp:
            candidate = Path(temp) / 'candidate'
            shutil.copytree(ROOT / 'gpa-calculator/python', candidate, ignore=shutil.ignore_patterns('.venv', '__pycache__'))
            (candidate / 'commands/gpa.py').write_text('def cmd_calc(args): print("TODO")\ndef cmd_detail(args): print("TODO")\ndef cmd_rank(args): print("TODO")\n', encoding='utf-8')
            result = subprocess.run([sys.executable, str(ROOT / 'gpa-calculator/tests/python/acceptance_test.py')],
                                    env=dict(os.environ, CANDIDATE_PROJECT_DIR=str(candidate), PYTHONIOENCODING='utf-8'),
                                    capture_output=True, encoding='utf-8', timeout=10)
            self.assertNotIn('PASS:', result.stdout, result.stdout)
            self.assertNotEqual(result.returncode, 0)

    @unittest.skipUnless(shutil.which('node'), 'Node.js unavailable')
    def test_gpa_node_fixture_matches_destructured_singleton(self):
        with tempfile.TemporaryDirectory() as temp:
            candidate = Path(temp) / 'candidate'
            shutil.copytree(ROOT / 'gpa-calculator/nodejs', candidate, ignore=shutil.ignore_patterns('node_modules'))
            (candidate / 'commands/gpa.js').write_text('''const {store}=require('../storage/gpastore');
exports.cmdCalc=()=>console.log(store.calcGPA().gpa);
exports.cmdDetail=()=>console.log(store.getCourses().map(x=>x.name).join(' '));
''', encoding='utf-8')
            result = subprocess.run(['node', str(ROOT / 'gpa-calculator/tests/nodejs/acceptance-test.js')],
                                    env=dict(os.environ, CANDIDATE_PROJECT_DIR=str(candidate)),
                                    capture_output=True, encoding='utf-8', timeout=10)
            self.assertEqual(result.stdout.count('PASS:'), 2, result.stdout + result.stderr)
            self.assertIn('FAIL: retake', result.stdout)


if __name__ == '__main__':
    unittest.main()
