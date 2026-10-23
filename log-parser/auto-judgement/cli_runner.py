"""Interviewer-side launcher for the independent Python/Node.js/Java projects."""
import atexit
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def detect_language(project):
    project = Path(project)
    if (project / 'main.py').is_file():
        return 'python'
    if (project / 'index.js').is_file():
        return 'nodejs'
    if (project / 'src/main/java/com/interview/logparser/Main.java').is_file():
        return 'java'
    return None


def java_tool(name):
    if os.environ.get('JAVA_HOME'):
        candidate = Path(os.environ['JAVA_HOME']) / 'bin' / (name + ('.exe' if os.name == 'nt' else ''))
        if candidate.is_file():
            return str(candidate)
    return shutil.which(name)


class CandidateRunner:
    def __init__(self, project, language=None):
        self.project = Path(project).resolve()
        self.language = language or detect_language(self.project)
        self.env = dict(os.environ, PYTHONIOENCODING='utf-8')
        self.build = None
        if self.language == 'python':
            self.command = [sys.executable, str(self.project / 'main.py')]
        elif self.language == 'nodejs':
            node = shutil.which('node')
            if not node:
                raise RuntimeError('Node.js is not available')
            self.command = [node, str(self.project / 'index.js')]
        elif self.language == 'java':
            compiler, java = java_tool('javac'), java_tool('java')
            if not compiler or not java:
                raise RuntimeError('JDK 17+ is required (javac and java)')
            self.build = tempfile.TemporaryDirectory(prefix='log-parser-java-')
            atexit.register(self.close)
            sources = sorted(str(path) for path in (self.project / 'src/main/java').rglob('*.java'))
            if not sources:
                self.close()
                raise RuntimeError('No Java sources found')
            result = subprocess.run([compiler, '--release', '17', '-encoding', 'UTF-8', '-d', self.build.name] + sources,
                                    cwd=self.project, env=self.env, capture_output=True, encoding='utf-8', errors='replace', timeout=45)
            if result.returncode:
                self.close()
                raise RuntimeError('Java compilation failed: ' + result.stderr[-1500:])
            self.command = [java, '-Dfile.encoding=UTF-8', '-cp', self.build.name, 'com.interview.logparser.Main']
        else:
            raise ValueError('Unknown candidate language')

    def run(self, arguments):
        return subprocess.run(self.command + list(arguments), cwd=self.project, env=self.env,
                              capture_output=True, encoding='utf-8', errors='replace', timeout=5)

    def close(self):
        if self.build is not None:
            self.build.cleanup()
            self.build = None
