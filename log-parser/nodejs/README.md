# Log Parser — Node.js 候选工程

补全日志解析 CLI 的四个命令：parse、stats、errors、timeline。需求与边界见本工程 [FEATURES.md](FEATURES.md)。模型、存储层和 CLI 参数解析已提供，业务命令保留 TODO。

## 独立运行

需要 Node.js 18+，只使用标准库。无需 npm install、Python、Java、Git、数据库或外部服务。将整个 `nodejs/` 复制到任意目录即可运行。

Windows 可双击 `setup.cmd` 校验环境。在本工程目录执行：

```text
node index.js --help
npm test
node index.js parse sample-data/app.log
node index.js stats sample-data/app.log --level error
node index.js errors sample-data/app.log --pattern "Login failed" --limit 1
node index.js timeline sample-data/app.log --interval 1m
```

没有 npm 时可直接执行 `node --test`。帮助与已有层测试应通过，四个业务命令在实现前仍输出 TODO。

## 目录与任务

```text
index.js                   CLI 入口与参数校验
models/log.js              已有模型
storage/logstore.js        已有读取、解析与辅助方法
commands/parse.js          四个待实现命令
sample-data/app.log        本地公开样例
tests/environment.test.js  已有层环境检查
FEATURES.md                功能要求
setup.cmd / setup.ps1      Windows 环境检查
```

在 `tests/parse.test.js` 编写至少 8 个业务测试，用 node:test 和 node:assert 验证输出与错误路径。默认 pattern、归一化和时间桶接口请阅读已有代码。

提交完整工程、测试、FEATURES 完成状态，并在此记录 AI Usage：工具、任务拆解、关键提示词、人工审查和实际验证结果。
