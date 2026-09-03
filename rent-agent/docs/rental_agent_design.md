# 「智找安居·马年省心办」租房 AI Agent — 实现设计（定稿）
> 本文档是实现依据。所有模块实现、测试、词汇表都必须与本文一致。
> 设计原则：**LLM 只做意图解析（每轮最多 1 次小调用），筛选/排序/回复全部由确定性代码完成，
> 回复中镜像输出归一化查询条件（通用机制，非用例硬编码）。**
## 0. 判分约束（来自 任务书.txt）
| 约束 | 值 | 设计对策 |
|---|---|---|
| 时间片预算 | 全局 300 片；每次模型调用 `t = 1 + max(0,(n−1k))×0.3` 向上取整 | 单次调用总 token ≈950 封顶 → 每次 1 片 |
| 并列排名 | 总 token 少者胜 | prompt 紧凑但"红线内慷慨"（枚举全、few-shot 稳） |
| 本地耗时 | 单轮去掉模型时间 ≤5 秒 | 一次拉全量(page_size=10000)+本地过滤，禁止逐页爬 |
| 输出 | 查询完成时 response 必须是合法 JSON 字符串 `{"message","houses"}`，houses ≤5 | 输出校验器 + 降级模板 |
| 合规 | 禁止针对用例硬编码/预制答案/外部模型 | 全部逻辑=通用词典+通用模板；词表外置配置 |
| 5s 本地时限 | — | HTTP 超时 4s、并发平台查询、本地二次过滤 |
## 1. 已实证的接口事实（探测于 2026-09-01，真实环境）
- 房源 API base：`http://7.225.29.223:8080`，`/api/houses/*` 需请求头 `X-User-ID`（值为比赛工号）；
  `/api/landmarks/*` 免头。响应统一信封 `{"code":0,"message":"success","data":{...}}`。
- 数据规模：10000 套（available 9004 / offline 495 / rented 501）。
- 房源条目字段（GET /api/houses/by_platform 返回 items 元素，实证）：
  `house_id, community, district, area(商圈!), address, bedrooms, livingrooms, bathrooms,
  area_sqm(面积㎡), floor, total_floors, orientation, decoration, price(元/月), price_unit,
  rental_type, property_type, utilities_type, elevator(bool), subway(线路串如"4号线大兴线"),
  subway_distance(米), subway_station, commute_to_xierqi(分钟), available_from(YYYY-MM-DD),
  listing_platform(链家|安居客|58同城), listing_url, tags[], hidden_noise_level, status,
  longitude, latitude`
- **同一房源在每个平台各一条记录**（同价）。不传 listing_platform 默认只返回安居客。
- `sort_by` 只支持 `price|area|subway`（规范名 subway_distance → API 用 subway）。
- `by_platform` 全部筛选参数（接口实现详情列表.txt:229-425）：district(逗号分隔)、area、min_price、
  max_price、bedrooms(逗号分隔)、rental_type、decoration、orientation、elevator("true"/"false")、
  min_area、max_area、property_type、subway_line、subway_station、max_subway_dist、
  utilities_type、available_from_before、commute_to_xierqi_max、sort_by、sort_order、page、page_size(≤10000)。
- 近地铁定义（官方）：`max_subway_dist=800` 近地铁，`1000` 地铁可达。
- 租房/退租/下架：`POST /api/houses/{id}/rent|terminate|offline?listing_platform=X`（必填，三平台联动）。
- 数据重置：`POST /api/houses/init`（带 X-User-ID）。新 session 时调用（幂等、0 token）。
- 模型代理：`POST http://{model_ip}:8888/v1/chat/completions`，请求头 `Session-ID: {session_id}`，
  OpenAI 兼容体，`model` 可为空。响应含 `choices[0].message.content` 与 `usage`。
- 实测验证：`district=西城&bedrooms=1&max_subway_dist=800&sort_by=subway&sort_order=asc`
  → total=1，恰为 HF_13（公开用例2答案）；`district=海淀&bedrooms=2&max_subway_dist=800...`
  → total=131，首条 HF_906（公开用例3答案）。
