# Log Parser 多语言验收与分发

更新日期：2026-10-23。

## 候选工程

| 语言 | 独立目录 | 环境 | 业务命令 |
|---|---|---|---|
| Python | `../python` | Python 3.10+，标准库 | 4 项 TODO |
| Node.js | `../nodejs` | Node.js 18+，标准库 | 4 项 TODO |
| Java | `../java` | JDK 17+，标准库 | 4 项 TODO |

每个语言目录均自带 README、FEATURES、公开样例、环境测试和 setup。只把选定语言目录交给候选人即可；不要复制本目录、题库侧 tests、面试官资料或参考测试代码。

Java 的 JDK 直接构建无需 Maven、Python 或第三方 jar。Maven/Wrapper 仅是候选人可选择的构建方式，首次使用它才需要下载 Maven 和插件。

辅助 API 对应关系：Python 使用 snake_case，Node.js/Java 使用 camelCase；Java 模型为 record，字段通过访问器方法读取。三版时间分桶保持同一墙钟时间含义，Node.js 明确按 UTC 解析，避免依赖机器时区。

## 同一套功能验收

以下命令从仓库根目录执行，最后一个参数替换为真实候选工程路径：

```powershell
python log-parser/auto-judgement/auto_score.py log-parser/python
python log-parser/auto-judgement/auto_score.py log-parser/nodejs
python log-parser/auto-judgement/auto_score.py log-parser/java
```

评分程序自动识别语言。三种语言共同使用 `tests/python/acceptance_test.py` 中的 7 条行为断言及可信夹具，由 `cli_runner.py` 启动实际候选程序。`tests/nodejs/acceptance_test.py`、`tests/java/acceptance_test.py` 仅为便捷入口，复用相同用例。

面试官工具需要 Python；运行 Node.js/Java 候选程序本身不需要 Python。Java 验收直接将源码编译到临时目录后执行，不依赖候选项目的 Maven 日志、旧 class 文件或可修改的测试脚本。

静态原始 11 + 动态 5 = 16，归一化为自动建议 42 分；人工部分沿用通用 58 分。测试计数支持 Python assert/unittest、Node.js node:test+assert、Java 命名测试方法+显式检查；静态分只作辅助证据，不代替功能完成判断。

## 本轮实际验证

- 三个语言工程分别复制到带空格的临时目录，脱离原题库运行帮助和环境测试，均通过。
- 三个未作答骨架均为 0/7 功能验收，不会把 TODO 输出当成完成。
- 只在临时副本中注入独立参考实现，三种语言均通过相同的 7/7 验收。
- 在临时参考实现中移除消息归一化，三种语言均被验收拒绝。
- Node.js 与 Java 的 setup.cmd 已实际运行；Java 使用便携 JDK 17.0.20.1 完成真实编译与测试，没有修改系统环境变量。
- UUID 辅助方法已统一为先归一化 UUID、再替换数字，避免 UUID 内的数字先被拆散。三种语言均有对应环境测试。

可重复验证：

```powershell
python -m unittest discover -s auto-judgement/tests -p test_log_parser_package.py -v
```

缺少 node 或 javac 时，相应集成分支不会在本地测试中执行。CI 新增独立任务配置 Node.js 18、JDK 17，确保两种语言均参与验证。不能把本地跳过等同于验证通过。

这验证了工程独立性、框架辅助能力和跨语言验收一致性，不代表已完成真人学生限时难度校准。参考实现仅存放在面试官侧测试夹具中，候选工程继续保留 TODO。

验证使用的便携 JDK 来自[微软官方 OpenJDK 下载入口](https://learn.microsoft.com/en-us/java/openjdk/download)。
