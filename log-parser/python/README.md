# Log Parser — Python 候选工程

补全一个日志分析 CLI：解析日志、统计级别、聚合错误模式、按时间分桶。具体要求见本目录 [FEATURES.md](FEATURES.md)。

## 环境与独立运行

需要 Python 3.10+，运行项目只使用标准库。无需 Git、数据库、Node.js、Java 或远程服务。可以把整个 `python/` 目录复制到任意位置运行，不需要其父目录或仓库中的其他题目。

Windows 可双击 `setup.cmd` 检查 Python；其他系统直接执行 `python main.py --help`。初始化脚本只检查环境，不会实现功能。

在本目录执行：

```text
python main.py --help
python -m unittest discover -s tests -v
python main.py parse sample-data/app.log
python main.py stats sample-data/app.log
python main.py errors sample-data/app.log
python main.py timeline sample-data/app.log --interval 1m
```

`--help` 和已有层的环境测试应通过。命令处理器保留 TODO，四个业务命令在补全前不能据此宣称完成。

## 工程结构

```text
main.py                 CLI 入口
FEATURES.md             功能要求与边界
models/                 已有数据模型
storage/                已有日志读取与辅助逻辑
commands/parse.py       待实现的四个命令
sample-data/app.log     本工程自带的公开样例
tests/test_environment.py  已有层的冒烟测试
setup.cmd / setup.ps1   Windows 环境检查
```

先验证基线、阅读已有代码，再实现需求并扩展边界测试。请新增 `tests/test_parse.py`，编写至少 8 个业务测试，覆盖四个命令及错误输入。可以使用标准库 unittest；若选择 pytest，需自行安装 `pytest`，它不是项目运行依赖。

提交完整工程、测试和 FEATURES 完成状态，并在此记录 AI Usage：使用的工具、任务拆解、重要提示词、人工审查与实际验证结果。