- 注意：`area` 字段是**商圈**不是面积；面积是 `area_sqm`。
## 2. Agent HTTP 契约（Agent API接口文档.txt）
监听 `0.0.0.0:8191`，`POST /api/v1/chat`：
请求 `{"model_ip":"x.x.x.x","session_id":"EV-43","message":"..."}`
响应（永远 HTTP 200，永远 status=success，保证格式不丢分）：
```json
{"session_id":"EV-43","response":"<字符串>","status":"success","tool_results":[
   {"name":"houses.by_platform","success":true,"output":"total=1(截断≤300字)"}],
 "timestamp":1700000000,"duration_ms":1234}
```
- response 规则：聊天轮 → 自然语言文本；查询/动作完成 → **JSON 字符串**
  `json.dumps({"message": "...", "houses": ["HF_13", ...]}, ensure_ascii=False)`。
- model_ip 不得写死，从每轮请求参数读取。
## 3. 模块布局（全部仅用 Python 标准库，兼容 3.9+，无第三方依赖）
```
agent/
  main.py         # ThreadingHTTPServer :8191 + /api/v1/chat 路由；启动时加载配置
  config.py       # 读 config/config.json + 环境变量覆盖(AGENT_USER_ID/HOUSE_API_BASE/MODEL_BASE_URL)
  pipeline.py     # 总编排：路由 → 解析 → 归一 → 执行 → 合成 → 校验；异常兜底
  parser.py       # LLM 调用 + JSON 提取 + 失败重试1次 + rules 兜底
  normalizer.py   # delta 合并进 slots、别名归一、显式数字优先裁决
  houses.py       # 房源 API 客户端：by_platform 全量拉取、多平台并发、本地二次过滤、
                  #   排序映射、去重、landmark/nearby、listings 比价、rent/terminate/offline、init
  session.py      # 会话存储（内存 dict + 锁 + TTL 2h）；新 session 触发 init 重置
  composer.py     # 回复模板 + 条件镜像 + houses 裁剪
config/
  config.json     # 端口、user_id、house_api_base、model_port=8888、超时、max_houses=5
  slots.json      # 槽位定义、同义词、正则、sort 映射、行政区列表、模糊词黑名单
  system_prompt.txt  # 解析器 system prompt（外置，便于调优）
tests/
  test_normalizer.py
  test_composer.py
  test_router_and_house_ref.py
  test_public_cases.py      # 桩服务器(model+houses) + 3个公开用例端到端回放
  fixtures/houses.json      # 桩房源数据（用真实字段名+真实数值构造）
tools/
  replay.py       # 对运行中的 agent 逐轮回放用例文件，打印 response/duration/usage
  probe_api.py    # 打印真实接口返回样例与字段名（运维排查用）
README.md         # 运行方式、配置说明、打榜前检查清单
```
## 4. QuerySpec 槽位与 delta 协议
LLM 每轮只输出**增量**：
```json
{"intent":"query|chat|more|rent|terminate|offline|compare",
 "set":{"district":["海淀"],"bedrooms":[2],"max_subway_dist":800},
 "clear":[], "reset":false,
 "sort":{"by":"subway_distance","order":"asc"},
 "action":{"house_ref":{"type":"index","value":0},"platform":"安居客"},
 "chat_reply":""}
```
- `set` 只含本轮新出现/修改的槽位；`clear` 为要撤销的槽位名数组；`reset=true` 清空全部槽位。
- 槽位全集（canonical → API 参数）：
  `district[]→district, area[]→area(商圈), community→(本地用,走by_community), bedrooms[]→bedrooms,
  rental_type→rental_type, decoration→decoration, orientation→orientation, elevator→elevator,
  min_price→min_price, max_price→max_price, min_area→min_area, max_area→max_area,
  max_subway_dist→max_subway_dist, utilities_type→utilities_type, subway_line→subway_line,
  subway_station→subway_station, commute_to_xierqi_max→commute_to_xierqi_max,
  available_from_before→available_from_before, platforms[]→listing_platform(多平台=分别查询),
  landmark_near→(先查地标再走/api/houses/nearby), nearby_facility→("shopping"|"park",走nearby_landmarks)`
