# 记账追踪器 (Expense Tracker) - CLI 机试题

## 项目背景

你需要在一个**已有的项目框架**上，逐步添加功能，完成一个基于命令行界面（CLI）的记账追踪器。项目使用 Python 语言实现，所有交互通过终端命令完成。

**项目框架已提供，可直接运行。** 你的任务是在框架基础上，按照考点顺序逐步实现各功能。

## 项目结构

```
expense-tracker/
├── src/
│   └── main.py          # 主程序（已提供框架，含 TODO 标记）
├── data/                 # 数据存储目录（运行时自动创建）
│   └── expenses.json
├── README_考生.md        # 本文件
└── README_考官.md        # 考官专用（考生不可查看）
```

## 运行方式

```bash
python src/main.py <command> [options]
```

## 框架说明

`src/main.py` 已包含以下内容，**可直接运行**：

- `ExpenseEntry` 类：支出条目数据模型（已完整实现）
- `ExpenseTracker` 类：核心引擎，方法体为 `pass`，需考生实现
- `build_cli()` 函数：CLI 命令定义，子命令已注释，需考生取消注释
- `handle_command()` 函数：命令分发，`add`/`list` 已实现，其余为 `pass`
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
   - `python src/main.py add 35.5 餐饮 --desc "午餐"` 添加支出
   - `python src/main.py list` 列出支出
3. 确认 `add` 添加的支出在 `list` 中能正确显示
4. 理解 TODO 标记的含义和后续开发方式

**提示：**
- 每次 CLI 调用都是独立的进程，数据需要通过文件持久化才能跨命令保留
- 如果 `add` 显示成功但 `list` 看不到数据，请关注 `_save()` 方法的实现是否完整
- 可以借助 AI 工具协助分析问题原因

**验收标准：**
- `add` 命令能创建支出条目并返回ID
- `list` 命令能展示之前添加的支出，并显示合计金额
- `add` → `list` 流程正常工作（数据能跨命令持久化）

---

### 考点2：支出的增删改查（★☆☆☆☆）

**要求：** 在框架基础上实现完整的CRUD操作。

**实现步骤：**
1. 取消 `build_cli()` 中 `delete`、`update`、`show` 子命令的注释
2. 实现 `ExpenseTracker` 中的 `delete`、`update` 方法
3. 实现 `handle_command()` 中对应的命令处理逻辑

| 命令 | 说明 | 示例 |
|------|------|------|
| `add` | 添加支出（已实现） | `python src/main.py add 35.5 餐饮 --desc "午餐" --tags 外卖` |
| `delete <id>` | 删除支出 | `python src/main.py delete abc12345` |
| `update <id>` | 更新支出 | `python src/main.py update abc12345 --amount 40.0 --desc "晚餐"` |
| `show <id>` | 查看详情 | `python src/main.py show abc12345` |

**验收标准：**
- 添加支出后自动生成唯一ID
- 删除不存在的ID时给出友好提示
- 更新时仅修改指定字段，未指定字段保持不变
- `show` 命令显示完整支出信息（ID、金额、分类、描述、标签、日期）

---

### 考点3：数据持久化异常处理（★★☆☆☆）

**要求：** 在考点1使 `add`/`list` 正常工作后，`_load()` 和 `_save()` 已可完成基础的数据保存与加载。本考点在此基础上增强健壮性：当前缺少异常处理，异常情况下程序会崩溃。

**当前问题：**
- `data/expenses.json` 文件内容为非法JSON时，程序会崩溃
- 文件读取或写入失败时，程序会崩溃

**实现步骤：**
1. 在 `_load()` 中增加 `try-except`，处理 `json.JSONDecodeError` 和 `IOError`
2. 在 `_save()` 中增加异常处理，写入失败时打印警告而非崩溃
3. 确认 `delete`、`update` 等修改数据的方法中已调用 `self._save()`（`add` 方法中已有调用）

