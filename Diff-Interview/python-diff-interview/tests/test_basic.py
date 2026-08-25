"""基础测试 - 使用 unittest 框架（Python标准库）"""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.diff import diff_lines, DiffType, DiffEntry
from src.stats import get_diff_stats, DiffStats
from src.unified import format_unified
from src.words import diff_words


class TestDiffLines(unittest.TestCase):
    """基础题1: diff_lines 测试"""

    def test_identical(self):
        """相同代码 - 全部EQUAL"""
        old = ["line1", "line2", "line3"]
        new = ["line1", "line2", "line3"]
        result = diff_lines(old, new)

        self.assertEqual(len(result), 3)
        for entry in result:
            self.assertEqual(entry.type, DiffType.EQUAL)
        self.assertEqual(result[0].content, "line1")
        self.assertEqual(result[1].content, "line2")
        self.assertEqual(result[2].content, "line3")

    def test_basic_change(self):
        """基本修改 - 一行被替换"""
        old = ["line1", "line2", "line3"]
        new = ["line1", "modified", "line3"]
        result = diff_lines(old, new)

        self.assertEqual(len(result), 4)
        self.assertEqual(result[0].type, DiffType.EQUAL)
        self.assertEqual(result[1].type, DiffType.DELETE)
        self.assertEqual(result[2].type, DiffType.INSERT)
        self.assertEqual(result[3].type, DiffType.EQUAL)
        self.assertEqual(result[1].content, "line2")
        self.assertEqual(result[2].content, "modified")

    def test_pure_insert(self):
        """纯新增行"""
        old = ["line1", "line3"]
        new = ["line1", "line2", "line3"]
        result = diff_lines(old, new)

        self.assertEqual(len(result), 3)
        self.assertEqual(result[0].type, DiffType.EQUAL)
        self.assertEqual(result[1].type, DiffType.INSERT)
        self.assertEqual(result[2].type, DiffType.EQUAL)
        self.assertEqual(result[1].content, "line2")

    def test_pure_delete(self):
        """纯删除行"""
        old = ["line1", "line2", "line3"]
        new = ["line1", "line3"]
        result = diff_lines(old, new)

        self.assertEqual(len(result), 3)
        self.assertEqual(result[0].type, DiffType.EQUAL)
        self.assertEqual(result[1].type, DiffType.DELETE)
        self.assertEqual(result[2].type, DiffType.EQUAL)
        self.assertEqual(result[1].content, "line2")

    def test_empty_old(self):
        """旧文件为空"""
        new = ["line1", "line2"]
        result = diff_lines([], new)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].type, DiffType.INSERT)
        self.assertEqual(result[1].type, DiffType.INSERT)

    def test_empty_new(self):
        """新文件为空"""
        old = ["line1", "line2"]
        result = diff_lines(old, [])

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].type, DiffType.DELETE)
        self.assertEqual(result[1].type, DiffType.DELETE)

    def test_both_empty(self):
        """两者都为空"""
        result = diff_lines([], [])
        self.assertEqual(len(result), 0)

    def test_line_numbers(self):
        """行号正确性"""
        old = ["a", "b", "c"]
        new = ["a", "x", "c"]
        result = diff_lines(old, new)

        self.assertEqual(result[0].old_line, 1)
        self.assertEqual(result[0].new_line, 1)
        self.assertEqual(result[1].old_line, 2)
        self.assertEqual(result[1].new_line, 0)
        self.assertEqual(result[2].old_line, 0)
        self.assertEqual(result[2].new_line, 2)
        self.assertEqual(result[3].old_line, 3)
        self.assertEqual(result[3].new_line, 3)