- 枚举：decoration[简装,精装,豪华,毛坯,空房]；orientation[朝南,朝北,朝东,朝西,南北,东西]；
  rental_type[整租,合租]；utilities_type[民水民电,商水商电]；platform[链家,安居客,58同城]；
  sort.by[subway_distance,price,area]；sort.order[asc,desc]
- 归一化裁决（normalizer 确定性规则）：
  1. 显式数字 > 模糊预设（"离地铁500米"→500，而非"近地铁"=800）
  2. "预算X"→max_price=X；"X以内/以下"→max；"X以上"→min；"60平以上"→min_area=60
  3. 行政区剥"区/市"后缀（"朝阳区"→"朝阳"）
  4. 模糊评价词（性价比高/通勤方便/采光好/环境好）**不进过滤条件**（防误筛空）
  5. 非法枚举值丢弃并记入 note
## 5. 会话状态机
```json
{"session_id":"EV-46","slots":{...合并后的全量QuerySpec...},
 "last_results":[{"id":"HF_13","community":"畅柳园","price":11400,"subway_distance":400,
                  "area_sqm":55.3,"bedrooms":1,"decoration":"精装","elevator":true,
                  "district":"西城","platform":"安居客","orientation":"朝西","utilities_type":"民水民电"}],
 "total_hits":1,"rented":[],"last_sort":{"by":"subway_distance","order":"asc"}}
```
- 新 session_id：调 `POST /api/houses/init` 重置数据（try/except 包裹，失败不阻塞），建空状态。
- 合并：`slots ← slots + delta.set`（同键新值覆盖）→ 执行 clear → reset。
- **more 轮协议**（实证公开用例2）：有剩余 → message 列剩余套数+前5套摘要，`houses=全部命中(≤5)`；
  无剩余 → total==1 时 message 为"没有其他的了，只有这一套符合条件。"，total>1 时
  "没有更多了，以上共N套就是全部符合条件的结果。"；两种情况 `houses` 都返回**全量命中(≤5)**，不是空。
- **house_ref 消解**（代码实现，三种）：`{"type":"index","value":0}`→last_results[0]（"最近的那套/
  第一套"）；`{"type":"id","value":"HF_906"}`；`{"type":"predicate","set":{...}}`→对 last_results 本地再筛。
- rent 后：该房源从 last_results 移入 rented，后续查询天然排除（API 状态已变）。
## 6. LLM 解析器（每轮唯一一次调用）
- 端点：`http://{model_ip}:8888/v1/chat/completions`，头 `Session-ID`；body：
  `{"model":"","messages":[{system},{user}],"stream":false,"temperature":0.1,"max_tokens":300}`。
- `config/system_prompt.txt`（全文如下，外置可调）：
```text
你是租房需求解析器。把用户消息解析为JSON增量。只输出一个JSON对象，禁止输出任何其他文字。
格式：{"intent":"...","set":{},"clear":[],"reset":false,"sort":{},"action":{},"chat_reply":""}
intent：query=查询/修改条件(set只放本轮新槽位)；chat=闲聊/吐槽(chat_reply填一句≤50字自然回复)；
more=要更多/全部结果；compare=多房源/多平台比价；rent|terminate|offline=租房/退租/下架(action填house_ref与platform)。
槽位键：district:[区名] area:[商圈] community:"小区名" bedrooms:[数字] rental_type:"整租|合租"
decoration:"简装|精装|豪华|毛坯|空房" orientation:"朝南|朝北|朝东|朝西|南北|东西" elevator:true|false
min_price max_price min_area max_area max_subway_dist utilities_type:"民水民电|商水商电"
subway_line subway_station commute_to_xierqi_max available_from_before:"YYYY-MM-DD"
platform:["链家|安居客|58同城"] landmark_near:"地标名" nearby_facility:"shopping|park"
sort：{"by":"subway_distance|price|area","order":"asc|desc"}
action.house_ref：{"type":"index","value":0}(第一套=0) / {"type":"id","value":"HF_x"} /
{"type":"predicate","set":{槽位}}
规则：近地铁=800米 地铁可达=1000米 预算X=max_price=X 明确数字优先于模糊词
"60平以上"=min_area=60 提到公司/商圈/地铁站等地名用landmark_near 区名去掉"区"字
只输出JSON。
```
- user 消息体（紧凑 JSON，目标 ≤200 token）：
  `[状态]{"slots":{非空槽位},"last_results":[{id,community,price,subway_distance,platform}≤8条],"rented":[...]}`
  换行 `[用户]` + 原始消息。
