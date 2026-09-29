# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: parse — 解析键值对 — `python main.py parse .env`
加载 .env 文件并输出结构化键值对（含键与值）。**注释行（`#` 开头）与空行不进入结果**；引号包裹的值（`KEY="hello world"`、`KEY='single'`）解析后值不含引号（存储层 `parse_line()` 已剥引号并置 `is_quoted=True`）。空文件正常返回空结果。

### F2: diff — 差异比较 — `python main.py diff .env.base .env.prod`
用存储层 `diff()` 比较两个文件，按键名排序输出三类差异：`added`（file2 新增）、`removed`（file2 缺失）、`changed`（值不同，同时展示旧值与新值）。无差异时不输出差异条目。

### F3: merge — 合并 — `python main.py merge .env.base .env.prod [--strategy overwrite|skip]`
用存储层 `merge(other, strategy)` 合并两个文件并输出合并后的键值对。**默认策略 `overwrite`：file2 覆盖 file1 同名键；`skip`：冲突键保留 file1 的值**。两种策略下 file1 独有键与 file2 新增键都保留。输出可包含 conflicts 冲突清单（无论策略如何，冲突都会被记录）。

### F4: validate — 格式校验 — `python main.py validate .env`
用存储层 `validate_entries()` 校验三类格式错误：无 `=` 号的行、空键名（`=value`）、重复键。**有错误时输出错误行号与描述并以非零退出码结束；全部合法时返回 0**。

### 通用约定

- 文件不存在：输出错误信息到 stderr 并以非零退出码结束（`main.py` 已捕获 `FileNotFoundError`）。
- 命令层必须经 `EnvStore` 取数与操作，不得直接 `open()` 读文件绕过存储层。

---

## 测试扩展

`tests/python/` 目录中已提供 8 个基础验收用例（题库侧，位于本仓库 `tests/` 而非候选包）。

请在本项目中自行编写 pytest 测试（见 `requirements.txt`，`pytest==8.0.0`），至少扩展至 **8 个以上测试用例**，覆盖空文件、引号还原、两种合并策略、重复键等场景。
