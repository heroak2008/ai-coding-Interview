"""扩展测试 - 使用 unittest 框架（Python标准库）"""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.diff import diff_lines, DiffType
from src.html import format_html
from src.similarity import calculate_similarity


class TestFormatHtml(unittest.TestCase):
    """扩展题1: format_html 测试"""

    def test_basic_html(self):
        """基本HTML格式"""
        old = ["line1", "line2", "line3"]
        new = ["line1", "modified", "line3"]
        result = diff_lines(old, new)
        html = format_html(result)

        self.assertIn("<html>", html)
        self.assertIn("<body>", html)
        self.assertIn("<pre>", html)
        self.assertIn("</pre>", html)
        self.assertIn("</body>", html)
        self.assertIn("</html>", html)
        self.assertIn("color:red", html)
        self.assertIn("color:green", html)
        self.assertIn("line2", html)
        self.assertIn("modified", html)

    def test_all_equal(self):
        """全部相同 - 无颜色标注"""
        old = ["a", "b"]
        new = ["a", "b"]
        result = diff_lines(old, new)
        html = format_html(result)

        self.assertNotIn("color:red", html)
        self.assertNotIn("color:green", html)

    def test_empty_result(self):
        """空结果"""
        html = format_html([])
        self.assertEqual(html, "<html><body><pre></pre></body></html>")

    def test_html_escaping(self):
        """HTML转义"""
        old = ["a < b & c > d"]
        new = ["x < y & z > w"]
        result = diff_lines(old, new)
        html = format_html(result)

        self.assertIn("&lt;", html)
        self.assertIn("&gt;", html)
        self.assertIn("&amp;", html)

    def test_structure_order(self):
        """HTML标签结构完整"""
        old = ["line1", "line2"]
        new = ["line1", "line2"]
        result = diff_lines(old, new)
        html = format_html(result)

        p1 = html.find("<html>")
        p2 = html.find("<body>")
        p3 = html.find("<pre>")
        p4 = html.find("</pre>")
        p5 = html.find("</body>")
        p6 = html.find("</html>")

        self.assertLess(p1, p2)
        self.assertLess(p2, p3)
        self.assertLess(p3, p4)
        self.assertLess(p4, p5)
        self.assertLess(p5, p6)

    def test_span_tags(self):
        """每个entry生成span标签"""
        old = ["line1", "line2"]
        new = ["line1", "modified"]
        result = diff_lines(old, new)
        html = format_html(result)

        self.assertIn("<span>", html)
        self.assertIn("</span>", html)


class TestCalculateSimilarity(unittest.TestCase):
    """扩展题2: calculate_similarity 测试"""

    def test_identical(self):
        """完全相同"""
        old = ["line1", "line2", "line3"]
        new = ["line1", "line2", "line3"]
        sim = calculate_similarity(old, new)
        self.assertAlmostEqual(sim, 1.0)

    def test_completely_different(self):
        """完全不同"""
        old = ["a", "b", "c"]
        new = ["x", "y", "z"]
        sim = calculate_similarity(old, new)
        self.assertAlmostEqual(sim, 0.0)

    def test_partial_similarity(self):
        """部分相似"""
        old = ["a", "b", "c"]
        new = ["a", "x", "c"]
        sim = calculate_similarity(old, new)
        self.assertAlmostEqual(sim, 2.0 / 3.0, places=3)

    def test_both_empty(self):
        """都为空"""
        sim = calculate_similarity([], [])
        self.assertAlmostEqual(sim, 1.0)

    def test_one_empty(self):
        """一方为空"""
        old = ["a", "b", "c"]
        sim1 = calculate_similarity(old, [])
        self.assertAlmostEqual(sim1, 0.0)

        sim2 = calculate_similarity([], old)
        self.assertAlmostEqual(sim2, 0.0)

    def test_different_lengths(self):
        """不同长度"""
        old = ["a", "b", "c", "d", "e"]
        new = ["a", "b", "c"]
        sim = calculate_similarity(old, new)
        self.assertAlmostEqual(sim, 0.6)

    def test_single_match(self):
        """单行匹配"""
        sim = calculate_similarity(["same"], ["same"])
        self.assertAlmostEqual(sim, 1.0)

    def test_no_match(self):
        """单行不匹配"""
        sim = calculate_similarity(["old"], ["new"])
        self.assertAlmostEqual(sim, 0.0)

    def test_large_similarity(self):
        """高相似度"""
        old = ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j"]
        new = ["a", "b", "c", "d", "e", "f", "g", "h", "i", "x"]
        sim = calculate_similarity(old, new)
        self.assertAlmostEqual(sim, 0.9)


if __name__ == '__main__':
    unittest.main(verbosity=2)