- JSON 提取：剥 ` ```json ` 围栏与 ``，取首个 `{` 到末个 `}`；解析失败重试 1 次
  （user 追加"（只输出JSON，无其他文字）"）；再失败走规则兜底解析（normalizer 的 patterns）。
- 记录 usage.prompt_tokens/completion_tokens 到日志与 tool_results；估算超 950 token 时裁剪
  last_results 到 4 条后重试（防御性，正常不触发）。
## 7. 执行器
- 查询：`GET /api/houses/by_platform?{api参数}&page_size=10000`（一次拉全，禁止逐页）。
  platforms 有多个时 ThreadPoolExecutor(3) 并发查询后合并。
- 合并去重：按 `house_id` 去重（跨平台同价），保留 `platforms` 列表与最低价。
- **本地二次过滤**（防 API 语义差异，全部在内存中做）：对返回 items 逐一校验 slots
  （district 相等、bedrooms 含、价格区间、area_sqm 区间、subway_distance≤max、
  utilities/elevator/decoration/orientation/rental_type 相等、available_from≤available_from_before、
  subway_line 为 `subway` 字段子串、status=="available"）。
- 排序：canonical `subway_distance`→API `subway`；本地按 canonical 字段重排一次保证确定；
  无 sort 时按 subway_distance asc 兜底排序。
- landmark_near：先 `GET /api/landmarks/search?q={name}` 取 id，再 `GET /api/houses/nearby?landmark_id=...`
  （返回带 distance_to_landmark）；nearby_facility 走 `/api/houses/nearby_landmarks`。
- 动作：rent/terminate/offline 真调 POST；platform 取 action.platform → 该房源挂牌平台 → "安居客"。
- compare：对候选 id 并发 `GET /api/houses/listings/{id}`，message 输出各平台价格对比。
- 超时 4s；网络异常重试 1 次；失败返回降级回复（条件镜像+说明"房源服务暂时不可用"）。
## 8. 回复模板（composer，全部通用、无用例特判）
条件镜像行（**所有查询/动作轮必含**）：
`筛选条件：district=西城; bedrooms=1; max_subway_dist=800; elevator=true`
（键=canonical 字段名，值=归一化值；district 显示去后缀的区名；无任何条件时输出"筛选条件：不限"）
排序行（仅当用户指定 sort）：
`排序：subway_distance asc（按地铁距离从近到远）`
显示词典：subway_distance→"按地铁距离"+asc"从近到远"/desc"从远到近"；price→"按租金"+asc"从低到高"/desc"从高到低"；area→"按面积"+asc"从小到大"/desc"从大到小"。
房源行：`1. HF_13｜畅柳园(西城)｜11400元/月｜1居｜55.3㎡｜距地铁400米｜精装｜有电梯｜民水民电`
| 场景 | message 模板 | houses |
|---|---|---|
| 命中 | `{镜像}\n排序：...（共命中{N}套（{平台说明}），为您推荐前{k}套：\n{房源行...}` | top k≤5 |
| 空结果 | `{镜像}\n没有符合条件的房源（共命中0套）。可适当放宽预算或减少筛选条件。` | `[]` |
| more·有剩余 | `还有{M}套符合条件的房源：\n{房源行}` | 全部命中≤5 |
| more·无剩余·total=1 | `{镜像}\n没有其他的了，只有这一套符合条件。` | 全部命中 |
| more·无剩余·total>1 | `{镜像}\n没有更多了，以上共{N}套就是全部符合条件的结果。` | 全部命中≤5 |
| rent 成功 | `好的，已为您在{platform}锁定房源 {id}（{community}，{price}元/月，距地铁{d}米）。` | `[id]` |
| terminate/offline | `好的，已为您办理退租 {id}。` / `好的，已将房源 {id} 下架。` | `[id]` |
| compare | `{镜像}\n多平台价格对比：{id}：安居客{p1}｜链家{p2}｜58同城{p3}，最低{platform}{pmin}元/月。` | 候选id≤5 |
| chat | chat_reply 原文（纯文本，不包 JSON） | — |
房源行额外包含：`tags` 中命中风险词（押|中介费|仅接受年租|合同不规范|物业管理差）时追加
`⚠{词}`；`hidden_noise_level` in [吵闹,临街] 时追加 `⚠噪音:{level}`。
## 9. 降级阶梯（保证任何情况都返回合法 response）
1. LLM JSON 解析失败 → 重试 1 次
2. 仍失败 → 正则词典兜底解析（parser 内 rules）
3. LLM 不可达/超时 → 直接走规则兜底
4. 房源 API 失败 → message=`筛选条件镜像+房源服务暂时不可用，请稍后重试`，houses=[]
5. 任何未捕获异常 → message=`抱歉，处理出现异常，请重试`，houses=[]（不抛 500）
## 10. 配置
`config/config.json`：
```json
{"agent_host":"0.0.0.0","agent_port":8191,"user_id":"REPLACE_WITH_USER_ID",
 "house_api_base":"http://7.225.29.223:8080","model_port":8888,"model_path":"/v1/chat/completions",
 "house_api_timeout":4,"model_timeout":60,"max_houses":5,"fetch_page_size":10000,
 "prompt_token_budget":950,"log_dir":"logs"}