**验收标准：**
- 添加支出后，`data/expenses.json` 文件存在且内容正确
- 重启程序后，`list` 命令仍能看到之前添加的数据
- 删除 `data/expenses.json` 后程序可正常运行（从空数据开始）
- 手动将文件内容改为非法JSON后程序不崩溃，给出友好提示

---

### 考点4：分类汇总与快捷别名（★★☆☆☆）

**要求：** 实现分类汇总统计和分类别名快捷输入功能。

**实现步骤：**
1. 取消 `build_cli()` 中 `categories`、`alias` 子命令的注释
2. 实现 `get_all_categories()`、`set_alias()`、`resolve_category()` 方法
3. 实现 `handle_command()` 中 `categories`、`alias` 命令的处理逻辑
4. 在 `add` 和 `list` 命令中支持别名解析（如输入"吃"自动识别为"餐饮"）

**功能要求：**
- `categories` 命令：显示所有分类及总金额，按金额降序排列
- `alias 吃 餐饮`：设置别名"吃"对应分类"餐饮"
- 添加支出时 `add 35 吃` 自动识别为"餐饮"分类
- `list --category 吃` 也能通过别名过滤

**验收标准：**
- `categories` 显示各分类总金额，降序排列
- 别名设置后持久化保存
- `add 35 吃` 自动归类到"餐饮"
- 别名和分类名都能用于过滤

---

### 考点5：日期范围查询与筛选（★★★☆☆）

**要求：** 实现按日期范围筛选支出记录。

**实现步骤：**
1. 取消 `build_cli()` 中 `search` 子命令的注释
2. 实现 `filter_by_date()` 方法
3. 完善 `list_all()` 中的日期范围过滤逻辑
4. 实现 `handle_command()` 中 `search` 命令的处理逻辑

**功能要求：**
- `list --start 2024-01-01 --end 2024-01-31` 查看指定日期范围的支出
- `list --start 2024-01-01` 查看某日期之后的支出
- `list --end 2024-06-30` 查看某日期之前的支出
- `search --category 餐饮 --start 2024-01-01 --end 2024-03-31` 组合筛选

**验收标准：**
- 日期范围过滤结果准确
- 支持只传起始或只传结束日期
- 日期格式不正确时给出友好提示
- 组合筛选（分类+日期）正确

---

### 考点6：预算设置与超支提醒（★★★☆☆）

**要求：** 实现分类月度预算管理，支出超预算时给出提醒。

**实现步骤：**
1. 取消 `build_cli()` 中 `budget` 子命令的注释
2. 实现 `set_budget()` 和 `check_budget()` 方法
3. 实现 `handle_command()` 中 `budget` 命令的处理逻辑
4. 在 `add` 命令中增加超支检查

**功能要求：**
- `budget 餐饮 --set 1000` 设置餐饮月度预算为1000元
- `budget 餐饮 --check` 查看预算使用情况
- 添加支出后如果超预算，打印提醒：`[!] 提醒: 餐饮本月已超预算 (¥1050.0/¥1000.0)`

**验收标准：**
- 预算可以正确设置和持久化
- `--check` 显示已支出、预算、剩余金额
- 超预算时 `add` 命令输出提醒信息
- 未设置预算的分类不提醒

---

### 考点7：数据导入与导出（★★★☆☆）

**要求：** 实现支出数据的CSV导出和导入功能。

**实现步骤：**
1. 取消 `build_cli()` 中 `export`、`import` 子命令的注释
2. 实现 `export_csv()` 和 `import_csv()` 方法
3. 实现 `handle_command()` 中 `export`、`import` 命令的处理逻辑

**功能要求：**
- `export --format csv --output expenses.csv` 导出为CSV文件
- `import expenses.csv` 从CSV文件导入支出记录
- 导入时跳过格式错误的行，统计成功/失败数量
- 支持按分类和日期范围过滤后导出

