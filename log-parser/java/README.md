# Log Parser — Java 候选工程

补全日志解析 CLI 的四个命令：parse、stats、errors、timeline。需求与边界见本工程 [FEATURES.md](FEATURES.md)。模型、日志存储层和 CLI 参数解析已提供，四个业务方法保留 TODO。

## 环境与独立运行

需要完整 JDK 17+（含 java、javac），仅用 Java 标准库。无需 Python、Node.js、Git、数据库、第三方 jar 或预装 Maven。整个 `java/` 目录可独立复制运行。

Windows 可双击 `setup.cmd` 检查 JDK、编译并运行环境测试；该脚本不修改系统环境变量。之后在 PowerShell 中配置当前终端的 `JAVA_HOME`，例如：

```powershell
$env:JAVA_HOME = 'C:\path\to\jdk-17'
.\build.cmd -Test
& "$env:JAVA_HOME\bin\java.exe" '-Dfile.encoding=UTF-8' -cp target/classes com.interview.logparser.Main --help
& "$env:JAVA_HOME\bin\java.exe" '-Dfile.encoding=UTF-8' -cp target/classes com.interview.logparser.Main parse sample-data/app.log
```

已将 JDK 的 bin 加入 PATH 时，可直接使用 java。Linux/macOS 在 JDK 位于 PATH 的终端执行：

```sh
sh build.sh --test
java -Dfile.encoding=UTF-8 -cp target/classes com.interview.logparser.Main --help
java -Dfile.encoding=UTF-8 -cp target/classes com.interview.logparser.Main stats sample-data/app.log --level error
```

环境测试与帮助应通过；TODO 命令尚未完成业务功能。

## 目录与任务

```text
src/main/java/com/interview/logparser/
  Main.java               CLI 入口
  models/                 已有 record 模型与参数
  storage/LogStore.java    已有日志读取和辅助方法
  commands/ParseCommands.java  四个待实现方法
src/test/java/com/interview/logparser/EnvironmentTest.java
sample-data/app.log       本地公开样例
FEATURES.md               功能要求
build.cmd / build.ps1 / build.sh  JDK 直接构建与环境检查
pom.xml / mvnw.cmd / .mvn/       可选 Maven 构建
```

请新增 `src/test/java/com/interview/logparser/ParseTest.java`，至少 8 个业务测试，使用显式条件检查并抛出 AssertionError，不依赖 -ea。编译后单独执行该类的 main 方法，命令见 FEATURES。也可自行选择测试框架并说明依赖。

## 可选 Maven

需要使用 Maven 时，Windows 可执行 `./mvnw.cmd compile exec:java "-Dexec.args=--help"`；Linux/macOS 可用已安装的 mvn。首次使用 Maven 需要联网下载其本体和构建插件。JDK 直接构建方式不需要这些下载。

`mvn test` 不会自动调用标准库 main 测试入口；请使用 `build.cmd -Test` / `sh build.sh --test`，并另外执行自己新增的业务测试。

提交完整工程、测试、FEATURES 状态，并在此记录 AI Usage：工具、任务拆解、提示词、人工审查与实际验证结果。
