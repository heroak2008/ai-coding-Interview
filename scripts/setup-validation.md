# Windows 安装脚本验证

2026-10-20 检查了 49 套 `setup.cmd` / `setup.ps1`，涵盖 Python、Node.js、Java、Go、C。

## 修复

- CMD 切换至项目目录，保留 PowerShell 退出码；`--no-pause` 支持自动化调用。
- Python 分开处理解释器路径与参数，使用 `py -3` 探测；检查虚拟环境解释器是否存在，并为使用 pytest 夹具的项目安装 pytest。
- Java 从 `JAVA_HOME` 或 PATH 中定位真实 JDK，兼容 `javac 17...` 与版本信息写入 stderr 的情况；通过 Wrapper 执行 `test-compile`，同时检查测试依赖。安装提示说明后续终端需要的 `JAVA_HOME`。
- Node.js 使用 `npm.cmd`，安装运行和开发依赖，不再因存在 `node_modules` 就跳过安装；REST 项目最低版本与 `--env-file` 对齐为 20.6.0。
- Go 修正版本判断和错误路径清理；C 兼容 `mingw32-make` 并修复工具链缺失时的提示表达式。
- 更新公共生成模板，并添加 Windows CI 回归任务。

## 已验证范围

- Windows PowerShell 5.1 解析全部 49 个 PowerShell 脚本。
- 全部 49 个脚本用工具替身执行成功分支；五种语言分别验证安装失败、工具缺失等分支。
- 实际 CMD 调用验证带空格、中文路径及退出码传递。
- 真实创建 Python 虚拟环境；真实构建 incremental-parser 和 schema-validator 的 Go 项目。
- 实际运行 Key-Value Store 的 Python / Node.js 安装；Python 健康接口返回 200，pytest 可运行。
- 仓库完整性检查通过。

本机未检测到 JDK 17+ 和 gcc/make，因此 Java、C 的完整真实编译尚未验证；工具检测和构建成功/失败分支使用替身验证。其他项目没有逐一联网下载全部依赖。

Key-Value Store 的 npm 安装成功，但 npm 报告 4 项依赖漏洞（3 moderate、1 critical）；本次未升级业务依赖。

## 重复验证

在仓库根目录的 Windows 终端运行：

```powershell
python -m unittest discover -s scripts -p test_setup_scripts.py -v
python scripts/validate_repository.py
```

测试使用临时目录，不安装系统工具链。两个 Go 真实构建测试仅在检测到 Go 时执行。
