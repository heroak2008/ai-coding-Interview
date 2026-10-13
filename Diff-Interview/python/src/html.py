"""扩展题1: HTML格式输出

将差异结果以HTML格式输出，用颜色标注不同类型。
"""

from html import escape


def format_html(diff_result):
    """HTML格式输出

    将差异结果以HTML格式输出，用颜色标注不同类型。

    Args:
        diff_result: diff_lines返回的DiffEntry列表

    Returns:
        HTML格式的字符串

    输出格式:
        <html><body><pre>
        <span>line1</span>
        <span style="color:red">-line2</span>
        <span style="color:green">+modified</span>
        <span>line3</span>
        </pre></body></html>

    规则:
        1. 以 "<html><body><pre>" 开头
        2. 每个entry生成一行:
           - EQUAL:  <span>content</span>
           - DELETE: <span style="color:red">-content</span>
           - INSERT: <span style="color:green">+content</span>
        3. 以 "</pre></body></html>" 结尾

    注意:
        - 使用 html.escape() 对content进行HTML转义
          （& -> &amp;, < -> &lt;, > -> &gt;）
        - 如果diff_result为空，返回 "<html><body><pre></pre></body></html>"
        - 每行之间用 \\n 分隔
    """
    # TODO: 实现此函数
    pass