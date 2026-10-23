"""Interviewer-owned, cross-language CLI probes. Never import candidate tests."""
import csv
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HEADER = ['id', 'date', 'amount', 'category', 'description', 'paymentMethod']
ROWS = [
    ['1', '2024-12-30', '10', 'food', 'lunch', 'cash'],
    ['2', '2024-12-30', '10', 'food', 'lunch', 'card'],
    ['3', '2025-01-01', '20', 'transport', 'bus', 'cash'],
]


class CandidateCLI:
    def __init__(self, project):
        self.project = Path(project).resolve()
        self.env = dict(os.environ, PYTHONIOENCODING='utf-8')
        if (self.project / 'main.py').is_file():
            self.command = [sys.executable, str(self.project / 'main.py')]
        elif (self.project / 'main.js').is_file():
            if not shutil.which('node'):
                raise RuntimeError('未找到 Node.js')
            self.command = ['node', str(self.project / 'main.js')]
        elif (self.project / 'pom.xml').is_file():
            self.command = None
        else:
            raise ValueError('无法识别候选项目入口')

    def prepare_java(self, scratch):
        wrapper = self.project / ('mvnw.cmd' if os.name == 'nt' else 'mvnw')
        mvn = str(wrapper) if wrapper.is_file() else shutil.which('mvn')
        if not mvn:
            raise RuntimeError('Java 验收需要 Maven 或可运行的 Maven Wrapper')
        classpath = Path(scratch) / 'classpath.txt'
        result = subprocess.run(
            [mvn, '-B', '-q', 'compile', 'dependency:build-classpath', f'-Dmdep.outputFile={classpath}'],
            cwd=self.project, env=self.env, capture_output=True,
            encoding='utf-8', errors='replace', timeout=120,
        )
        if result.returncode or not classpath.is_file():
            raise RuntimeError('Java 编译/依赖解析失败: ' + (result.stdout + result.stderr)[-1000:])
        java_home = os.environ.get('JAVA_HOME')
        java = str(Path(java_home) / 'bin' / ('java.exe' if os.name == 'nt' else 'java')) if java_home else 'java'
        self.command = [java, '-Dfile.encoding=UTF-8', '-cp', str(self.project / 'target/classes') + os.pathsep + classpath.read_text().strip(), 'expensetracker.Main']

    def run(self, source, *args):
        return subprocess.run(
            self.command + ['analyze', '--input', str(source)] + list(args),
            cwd=self.project, env=self.env, capture_output=True,
            encoding='utf-8', errors='replace', timeout=8,
        )

    def output(self, source, *args):
        result = self.run(source, *args)
        if result.returncode:
            raise AssertionError(f'exit={result.returncode}: {result.stderr[-300:]}')
        def invalid_number(value):
            raise ValueError('JSON 中出现非有限数值: ' + value)
        value = json.loads(result.stdout, parse_constant=invalid_number)
        if not isinstance(value, dict):
            raise AssertionError('stdout 必须是单个 JSON 对象')
        return value


def number(actual, expected):
    assert type(actual) in (int, float) and math.isfinite(actual) and math.isclose(actual, expected, abs_tol=0.005), (actual, expected)


def baseline(value, rows=ROWS):
    summary = value['summary']
    assert summary['count'] == len(rows)
    number(summary['total'], sum(float(row[2]) for row in rows))
    number(summary['avgAmount'], 13.33 if rows else 0)
    assert summary['dateRange'] == ({'from': '2024-12-30', 'to': '2025-01-01'} if rows else None)
    assert value['expenses'] == [dict(zip(HEADER, row[:2] + [float(row[2])] + row[3:])) for row in rows]