class TestDiffStats(unittest.TestCase):
    """基础题2: get_diff_stats 测试"""

    def test_basic_stats(self):
        """基本统计"""
        old = ["line1", "line2", "line3"]
        new = ["line1", "modified", "line3"]
        result = diff_lines(old, new)
        stats = get_diff_stats(result)

        self.assertEqual(stats.added, 1)
        self.assertEqual(stats.deleted, 1)
        self.assertEqual(stats.unchanged, 2)

    def test_all_equal(self):
        """全部相同"""
        old = ["a", "b", "c"]
        new = ["a", "b", "c"]
        result = diff_lines(old, new)
        stats = get_diff_stats(result)

        self.assertEqual(stats.added, 0)
        self.assertEqual(stats.deleted, 0)
        self.assertEqual(stats.unchanged, 3)

    def test_all_different(self):
        """全部不同"""
        old = ["a", "b", "c"]
        new = ["x", "y", "z"]
        result = diff_lines(old, new)
        stats = get_diff_stats(result)

        self.assertEqual(stats.added, 3)
        self.assertEqual(stats.deleted, 3)
        self.assertEqual(stats.unchanged, 0)

    def test_empty_result(self):
        """空结果"""
        stats = get_diff_stats([])
        self.assertEqual(stats.added, 0)
        self.assertEqual(stats.deleted, 0)
        self.assertEqual(stats.unchanged, 0)


class TestFormatUnified(unittest.TestCase):
    """基础题3: format_unified 测试"""

    def test_basic_format(self):
        """基本格式"""
        old = ["line1", "line2", "line3"]
        new = ["line1", "modified", "line3"]
        result = diff_lines(old, new)
        output = format_unified(result, "a.txt", "b.txt")

        self.assertIn("--- a.txt", output)
        self.assertIn("+++ b.txt", output)
        self.assertIn("@@", output)
        self.assertIn(" line1", output)
        self.assertIn("-line2", output)
        self.assertIn("+modified", output)
        self.assertIn(" line3", output)

    def test_no_diff(self):
        """无差异"""
        old = ["line1", "line2"]
        new = ["line1", "line2"]
        result = diff_lines(old, new)
        output = format_unified(result, "a.txt", "b.txt")

        self.assertIn("--- a.txt", output)
        self.assertIn("+++ b.txt", output)

    def test_empty_result(self):
        """空结果"""
        output = format_unified([], "a.txt", "b.txt")
        self.assertEqual(output, "")

    def test_pure_insert(self):
        """纯新增"""
        old = ["line1"]
        new = ["line1", "line2"]
        result = diff_lines(old, new)
        output = format_unified(result, "a.txt", "b.txt")

        self.assertIn("+line2", output)
        self.assertIn(" line1", output)


class TestDiffWords(unittest.TestCase):
    """基础题4: diff_words 测试"""

    def test_basic_word_diff(self):
        """基本词差异"""
        result = diff_words("hello world foo", "hello bar foo")

        self.assertEqual(len(result), 4)
        self.assertEqual(result[0][0], DiffType.EQUAL)
        self.assertEqual(result[0][1], "hello")
        self.assertEqual(result[1][0], DiffType.DELETE)
        self.assertEqual(result[1][1], "world")
        self.assertEqual(result[2][0], DiffType.INSERT)
        self.assertEqual(result[2][1], "bar")
        self.assertEqual(result[3][0], DiffType.EQUAL)
        self.assertEqual(result[3][1], "foo")

    def test_identical_words(self):
        """完全相同"""
        result = diff_words("hello world", "hello world")

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0][0], DiffType.EQUAL)
        self.assertEqual(result[1][0], DiffType.EQUAL)

    def test_single_word_change(self):
        """单词修改"""
        result = diff_words("foo bar", "foo baz")

        self.assertEqual(len(result), 3)
        self.assertEqual(result[0][0], DiffType.EQUAL)
        self.assertEqual(result[1][0], DiffType.DELETE)
        self.assertEqual(result[2][0], DiffType.INSERT)

    def test_empty_lines(self):
        """空行"""
        result = diff_words("", "")
        self.assertEqual(len(result), 0)

    def test_all_different(self):
        """完全不同"""
        result = diff_words("a b", "c d")

        self.assertEqual(len(result), 4)
        self.assertEqual(result[0][0], DiffType.DELETE)
        self.assertEqual(result[1][0], DiffType.DELETE)
        self.assertEqual(result[2][0], DiffType.INSERT)
        self.assertEqual(result[3][0], DiffType.INSERT)


if __name__ == '__main__':
    unittest.main(verbosity=2)