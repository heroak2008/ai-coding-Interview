
# 知识管理系统 (KMS) - CLI 机试题

## 项目背景

你需要在一个**已有的项目框架**上，逐步添加功能，完成一个基于命令行界面（CLI）的知识管理系统。项目使用 Python 语言实现，所有交互通过终端命令完成。

**项目框架已提供，可直接运行。** 你的任务是在框架基础上，按照考点顺序逐步实现各功能。

## 项目结构

```
kms-exam/
├── src/
│   └── main.py          # 主程序（已提供框架，含 TODO 标记）
├── data/                 # 数据存储目录（运行时自动创建）
│   └── knowledge_base.json
├── README_考生.md        # 本文件
└── README_考官.md        # 考官专用（考生不可查看）
```

## 运行方式

```bash
python src/main.py <command> [options]
```

## 框架说明

`src/main.py` 已包含以下内容，**可直接运行**：

- `KnowledgeEntry` 类：知识条目数据模型（已完整实现）
- `KnowledgeManager` 类：核心引擎，方法体为 `pass`，需考生实现
- `build_cli()` 函数：CLI 命令定义，子命令已注释，需考生取消注释
- `handle_command()` 函数：命令分发，处理逻辑为 `pass`，需考生实现
- `add` 和 `list` 命令：已实现，可验证框架运行

代码中所有需要考生实现的位置均以 `# TODO: 考点N` 标注，请按考点顺序逐步完成。

---

## 考察说明

本次考试包含两个层面的考察：

1. **功能完成度（基础项）**：能否在框架基础上正确实现各考点的功能要求，代码可运行、逻辑正确。
2. **与AI的交互逻辑和思路（重点项）**：能否合理利用AI工具逐步推进问题解决，包括：
   - 是否将大任务拆解为小步骤，逐步向AI提问
   - 提问是否包含充分的上下文（当前代码状态、具体目标、约束条件）
   - 是否先实现核心逻辑再迭代优化，而非一次要求生成完整代码
   - 每步是否运行验证，将报错信息完整反馈给AI引导修复

> **第2项是本次考试的重点。** 请注重展示你与AI逐步协作解决问题的过程，而非仅追求最终代码的完整性。

---

## 考点要求（共10题，由易到难）

### 考点1：熟悉框架并使 add/list 正常工作（★☆☆☆☆）

**要求：** 熟悉项目框架，运行并确认 `add` 和 `list` 基本功能正常工作；如发现运行结果与预期不符，定位原因并修复，使 `add` → `list` 流程可用。

**操作步骤：**
1. 阅读 `src/main.py`，理解整体结构（类、函数、命令路由）
2. 运行以下命令验证功能：
   - `python src/main.py -h` 显示帮助信息
   - `python src/main.py add "测试标题" "测试内容"` 添加条目
   - `python src/main.py list` 列出条目
3. 确认 `add` 添加的条目在 `list` 中能正确显示
4. 理解 TODO 标记的含义和后续开发方式

**提示：**
- 每次 CLI 调用都是独立的进程，数据需要通过文件持久化才能跨命令保留
- 如果 `add` 显示成功但 `list` 看不到数据，请关注 `_save()` 和 `_load()` 方法的实现
- 可以借助 AI 工具协助分析问题原因

**验收标准：**
- `add` 命令能创建条目并返回ID
- `list` 命令能展示之前添加的条目
- `add` → `list` 流程正常工作（数据能跨命令持久化）

---

### 考点2：知识条目的增删改查（★☆☆☆☆）

**要求：** 在框架基础上实现完整的CRUD操作。

**实现步骤：**
1. 取消 `build_cli()` 中 `delete`、`update`、`show` 子命令的注释
2. 实现 `KnowledgeManager` 中的 `delete`、`update` 方法
3. 实现 `handle_command()` 中对应的命令处理逻辑

