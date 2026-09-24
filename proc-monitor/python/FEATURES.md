# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: inspect — 单进程指标详情 — `python main.py inspect 1001`
采集单个进程的资源指标（name/state/memory/fd/thread/uptime），按对齐表格输出；pid 不存在时输出错误并 `sys.exit(2)`。

### F2: top — 按指标排行 — `python main.py top 1001,1002,1004 --by memory --limit 2`
采集一组进程的指标，按 `--by` 指定的指标降序排行，输出对齐表格；`--limit` 截断前 N 项。**排序必须稳定**：指标值相同时按 pid 升序。

### F3: alerts — 阈值告警 — `python main.py alerts 1001,1002,1004 --mem 500 --fd 1000 --thread 50`
对每个进程检查是否超出给定阈值（`--mem`/`--fd``/`--thread`，单位与指标一致），超出的进程输出告警条目。**阈值比较含等号**：`value >= threshold` 即告警。多个阈值可同时给出；不传某阈值则该指标不检查。

### F4: summary — 一组进程总览 — `python main.py summary 1001,1002,1003,1004`
聚合输出：进程总数、按 state 分组计数、内存总量、fd 总量、线程总量。跳过不存在的 pid（不计入总数）。

### F5: stats — 指标分布统计 — `python main.py stats 1001,1002,1003,1004 --by memory`
对指定指标输出 count/min/max/mean（**输出标签固定使用英文 `count`/`min`/`max`/`mean`**）；值全部为 0 的进程（如僵尸进程）是否纳入统计由实现决定，但需在 FEATURES 标记。校验 `--by` 合法性（非法值 exit(2)）。

### F6: alerts 结构化输出 — `python main.py alerts 1001,1002,1004 --mem 500 --format json`
`alerts` 增加 `--format json` 选项，输出结构化 JSON（字段命名与 text 模式口径一致：`pid`/`metric`/`value`/`threshold`/`severity`）。`--format` 默认 `text`。

### F7: top --by cpu — CPU 排行（进阶） — `python main.py top 1001,1002 --by cpu`
`top --by` 新增 `cpu` 选项。CPU 使用率需**两次采样**：基线 `store.get_metrics()` 只返回瞬时累计 jiffies，候选人需在命令层自行间隔采样并计算 `(jiffies_diff * 1000 / hz) / interval_ms` 量级的百分比。注意 hz（`SC_CLK_TCK`，通常 100）。

### F8: inspect --watch N — 简单采样监控（进阶） — `python main.py inspect 1001 --watch 3`
`inspect` 增加 `--watch N` 选项，连续采样 N 次输出时间序列。禁止真实 `time.sleep` 以外的阻塞？不——允许短间隔 sleep，但需在输出中标注每次采样的时间戳。

---

## 测试扩展

`tests/conftest.py` 提供了 `FakeProcStore`（4 个固定进程：worker-a 正常 / worker-b fd 超限 / worker-c 僵尸 / worker-d 内存超限）和 `set_test_store()` 注入入口。

`tests/python/` 目录中已提供 4 个基础验收用例。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。

---

## 采集层说明

- 生产读真实 `/proc/[pid]/`；测试用 `FakeProcStore`（固定指标）
- 进程内注入：`set_test_store(FakeProcStore())`（pytest 单元测试）
- 子进程注入：环境变量 `PROC_MONITOR_FAKE=1`（acceptance 验收）
- 命令层统一 `from storage.procstore import store` 调用 `store.get_metrics(pid)` / `store.get_many(pids)`