def run_checks(project, runner=None):
    """Return individual observed checks; unavailable tools are reported separately."""
    results = []
    with tempfile.TemporaryDirectory(prefix='expense-review-') as temp:
        root = Path(temp)
        data = root / 'input.csv'
        empty = root / 'empty.csv'
        unknown = root / 'unknown.csv'
        unknown_rows = [row.copy() for row in ROWS]
        unknown_rows[0][3] = ''
        for path, rows in ((data, ROWS), (empty, []), (unknown, unknown_rows)):
            with path.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(HEADER)
                writer.writerows(rows)
        try:
            cli = runner or CandidateCLI(project)
            if isinstance(cli, CandidateCLI) and cli.command is None:
                cli.prepare_java(root)
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
            return {'score': None, 'max_score': 42, 'status': 'environment_error', 'error': str(exc), 'checks': []}

        def check(level, name, weight, fn):
            try:
                fn()
                results.append(dict(level=level, name=name, weight=weight, passed=True, error=''))
            except (AssertionError, KeyError, TypeError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
                results.append(dict(level=level, name=name, weight=weight, passed=False, error=str(exc)))

        def base():
            value = cli.output(data)
            baseline(value)
            assert set(value) == {'summary', 'expenses'}

        check('baseline', '基线字段、金额和原记录顺序', 2, base)
        check('baseline', '空 CSV', 2, lambda: baseline(cli.output(empty), []))

        def groups(by):
            value = cli.output(data, '--group-by', by)
            baseline(value)
            expected = [('food', 20, 2, 10), ('transport', 20, 1, 20)] if by == 'category' else [('cash', 30, 2, 15), ('card', 10, 1, 10)]
            assert len(value['groups']) == 2
            for item, (name, total, count, average) in zip(value['groups'], expected):
                assert item['name'] == name and item['count'] == count
                number(item['total'], total)
                number(item['avgAmount'], average)

        def unknown_group():
            items = cli.output(unknown, '--group-by', 'category')['groups']
            assert [item['name'] for item in items] == ['transport', 'food', 'unknown']
            number(items[-1]['total'], 10)
            assert items[-1]['count'] == 1

        check('L1', '分类分组与并列排序', 4, lambda: groups('category'))
        check('L1', '支付方式分组', 4, lambda: groups('payment'))
        check('L1', '空分类归 unknown', 2, unknown_group)

        budget_arg = json.dumps({'food': 15, 'transport': 30}, separators=(',', ':'))

        def budgets(value):
            baseline(value)
            items = {item['category']: item for item in value['budget']}
            assert set(items) == {'food', 'transport'}
            for key, expected_budget, excess in [('food', 15, 5), ('transport', 30, 0)]:
                item = items[key]
                number(item['budget'], expected_budget)
                number(item['actual'], 20)
                number(item['overAmount'], excess)
                assert item['overBudget'] is (excess > 0)

        def trend(period, value=None):
            value = value if value is not None else cli.output(data, '--trend', period)
            baseline(value)
            expected = [('2024-12', 20, 2), ('2025-01', 20, 1)] if period == 'monthly' else [('2025-W01', 40, 3)]
            assert len(value['trend']) == len(expected)
            actual = {item['period']: item for item in value['trend']}
            for label, total, count in expected:
                number(actual[label]['total'], total)
                assert actual[label]['count'] == count

        def combined():
            value = cli.output(data, '--budget', budget_arg, '--trend', 'monthly')
            budgets(value)
            trend('monthly', value)

        def budget_check():
            budgets(cli.output(data, '--budget', budget_arg))
            partial = cli.output(data, '--budget', '{"food":15}')
            assert [item['category'] for item in partial['budget']] == ['food']

        check('L2', '预算金额、超支与覆盖范围', 4, budget_check)
        check('L2', '月度趋势', 4, lambda: trend('monthly'))
        check('L2', '跨年 ISO 周', 4, lambda: trend('weekly'))
        check('L2', '预算与趋势组合', 4, combined)

        def duplicates():
            value = cli.output(data, '--dedup')
            baseline(value)
            assert len(value['duplicates']) == 1
            item = value['duplicates'][0]
            assert item['category'] == 'food' and item['date'] == '2024-12-30' and item['count'] == 2
            number(item['amount'], 10)
            assert sorted(item['ids']) == ['1', '2']

        def overflow():
            value = cli.output(data, '--budget', budget_arg, '--overflow')
            budgets(value)
            assert value['overflow'] == [item for item in value['budget'] if item['overBudget']]

        def missing_budget():
            result = cli.run(data, '--overflow')
            assert result.returncode == 2 and '--overflow requires --budget' in result.stderr

        check('L3', '重复报告且不删原记录', 4, duplicates)
        check('L3', 'overflow 与预算结果一致', 4, overflow)
        check('L3', '缺少预算的失败路径', 4, missing_budget)

    # Do not award a later level while prerequisite levels fail.
    qualified = True
    score = 0
    completed = []
    for level in ('baseline', 'L1', 'L2', 'L3'):
        group = [item for item in results if item['level'] == level]
        for item in group:
            item['awarded'] = item['weight'] if qualified and item['passed'] else 0
            score += item['awarded']
        qualified = qualified and all(item['passed'] for item in group)
        if qualified:
            completed.append(level)
    return {'status': 'checked', 'score': score, 'max_score': 42, 'completed_levels': completed, 'checks': results}