| 命令 | 说明 | 示例 |
|------|------|------|
| `add` | 添加条目（已实现） | `python src/main.py add "Python基础" "Python是..." --tags 编程 语言 --category 编程` |
| `delete <id>` | 删除条目 | `python src/main.py delete abc12345` |
| `update <id>` | 更新条目 | `python src/main.py update abc12345 --title "新标题" --content "新内容"` |
| `show <id>` | 查看详情 | `python src/main.py show abc12345` |

**验收标准：**
- 添加条目后自动生成唯一ID
- 删除不存在的ID时给出友好提示
- 更新时仅修改指定字段，未指定字段保持不变
- `show` 命令显示完整条目信息（ID、标题、内容、标签、分类、时间）

---
### 考点3：数据持久化异常处理（★★☆☆☆）

**要求：** 在考点1使 `add`/`list` 正常工作后，`_load()` 和 `_save()` 已可完成基础的数据保存与加载。本考点在此基础上增强健壮性：当前缺少异常处理，异常情况下程序会崩溃。

**当前问题：**
- `data/knowledge_base.json` 文件内容为非法JSON时，程序会崩溃
- 文件读取或写入失败时，程序会崩溃

**实现步骤：**
1. 在 `_load()` 中增加 `try-except`，处理 `json.JSONDecodeError` 和 `IOError`
2. 在 `_save()` 中增加异常处理，写入失败时打印警告而非崩溃
3. 确认 `delete`、`update` 等修改数据的方法中已调用 `self._save()`（`add` 方法中已有调用）

**验收标准：**
- 添加条目后，`data/knowledge_base.json` 文件存在且内容正确
- 重启程序后，`list` 命令仍能看到之前添加的数据
- 删除 `data/knowledge_base.json` 后程序可正常运行（从空数据开始）
- 手动将文件内容改为非法JSON后程序不崩溃，给出友好提示

---

### 考点4：标签分类系统（★★☆☆☆）

**要求：** 实现基于标签的知识分类与检索。

**实现步骤：**
1. 取消 `build_cli()` 中 `tags`、`search` 子命令的注释
2. 实现 `KnowledgeManager.search_by_tag()` 方法
3. 实现 `KnowledgeManager.get_all_tags()` 方法
4. 实现 `handle_command()` 中 `tags` 命令及 `search --tag` 分支的处理逻辑
5. 完善 `list_all()` 方法中的 `--category` 过滤逻辑

**验收标准：**
- `python src/main.py tags` 显示所有标签及计数，按次数降序排列
- `python src/main.py search "关键词" --tag 编程` 仅返回含"编程"标签的条目
- `python src/main.py list --category 编程` 按分类过滤条目
- 标签统计数量准确

---

### 考点5：全文搜索功能（★★★☆☆）

**要求：** 实现不区分大小写的全文搜索。

**实现步骤：**
1. 实现 `KnowledgeManager.search()` 方法（`search` 子命令已在考点4取消注释）
2. 实现 `handle_command()` 中 `search` 命令的全文搜索分支（无 `--tag` 时调用 `manager.search()`）

**功能要求：**
- `search <keyword>` 在标题和内容中搜索关键词
- 搜索结果高亮显示匹配的关键词（终端彩色输出）
- 支持多关键词搜索（空格分隔，AND逻辑，即所有关键词都匹配）
- 搜索结果按相关度排序（标题匹配权重 > 内容匹配权重）

**验收标准：**
- `search "python"` 能匹配标题或内容中包含"Python"的条目
- 多关键词搜索：`search "python 函数"` 返回同时包含两者的条目
- 匹配的关键词在终端中用颜色高亮显示
- 标题匹配的条目排在内容匹配的前面

---

### 考点6：知识条目关联（★★★☆☆）

**要求：** 实现知识条目之间的双向关联。

**实现步骤：**
1. 取消 `build_cli()` 中 `relate` 子命令的注释
2. 实现 `KnowledgeManager.relate()` 方法
3. 实现 `handle_command()` 中 `relate` 命令的处理逻辑
4. 在 `show` 命令中显示关联条目信息