**验收标准：**
- CSV 格式正确：`日期,分类,金额,描述,标签`
- 导入后数据正确添加，可通过 `list` 验证
- 格式错误的行被跳过，输出成功/失败统计
- 导出再导入数据一致

---

### 考点8：周期性支出管理（★★★★☆）

**要求：** 实现周期性支出（如月租、订阅费）的自动记录功能。用户定义一笔周期性支出后，运行生成命令时系统自动为到期的周期创建实际支出记录。

**实现步骤：**
1. 取消 `build_cli()` 中 `recurring` 子命令的注释
2. 实现 `add_recurring()`、`generate_recurring()`、`list_recurring()` 方法
3. 实现 `handle_command()` 中 `recurring` 命令的处理逻辑

**功能要求：**

| 命令 | 说明 | 示例 |
|------|------|------|
| `recurring --add` | 添加周期性支出定义，起始日期默认为当天 | `recurring --add --category 房租 --amount 3000 --freq monthly --desc "月租"` |
| `recurring --list` | 列出所有周期性支出定义（含分类、金额、频率、起始日期、上次生成月份） | `recurring --list` |
| `recurring --generate` | 为所有到期的周期性支出生成实际支出记录 | `recurring --generate` |

**到期与去重规则（关键）：**
- **到期定义**：对于 `monthly` 频率，若当前自然月（如 2024-06）尚未为该定义生成过记录，则视为到期
- **生成记录的日期**：为运行 `--generate` 当天的日期
- **去重**：同一自然月内多次运行 `--generate`，不会为同一周期性支出定义重复生成记录
- **跨月生成**：若上次生成在 2024-06，到 2024-07 再次运行 `--generate` 时应生成新记录
- 频率支持 `monthly`（每月）；`weekly`（每周）为可选扩展

**验收标准：**
- 周期性支出定义可持久化保存（与普通支出分开存储）
- `recurring --add` 后 `recurring --list` 能看到该定义
- `recurring --generate` 为到期项生成支出记录，生成的记录可通过 `list` 查看
- 同一自然月内多次 `--generate` 不重复生成
- 跨月后再次 `--generate` 能生成新周期的记录

---

### 考点9：消费趋势分析（★★★★☆）

**要求：** 实现支出数据的环比/同比趋势分析。

**实现步骤：**
1. 取消 `build_cli()` 中 `trend` 子命令的注释
2. 实现 `trend_analysis()` 方法
3. 实现 `handle_command()` 中 `trend` 命令的处理逻辑

**功能要求：**
- `trend` 显示最近6个月的消费趋势
- `trend --months 12` 分析最近12个月
- 输出包含：月度环比变化率、各分类月度趋势、支出最高分类及占比
- `trend --export report.md` 导出趋势分析报告

**验收标准：**
- 月度环比计算正确（本月 vs 上月变化率）
- 分类趋势数据准确
- 趋势报告格式清晰可读
- 示例输出：
  ```
  2024-06  ¥1850.00  ↑12.3% (上月¥1647.50)
  2024-07  ¥1320.00  ↓28.6% (上月¥1850.00)
  ```

---

### 考点10：智能记账设计题（★★★★★）

**本题是设计题，不提供详细实现步骤。** 你需要拿到以下需求后，通过与AI多轮交互完成方案设计并最终实现。

**需求描述：**

为记账追踪器增加智能记账能力。用户不再需要按格式输入命令，而是用日常中文描述一笔支出，系统自动解析金额、分类、日期等信息并添加记录。

**期望效果示例：**
- `smart "35 午餐"` → amount=35, desc="午餐"
- `smart "昨天午饭花了35"` → date=昨天, amount=35, desc="午饭"
- `smart "打车120"` → amount=120, category="交通", desc="打车"
- `smart "前天买书花了88" --explain` → 显示解析过程

**你的任务：**
1. 取消 `build_cli()` 中 `smart` 子命令的注释
2. 自行设计解析方案并与AI讨论可行性
3. 逐步实现并验证，最终完成功能

