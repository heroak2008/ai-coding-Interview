"""Check that the candidate project works without its parent repository."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from log_parser_reference_fixtures import PYTHON_COMMANDS, NODE_COMMANDS, JAVA_COMMANDS

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('log_parser_score_review', ROOT / 'log-parser/auto-judgement/auto_score.py')
SCORE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCORE)


class LogParserPackageTests(unittest.TestCase):
    def languages(self):
        languages = ['python']
        if shutil.which('node'):
            languages.append('nodejs')
        if SCORE._runner_module.java_tool('javac'):
            languages.append('java')
        return languages

    def test_copied_language_project_runs_without_parent_files(self):
        for language in self.languages():
            with self.subTest(language=language), tempfile.TemporaryDirectory(prefix='standalone log parser ') as temp:
                project = Path(temp) / 'candidate'
                shutil.copytree(ROOT / 'log-parser' / language, project, ignore=shutil.ignore_patterns('__pycache__', '.venv', 'target', 'node_modules'))
                runner = SCORE._runner_module.CandidateRunner(project, language)
                try:
                    result = runner.run(['--help'])
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn('parse', result.stdout)
                    self.assertNotEqual(runner.run(['timeline', 'sample-data/app.log', '--interval', '2h']).returncode, 0)
                finally:
                    runner.close()
                if language == 'python':
                    cmd = [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v']
                elif language == 'nodejs':
                    cmd = ['node', '--test']
                else:
                    cmd = ['cmd', '/d', '/c', str(project / 'build.cmd'), '-Test'] if os.name == 'nt' else ['sh', 'build.sh', '--test']
                result = subprocess.run(cmd, cwd=project, env=dict(os.environ, PYTHONPATH='', PYTHONIOENCODING='utf-8'),
                                        capture_output=True, encoding='utf-8', errors='replace', timeout=45)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue((project / 'README.md').is_file())
                self.assertTrue((project / 'sample-data/app.log').is_file())
                self.assertFalse((project / 'auto-judgement').exists())
                self.assertFalse((project / '面试官专用.md').exists())

    def test_shared_acceptance_rejects_starters_and_accepts_temporary_solutions(self):
        references = {'python': ('commands/parse.py', PYTHON_COMMANDS), 'nodejs': ('commands/parse.js', NODE_COMMANDS),
                      'java': ('src/main/java/com/interview/logparser/commands/ParseCommands.java', JAVA_COMMANDS)}
        for language in self.languages():
            with self.subTest(language=language), tempfile.TemporaryDirectory(prefix='log parser assessment ') as temp:
                project = Path(temp) / 'candidate'
                shutil.copytree(ROOT / 'log-parser' / language, project, ignore=shutil.ignore_patterns('__pycache__', '.venv', 'target', 'node_modules'))
                passed, total, details = SCORE.run_acceptance_tests(project)
                self.assertEqual((passed, total), (0, 7), details)
                target, code = references[language]
                (project / target).write_text(code, encoding='utf-8')
                passed, total, details = SCORE.run_acceptance_tests(project)
                self.assertEqual((passed, total), (7, 7), details)
                # Removing normalization must fail the same behavior checks in each language.
                code = code.replace('LogStore.normalize_message(entry.message)', 'entry.message')
                code = code.replace('LogStore.normalizeMessage(entry.message)', 'entry.message')
                code = code.replace('LogStore.normalizeMessage(entry.message())', 'entry.message()')
                (project / target).write_text(code, encoding='utf-8')
                passed, total, details = SCORE.run_acceptance_tests(project)
                self.assertLess(passed, 7, details)

    def test_language_detection_and_starter_static_scores_match(self):
        for language in ('python', 'nodejs', 'java'):
            with self.subTest(language=language):
                project = ROOT / 'log-parser' / language
                self.assertEqual(SCORE.detect_language(project), language)
                _, score = SCORE.LogParserChecker(project).check_all()
                self.assertEqual(score, 0)

    def test_test_counter_accepts_unittest_and_rejects_comment_only_tests(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / 'tests').mkdir()
            (project / 'tests/test_parse.py').write_text('''def test_plain():
    assert 1 == 1
class Tests:
    def test_unittest(self):
        self.assertEqual(1, 1)
    def test_placeholder(self):
        # assert True
        pass
''', encoding='utf-8')
            count, _ = SCORE.LogParserChecker(project)._count_test_cases()
            self.assertEqual(count, 2)


if __name__ == '__main__':
    unittest.main()
