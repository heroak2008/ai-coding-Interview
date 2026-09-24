# 样例数据说明

## 数据来源

这些 JSONL 文件是固定场景生成的**合成 HTTP 消息元数据**，可视为抓包解析器的输出，而不是原始 pcap。使用结构化输入有三个目的：

1. 考生只关注关联、统计和需求变更，不需要学习 TLS 或 HTTP/2 帧解析；
2. 每次面试输入一致，测试可稳定复现；
3. 不携带真实用户、网络和认证信息。

`../scripts/internal/generate_fixture.py` 内置同样的固定场景，只向标准输出打印 JSONL。例如：

```bash
python ../scripts/internal/generate_fixture.py --scenario baseline
python ../scripts/internal/generate_fixture.py --scenario disorder
```

## 文件用途

| 文件 | 用途 | 关键预期 |
|---|---|---|
| `baseline.jsonl` | 基线演示 | 30 条消息；12 completed、4 unmatched、2 invalid；min=20、max=400、avg=150 |
| `grouped-statistics.jsonl` | L1 公开验证 | 包含多个 `apiName` 和 `target` |
| `slow-response.jsonl` | L2 公开验证 | 时延为 10、20、30、40、50、100、100ms |
| `disorder-timeout.jsonl` | L3 公开验证 | 乱序、重复 ID、迟到响应、未到期请求 |

`disorder-timeout.jsonl` 配合 `--timeout-ms 5000 --now-ms 10000` 使用，预期 2 completed、1 timedOut、1 unmatched、1 ignoredDuplicates、1 lateResponses。

这些文件由候选包中的 `scripts/verify_level.py` 用于公开验证，但不是完整测试集。黑盒评分器会动态生成相同契约、不同值的数据。

## 从实验室抓包扩展数据

如需要提高真实性，建议在隔离环境先将 pcap/TLS 解密结果转换为本题 schema，再只提交转换后的 JSONL。转换过程应：

- 重新生成 `messageId` 和 `requestId`；
- 把绝对时间改为从 0 开始的相对毫秒值；
- 把 URL 映射为无参数的抽象 `apiName`；
- 把 IP、FQDN、主机名映射为 `client`、`smf`、`pcf` 等虚构角色；
- 只保留状态码，删除 headers、body、token、Cookie；
- 删除 SUPI、GPSI、手机号、设备标识及任何可回溯真实用户或环境的信息。

不要把原始 pcap 作为本题输入或提交到仓库。
