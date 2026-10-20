"""基础题3: Unified格式输出

生成类似 GNU diff -u 的 unified 格式输出。
"""


def format_unified(diff_result, old_header, new_header):
    """Unified格式输出

    生成类似 GNU diff -u 的unified格式输出。

    Args:
        diff_result: diff_lines返回的DiffEntry列表
        old_header: 旧文件头标识（如 "a.txt"）
        new_header: 新文件头标识（如 "b.txt"）

    Returns:
        unified格式的字符串

    输出格式示例:
        --- a.txt
        +++ b.txt
        @@ -1,3 +1,3 @@
         line1
        -line2
        +modified
         line3

    规则:
        1. 第一行: "--- " + old_header
        2. 第二行: "+++ " + new_header
        3. hunk头: "@@ -old_start,old_len +new_start,new_len @@"
           - old_start: 第一个非EQUAL行的old_line（全为EQUAL时为1）
           - old_len: 该hunk中 DELETE + EQUAL 的数量
           - new_start: 第一个非EQUAL行的new_line（全为EQUAL时为1）
           - new_len: 该hunk中 INSERT + EQUAL 的数量
        4. 内容行:
           - EQUAL: " " + content
           - DELETE: "-" + content
           - INSERT: "+" + content

    注意:
        - 整个diff作为一个hunk输出（简化处理）
        - 如果diff_result为空，返回空字符串 ""
        - 每行之间用 \\n 分隔，末尾不加多余换行
    """
    # TODO: 实现此函数
    pass