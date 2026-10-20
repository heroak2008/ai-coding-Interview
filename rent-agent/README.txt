# 智找安居 · 马年省心办（租房 AI Agent）
打榜比赛参赛实现。判题器调用本服务 `POST /api/v1/chat`，Agent 通过判题器转发的
qwen 模型完成意图解析，其余全部本地确定性执行，仅依赖 Python 标准库（3.9+）。
## 架构
```
判题器 → POST /api/v1/chat
   │
   ├─ 1. 本地路由（0 次模型调用）：闲聊/追问"还有吗"/指代动作（租/退/下架）直接走模板
   ├─ 2. LLM 解析（唯一 1 次调用，≤950 token）：message → delta 增量槽位 JSON
   ├─ 3. Normalizer：delta 合并进会话槽位 → 归一化（区县/枚举/数字词/近地铁 800 米等）
   ├─ 4. 执行器：房源 API 全量拉取（page_size=10000）→ 本地二次过滤/排序/跨平台去重
   ├─ 5. Composer：条件镜像 + 模板合成 message，houses ≤ 5
   └─ 6. 响应：{"session_id","response","status","tool_results","timestamp","duration_ms"}
```
设计要点（详见 `docs/specs/2026-09-01-rental-agent-design.md`）：
- **token 即名次**：每轮只调 1 次模型，prompt 预算 950 token（单次时间片恒为 1）；
  超预算自动把 `last_results` 裁到 3 条重试一次，防止 O(轮数²) 膨胀。
- **delta 槽位协议**：模型只输出本轮新增/修改/清除，历史槽位存会话状态，轮数越多越省。
- **宁空勿凑**：查询命中 0 套时明确说"没有"，houses 返回空数组。
- **多轮状态机**：`last_results` 指代消解（第 N 套/房源 ID/条件匹配）、租后跟踪、
  "还有其他的吗" 在剩余 0 且总量 1 时回 "没有其他的了，只有这一套符合条件。"。
- **词表/模板外置**：全部词条在 `config/slots.json`，解析规则在 `config/system_prompt.txt`，
  应对 3 月 3 日用例集与需求变更只需改配置，不碰代码。
## 目录
```
agent/            服务端（main 启动、pipeline 编排、parser/normalizer/composer/houses）
config/           config.json、system_prompt.txt、slots.json
tests/            单元测试 + 公开用例端到端回放（进程内桩，不触真实接口）
tools/            replay.py（回放公开用例）、probe_api.py（真实环境只读冒烟）
docs/specs/       设计文档
公开用例.txt      官方公开用例
任务书.txt        官方计分规则
```
## 运行
解压包后（或仓库根目录）：
```powershell
# 环境初始化（校验 Python，纯标准库无需装依赖）：双击 setup.cmd
# 启动服务：双击 start.cmd，或任选其一：
start.cmd
python agent/main.py
uv run python agent/main.py
```
服务监听 `0.0.0.0:8191`（`GET /health` 可探活），环境变量 `AGENT_PORT` 可换端口。
停止：双击 `stop.cmd`，按端口 + 命令行双重查找并结束残留进程。
环境变量可覆盖配置：`AGENT_USER_ID`、`HOUSE_API_BASE`、`AGENT_PORT`、`AGENT_HOST`。
## 日志（每次启动独立成文件）
每次启动按时间戳新建一对日志，互不追加、多次打榜天然隔离：
```
logs\agent-20260902-155021.log     # 全量运行日志（模型 usage、查询参数、放宽重试）
logs\rounds-20260902-155021.jsonl  # 逐轮留痕（消息/槽位/返回房源/回复原文/耗时）
```
复盘分析自动选取最新一次运行：
```powershell
uv run python tools/analyze_rounds.py                # 分析最新日志
uv run python tools/analyze_rounds.py 12:24 15:14    # 限定时间窗
uv run python tools/analyze_rounds.py "" "" 20260902-122000   # 显式指定某次运行
```
## 测试
```powershell
uv run python -m unittest discover -s tests     # 单元测试 + 公开用例逐轮回放
```
## 打包
```powershell
.\package.ps1              # 跑测试 → dist\rental-agent-<时间戳>.zip → 解包离线冒烟自检
.\package.ps1 -IncludeDev  # 额外带 tests/ 与 tools/ 全量（内部交流用）
```
分发包内含运行必需部分（agent/、config/、start/stop、README、设计文档、requirements.txt），
不含测试、日志与官方题面；其余为本仓库开发用文件。
## 打榜前检查清单
1. **user_id**：任意非空标识即可（接口实测不校验身份，占位值也能跑通）；
   建议填个人工号，便于与他人的房源数据隔离排查。
2. **真实环境冒烟**（只读）：
   ```powershell
   python tools/probe_api.py <比赛工号>
   ```
   预期打印房源字段样例与一次查询统计，确认接口连通、字段名无变化。
3. **起服务回放**：
   ```powershell
   python agent/main.py            # 窗口 1
   python tools/replay.py 公开用例.txt   # 窗口 2，逐轮 PASS/FAIL
   ```
4. **抽查日志**：`logs/` 下确认每轮模型调用 usage.total_tokens ≤ 950、
   `duration_ms` 中本地耗时 < 5s。
## 关键配置项（config/config.json）
| 键 | 默认 | 说明 |
|---|---|---|
| agent_port | 8191 | 判题器回调端口（AGENT_PORT 可覆盖） |
| user_id | — | 房源 API 的 X-User-ID 头，任意非空标识均可（实测不校验） |
| model_port | 8888 | 判题器转发模型端口（model_ip 每轮从请求里取） |
| max_houses | 5 | 响应 houses 上限（题目红线） |
| fetch_page_size | 10000 | 一次全量拉取后本地过滤 |
| prompt_token_budget | 950 | 单次调用 token 红线（超则裁剪重试） |
## 反作弊红线
代码与配置中不含任何用例原句、期望房源 ID、期望回复字面量；一切词表、模板、
few-shot 均来自 `config/` 与通用规则。测试桩数据中的 ID 仅为测试夹具。