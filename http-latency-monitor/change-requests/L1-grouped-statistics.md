# L1 需求变更单：基础分组统计

> 第一关，所有候选人必做。只有 L1 样例、自测和基线回归全部通过后，才能继续 L2。

## 背景

使用者不再满足于全局统计，希望按 API 或目标服务查看时延分布。

## CLI 变更

为 `analyze` 增加可选参数：

```bash
python main.py analyze --input traffic.jsonl --group-by apiName
```

候选包中直接运行 `.\scripts\run-change.ps1`，脚本会分别验证 `apiName` 和 `target` 样例。

`--group-by` 只允许以下值，大小写敏感：

- `apiName`
- `target`

其他值必须写诊断信息到标准错误并使用非零退出码。省略该参数时，输出和基线保持兼容，不应出现 `groupBy` 或 `groups`。

## 统计规则

只对 `completed` 事务分组，非法和未匹配消息不进入任何组。

- `apiName`：使用请求中的已规范化 `apiName`。
- `target`：使用请求中的 `target`。
- 每组的 `avgMs` 仍四舍五入到小数点后 2 位。
- `groups` 按 `key` 的字符串升序排列，保证输出稳定。

## 输出变更

原有 `summary` 和 `transactions` 不变，并增加：

```json
{
  "groupBy": "target",
  "groups": [
    {
      "key": "pcf",
      "count": 2,
      "latency": {
        "minMs": 50,
        "maxMs": 150,
        "avgMs": 100.0
      }
    }
  ]
}
```

没有完成事务时，`groups` 是空数组。整数浮点值可以输出为 `1` 或 `1.0`。

## 验收清单

- [ ] `apiName`、`target` 两种分组键均正确
- [ ] 每组的事务数和 min/max/avg 正确
- [ ] 组顺序稳定
- [ ] 空事务得到空分组
- [ ] 非法分组键非零退出
- [ ] 不带新参数时所有基线测试通过
- [ ] 为新增逻辑补充测试

## 难度与时间

- 难度：L1 / 基础
- 闯关目标：建议在面试第 18 分钟前完整通过
- 定位：必做门槛；未通过 L1 不进入 L2
- 重点观察：快速理解既有事务模型、复用聚合逻辑、参数校验和回归意识
