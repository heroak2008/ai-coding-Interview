"""Windows setup integration checks. Run: python -m unittest discover -s scripts -p test_setup_scripts.py -v

Tool stubs exercise installation branches without downloading packages or changing
the machine's toolchains. Launchers run through real cmd.exe and PowerShell 5.1.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('setup_generator', ROOT / 'scripts/gen_setup_scripts.py')
GEN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GEN)


@unittest.skipUnless(os.name == 'nt', 'Windows launchers require Windows')
class SetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='setup tests 中文 ')
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)

    def run_ps(self, code):
        runner = self.project / 'runner.ps1'
        runner.write_text('[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)\n' + code + '\nexit $LASTEXITCODE\n', encoding='utf-8-sig')
        return subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(runner)],
                              capture_output=True, encoding='utf-8', errors='replace', timeout=40)

    def test_all_scripts_parse_in_windows_powershell(self):
        result = self.run_ps(r"""
$failures = @()
Get-ChildItem 'ROOT' -Recurse -Filter setup.ps1 | Where-Object { $_.FullName -notmatch '\\(node_modules|\.venv)\\' } | ForEach-Object {
    $tokens=$null; $errors=$null
    [void][System.Management.Automation.Language.Parser]::ParseFile($_.FullName,[ref]$tokens,[ref]$errors)
    if ($errors) { $failures += ($_.FullName + ': ' + ($errors.Message -join '; ')) }
}
$failures | Write-Output
if ($failures.Count) { exit 1 }
""".replace('ROOT', str(ROOT)))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_cmd_preserves_exit_and_handles_spaces_and_unicode(self):
        launcher = self.project / 'setup.cmd'
        launcher.write_text(GEN.CMD_TEMPLATE.format(title='test'), encoding='ascii', newline='\r\n')
        for code in (0, 7):
            with self.subTest(code=code):
                (self.project / 'setup.ps1').write_text(f'exit {code}', encoding='utf-8-sig')
                result = subprocess.run(['cmd.exe', '/d', '/c', str(launcher), '--no-pause'],
                                        capture_output=True, timeout=15, cwd=ROOT)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)

    def exercise(self, language, fail=False, py_launcher=False, node_version='v22.0.0', script=None):
        templates = {'python': GEN.PS_TEMPLATE, 'node': GEN.NODE_PS_TEMPLATE,
                     'java': GEN.JAVA_PS_TEMPLATE, 'go': GEN.GO_PS_TEMPLATE, 'c': GEN.C_PS_TEMPLATE}
        if script is None:
            script = templates[language].format(title='test', usage='example "two words"', min_node=20)
        (self.project / 'setup.ps1').write_text(script, encoding='utf-8-sig')
        (self.project / 'requirements.txt').write_text('example==1\n')
        (self.project / 'package.json').write_text('{"devDependencies":{"example":"1"}}')
        # A partial install must not cause npm to be skipped.
        (self.project / 'node_modules').mkdir(exist_ok=True)
        (self.project / '.mvn/wrapper').mkdir(parents=True, exist_ok=True)
        (self.project / '.mvn/wrapper/maven-wrapper.properties').touch()
        (self.project / 'mvnw.cmd').touch()
        (self.project / 'build.ps1').touch()
        (self.project / 'jdk/bin').mkdir(parents=True, exist_ok=True)
        (self.project / 'jdk/bin/java.exe').touch()
        (self.project / 'jdk/bin/javac.exe').touch()
        (self.project / '.venv/Scripts').mkdir(parents=True, exist_ok=True)
        (self.project / '.venv/Scripts/python.exe').touch()
        prelude = r'''
$env:JAVA_HOME = Join-Path $PSScriptRoot 'jdk'
$global:BuildExit = FAIL_CODE
function FakePython {
    if ($args -contains '--version') {
        if (PY_LAUNCHER -and $args -notcontains '-3') { throw 'py launcher must be probed with -3' }
        Write-Output 'Python 3.12.0'; $global:LASTEXITCODE=0; return
    }
    if ($args -contains 'FakePython') { throw 'executable incorrectly passed as argument' }
    $global:LASTEXITCODE=$global:BuildExit
}
function FakeNode { Write-Output 'NODE_VERSION'; $global:LASTEXITCODE=0 }
function FakeNpm {
    if ($args -notcontains '--include=dev') { throw 'dev dependencies omitted' }
    Write-Output 'NPM_INSTALL_CALLED'; $global:LASTEXITCODE=$global:BuildExit
}
function FakeGo {
    if ($args[0] -eq 'version') { Write-Output 'go version go1.23.0 windows/amd64'; $global:LASTEXITCODE=0 }
    else { $global:LASTEXITCODE=$global:BuildExit }
}
function FakeMake { $global:LASTEXITCODE=$global:BuildExit }
function Get-Command {
    param($Name, $ErrorAction)
    switch ($Name) {
        'py' { if (PY_LAUNCHER) { return [pscustomobject]@{Source='FakePython'} }; return $null }
        'python' { return [pscustomobject]@{Source='FakePython'} }
        'node' { return [pscustomobject]@{Source='FakeNode'} }
        'npm.cmd' { return [pscustomobject]@{Source='FakeNpm'} }
        'go' { return [pscustomobject]@{Source='FakeGo'} }
        'gcc' { return [pscustomobject]@{Source='FakeCompiler'} }
        'make' { return [pscustomobject]@{Source='FakeMake'} }
    }
    return $null
}
$venvExe = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
Set-Item -Path "Function:global:$venvExe" -Value ${function:FakePython}
$javaExe = Join-Path $env:JAVA_HOME 'bin/java.exe'
Set-Item -Path "Function:global:$javaExe" -Value {
    Write-Output "    java.home = $env:JAVA_HOME"; $global:LASTEXITCODE=0
}
$javacExe = Join-Path $env:JAVA_HOME 'bin/javac.exe'
Set-Item -Path "Function:global:$javacExe" -Value { Write-Output 'javac 17.0.12'; $global:LASTEXITCODE=0 }
$mvnw = Join-Path $PSScriptRoot 'mvnw.cmd'
Set-Item -Path "Function:global:$mvnw" -Value { $global:LASTEXITCODE=$global:BuildExit }
$directBuild = Join-Path $PSScriptRoot 'build.ps1'
Set-Item -Path "Function:global:$directBuild" -Value { $global:LASTEXITCODE=$global:BuildExit }
& (Join-Path $PSScriptRoot 'setup.ps1')
'''.replace('FAIL_CODE', '9' if fail else '0').replace('PY_LAUNCHER', '$true' if py_launcher else '$false').replace('NODE_VERSION', node_version)
        return self.run_ps(prelude)

    def test_success_and_install_failure_for_each_language(self):
        for language in ('python', 'node', 'java', 'go', 'c'):
            for fail in (False, True):
                with self.subTest(language=language, fail=fail):
                    result = self.exercise(language, fail=fail)
                    self.assertEqual(result.returncode, 1 if fail else 0, result.stdout + result.stderr)
                    if not fail:
                        self.assertIn('Setup complete!', result.stdout)
                        if language == 'node': self.assertIn('NPM_INSTALL_CALLED', result.stdout)
                    else:
                        self.assertNotIn('Setup complete!', result.stdout)

    def test_every_setup_script_with_available_tool_stubs(self):
        scripts = [p for p in ROOT.rglob('setup.ps1') if not any(part in p.parts for part in ('.venv', 'node_modules', '.git'))]
        for path in scripts:
            with self.subTest(script=str(path.relative_to(ROOT))):
                language = {'nodejs': 'node', 'java': 'java', 'go': 'go', 'c': 'c'}.get(path.parent.name, 'python')
                result = self.exercise(language, script=path.read_text(encoding='utf-8-sig'))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('Setup complete!', result.stdout)

    def test_py_launcher_arguments(self):
        result = self.exercise('python', py_launcher=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fresh_python_venv_with_real_interpreter(self):
        # No packages to download; exercise actual interpreter selection and venv creation.
        (self.project / 'setup.ps1').write_text(GEN.PS_TEMPLATE.format(title='test', usage='python --version'), encoding='utf-8-sig')
        (self.project / 'requirements.txt').write_text('')
        result = self.run_ps("& (Join-Path $PSScriptRoot 'setup.ps1')")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.project / '.venv/Scripts/python.exe').is_file())

    @unittest.skipUnless(shutil.which('go'), 'Go not installed')
    def test_real_go_builds(self):
        for challenge in GEN.GO_SPECS:
            with self.subTest(challenge=challenge):
                destination = self.project / challenge
                shutil.copytree(ROOT / challenge / 'go', destination)
                env = os.environ.copy()
                env['GOCACHE'] = str(self.project / 'go-cache')
                result = subprocess.run(['cmd.exe', '/d', '/c', str(destination / 'setup.cmd'), '--no-pause'],
                                        capture_output=True, timeout=90, env=env)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_node_20_before_env_file_is_rejected(self):
        result = self.exercise('node', node_version='v20.5.0')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)

    def test_missing_toolchain_is_failure(self):
        for language, template in [('python', GEN.PS_TEMPLATE), ('node', GEN.NODE_PS_TEMPLATE),
                                   ('java', GEN.JAVA_PS_TEMPLATE), ('go', GEN.GO_PS_TEMPLATE), ('c', GEN.C_PS_TEMPLATE)]:
            with self.subTest(language=language):
                (self.project / 'setup.ps1').write_text(template.format(title='test', usage='example', min_node=20), encoding='utf-8-sig')
                result = self.run_ps("$env:JAVA_HOME=''; function Get-Command { param($Name,$ErrorAction); return $null }; & (Join-Path $PSScriptRoot 'setup.ps1')")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