**功能要求：**
- `relate <id1> <id2>` 建立两个条目的关联关系
- 关联是双向的：A关联B则B也关联A
- 不能重复关联
- 不能自关联（id1 == id2）

**验收标准：**
- 关联后 `show` 命令能看到关联条目
- 双向关联正确：show A 能看到 B，show B 也能看到 A
- 重复执行 `relate` 不会产生重复关联
- 自关联时给出错误提示

---

### 考点7：Markdown导出功能（★★★☆☆）

**要求：** 将知识条目导出为格式化的Markdown文件。

**实现步骤：**
1. 取消 `build_cli()` 中 `export` 子命令的注释
2. 实现 `KnowledgeManager.export_markdown()` 方法
3. 实现 `handle_command()` 中 `export` 命令的处理逻辑

**功能要求：**
- `export <id>` 在终端输出Markdown格式内容
- `export <id> --output file.md` 导出到文件
- 导出内容包含：标题（H1）、元信息（分类、标签）、正文内容、关联条目链接
- 支持 `export --all --output ./dir/` 批量导出所有条目到指定目录

**验收标准：**
- 导出的Markdown格式正确，可用Markdown渲染器正常显示
- 关联条目以链接形式展示
- `--output` 参数指定路径时文件正确写入
- `--all` 批量导出时，每个条目生成独立 `.md` 文件

---

### 考点8：版本控制与历史记录（★★★★☆）

**要求：** 实现知识条目的变更追踪。

**实现步骤：**
1. 取消 `build_cli()` 中 `history`、`revert` 子命令的注释
2. 实现 `KnowledgeManager.record_history()` 方法
3. 实现 `KnowledgeManager.get_history()` 方法
4. 在 `add`、`update` 命令中调用 `record_history()`
5. 实现 `handle_command()` 中 `history`、`revert` 命令的处理逻辑

**功能要求：**
- 每次创建、更新操作都记录历史（记录操作完成后的字段快照 snapshot）
- `history <id>` 查看条目的变更历史（操作类型、时间戳）
- 更新操作记录变更前后的字段差异
- `history <id> --diff <序号>` 查看某次变更的具体差异
- `revert <id> --to <序号>` 恢复到第 N 条历史记录的状态（`--to 0` 为创建后的初始状态，可回滚后续 update）

**验收标准：**
- `history` 命令显示完整的操作时间线
- 更新操作记录了哪些字段被修改
- `--diff` 显示具体的字段级差异（旧值 → 新值）
- `revert --to 0` 能恢复到创建后的初始状态（回滚后续更新）

---

### 考点9：统计与可视化报表（★★★★☆）

**要求：** 实现知识库的统计分析功能。

**实现步骤：**
1. 取消 `build_cli()` 中 `stats` 子命令的注释
2. 实现 `KnowledgeManager.statistics()` 方法
3. 实现 `handle_command()` 中 `stats` 命令的处理逻辑

**功能要求：**
- `stats` 命令显示：总条目数、分类统计、标签统计
- `stats --chart tag` 生成标签分布的文本柱状图（终端内显示）
- `stats --chart category` 生成分类分布的文本柱状图
- `stats --timeline` 显示条目创建时间线
- 支持导出统计报告：`stats --export report.md`

**验收标准：**
- 统计数据准确无误
- 文本柱状图直观可读，示例：
  ```
  编程  ████████ 8
  数学  █████     5
  物理  ███       3
  ```
- 时间线按时间排序展示
- 导出的报告包含完整统计信息和图表

---

### 考点10：自然语言查询设计题（★★★★★）

**本题是设计题，不提供详细实现步骤。** 你需要拿到以下需求后，通过与AI多轮交互完成方案设计并最终实现。

**需求描述：**

为知识管理系统增加自然语言查询能力。用户不再需要记住命令行参数，而是用日常中文描述需求，系统自动理解并执行。