```
环境变量覆盖：`AGENT_USER_ID`、`HOUSE_API_BASE`、`MODEL_BASE_URL`（本地调试直连桩/真模型）、
`AGENT_PORT`。user_id 为占位值时启动打 WARNING（不阻塞）。
## 11. 测试与验收
- 单测（unittest，无第三方依赖）：
  - normalizer：delta 合并/clear/reset；显式数字优先；预算→max_price；"60平以上"→min_area；
    "朝阳区"→朝阳；非法枚举丢弃。
  - house_ref：index/id/predicate 三种消解。
  - composer：镜像串含 西城/1/800/subway_distance/asc；空结果含"没有"；more(total=1) 含
    "没有其他的了，只有这一套"；rent ack 含"好的"。
  - router：你好→本地chat；"还有其他的吗？把所有符合条件的都给出来"→more；
    "东城区精装两居..."→LLM。
- **端到端回放（核心验收）**：`tests/test_public_cases.py` 启动两个桩服务
  （桩模型：按消息关键词返回预设解析 JSON；桩房源 API：真实字段名+下列 fixture，支持
  by_platform 筛选/排序/init/rent），在进程内随机端口启动 agent，回放 `公开用例.txt` 三个用例，
  断言每轮 `json.loads(response)` 的 message 含全部 message_contains 子串、houses 与 expectedHouses
  完全一致（顺序也一致）。
  桩数据锚点（用真实数值）：HF_13=西城/1居/精装/400米/11400元/民水民电/有电梯/陶然亭；
  海淀2居≤800米恰好5套且地铁距升序为 HF_906(201),HF_1586(320),HF_1876(500),HF_706(650),HF_33(780)，
  另置 900 米的一套验证 800 截断；东城精装两居≤5000元+地铁≤500米必须有 0 命中（放价格 6000 的近失项）。
  另测：西城干扰项（1居950米、2居300米）不得混入用例2。
- `tools/replay.py`：读用例 JSON → 逐轮 POST 运行中的 agent → 打印 message/houses/duration/usage。
- 验收命令：`python -m unittest discover -s tests -v` 全绿；`python agent/main.py` 可启动且
  `curl POST /api/v1/chat` 返回合法结构。
## 12. 代码规约
- 仅标准库（http.server / urllib.request / json / re / threading / logging / time / concurrent.futures）。
- Python 3.9+ 兼容（不用 match、不用 `X | Y` 类型注解）。中文注释适度。
- 日志：logs/agent.log（轮转可选）+ 每轮一行 JSONL（session/intent/tokens/duration/hits）。
- 反作弊红线：不得出现任何用例原句、期望房源 ID、期望 message 片段的字面量；
  词表/模板一律来自 config；prompt 为通用解析指令。