**验收标准：**
- "金额+描述"格式能正确解析
- "昨天/今天/前天"等日期词能正确转换为日期
- "花了/用了"等动词能正确识别金额
- `--explain` 输出解析过程
- 无法解析时给出友好提示

---

## 自测参考

完成各考点后，可使用以下命令自行验证功能是否正确（与考官验收命令一致）：

```bash
# 考点1: 验证框架
python src/main.py -h
python src/main.py add 35.5 餐饮 --desc "午餐" --tags 外卖
python src/main.py list

# 考点2: CRUD
python src/main.py add 120.0 交通 --desc "打车" --tags 出行
python src/main.py add 299.0 娱乐 --desc "电影票" --tags 电影 周末
python src/main.py show <id>
python src/main.py update <id> --amount 45.0 --desc "晚餐"
python src/main.py delete <id>
python src/main.py delete nonexistent_id  # 应给出友好提示，不崩溃

# 考点3: 持久化异常处理
python src/main.py list  # 重启后验证数据仍在
# 手动删除 data/expenses.json 后运行：
python src/main.py list  # 应从空数据开始，不崩溃
# 手动将 data/expenses.json 内容改为非法JSON后运行：
python src/main.py list  # 应给出友好提示，不崩溃

# 考点4: 分类与别名
python src/main.py categories
python src/main.py alias 吃 餐饮
python src/main.py add 35 吃 --desc "早餐"
python src/main.py list --category 吃
python src/main.py list --category 餐饮  # 分类名也能过滤

# 考点5: 日期范围
python src/main.py list --start 2024-01-01 --end 2024-12-31
python src/main.py list --start 2024-06-01
python src/main.py list --end 2024-06-30  # 只传结束日期
python src/main.py search --category 餐饮 --start 2024-01-01 --end 2024-03-31
python src/main.py list --start invalid_date  # 日期格式错误，应给出友好提示

# 考点6: 预算
python src/main.py budget 餐饮 --set 1000
python src/main.py budget 餐饮 --check
python src/main.py add 1000 餐饮 --desc "聚餐"  # 累积超1000时应触发超支提醒
python src/main.py add 50 娱乐 --desc "游戏"  # 未设预算的分类，不应提醒

# 考点7: 导入导出
python src/main.py export --format csv --output expenses.csv
python src/main.py import expenses.csv  # 导出再导入，验证数据一致
# 手动在CSV中添加一行格式错误的数据后导入：
python src/main.py import expenses_with_errors.csv  # 应跳过错误行，输出成功/失败统计

# 考点8: 周期性支出
python src/main.py recurring --add --category 房租 --amount 3000 --freq monthly --desc "月租"
python src/main.py recurring --list
python src/main.py recurring --generate  # 生成当月记录
python src/main.py recurring --generate  # 同月再次运行，不应重复生成
# 模拟跨月（修改系统日期或手动修改上次生成月份后）：
python src/main.py recurring --generate  # 跨月后应生成新记录

# 考点9: 趋势分析
python src/main.py trend
python src/main.py trend --months 12
python src/main.py trend --export trend_report.md

# 考点10: 智能记账
python src/main.py smart "35 午餐"
python src/main.py smart "昨天午饭花了35"
python src/main.py smart "打车120"
python src/main.py smart "前天买书花了88" --explain
python src/main.py smart "你好世界"  # 无法解析，应给出友好提示
```

---

## 通用要求

1. **错误处理**：所有命令应有友好的错误提示，不允许出现未捕获的异常
2. **编码规范**：遵循 PEP 8 编码规范
3. **中文支持**：所有输出和存储均支持中文
4. **金额格式**：金额统一保留2位小数，显示时加 ¥ 符号

## 提交说明

- 仅提交 `src/main.py` 文件
- 确保代码可直接运行：`python src/main.py -h`
- 提交前请自行测试所有考点