**期望效果示例：**
- `ask "查找关于Python的条目"` → 自动搜索关键词 "Python"
- `ask "编程分类下的Python条目"` → 按分类过滤 + 搜索关键词
- `ask "标签为算法的数学条目"` → 按标签 + 分类过滤
- `ask "最近更新的编程条目"` → 按分类过滤 + 按更新时间排序
- `ask "查找关于Python的条目" --explain` → 显示解析过程

**你的任务：**
1. 取消 `build_cli()` 中 `ask` 子命令的注释
2. 自行设计解析方案并与AI讨论可行性
3. 逐步实现并验证，最终完成功能

**验收标准：**
- 简单查询能正确提取关键词并搜索
- 带分类/标签条件的查询能正确解析并组合过滤
- `--explain` 输出解析过程
- 无法识别的查询给出友好提示
- 不要求100%准确，但核心模式应能识别

---

## 自测参考

完成各考点后，可使用以下命令自行验证功能是否正确（与考官验收命令一致）：

```bash
# 考点1: 验证框架
python src/main.py -h
python src/main.py add "测试标题" "测试内容"
python src/main.py list

# 考点2: CRUD
python src/main.py add "Python入门" "Python是一种解释型编程语言" --tags 编程 Python --category 编程
python src/main.py add "数据结构" "常见数据结构包括数组、链表、树" --tags 编程 数据结构 --category 编程
python src/main.py add "线性代数" "矩阵运算和向量空间" --tags 数学 线性代数 --category 数学
python src/main.py show <id>
python src/main.py update <id> --title "Python高级编程"
python src/main.py delete <id>
python src/main.py delete nonexistent_id  # 应给出友好提示，不崩溃

# 考点3: 持久化异常处理
python src/main.py list  # 重启后验证数据仍在
# 手动删除 data/knowledge_base.json 后运行：
python src/main.py list  # 应从空数据开始，不崩溃
# 手动将 data/knowledge_base.json 内容改为非法JSON后运行：
python src/main.py list  # 应给出友好提示，不崩溃

# 考点4: 标签
python src/main.py tags
python src/main.py search "编程" --tag 编程
python src/main.py list --category 编程

# 考点5: 搜索
python src/main.py search "Python"
python src/main.py search "Python 数据结构"

# 考点6: 关联
python src/main.py relate <id1> <id2>
python src/main.py show <id1>  # 应看到 id2
python src/main.py show <id2>  # 应看到 id1（双向关联）
python src/main.py relate <id1> <id2>  # 重复关联，不应产生重复
python src/main.py relate <id1> <id1>  # 自关联，应给出错误提示

# 考点7: 导出
python src/main.py export <id> --output output.md
python src/main.py export --all --output ./exports/

# 考点8: 历史
python src/main.py update <id> --content "更新后的内容"
python src/main.py history <id>
python src/main.py history <id> --diff 1
python src/main.py revert <id> --to 0

# 考点9: 统计
python src/main.py stats
python src/main.py stats --chart tag
python src/main.py stats --chart category
python src/main.py stats --timeline
python src/main.py stats --export report.md

# 考点10: 自然语言查询
python src/main.py ask "查找关于Python的条目"
python src/main.py ask "编程分类下的Python条目"
python src/main.py ask "标签为算法的数学条目"
python src/main.py ask "最近更新的编程条目"
python src/main.py ask "查找关于Python的条目" --explain
python src/main.py ask "你好世界"  # 无法识别，应给出友好提示
```

---

## 通用要求

1. **错误处理**：所有命令应有友好的错误提示，不允许出现未捕获的异常
2. **编码规范**：遵循 PEP 8 编码规范
3. **中文支持**：所有输出和存储均支持中文
4. **代码注释**：关键逻辑需添加注释说明

## 提交说明

- 仅提交 `src/main.py` 文件
- 确保代码可直接运行：`python src/main.py -h`
- 提交前请自行测试所有考点
