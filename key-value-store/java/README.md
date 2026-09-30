# Key-Value Store API — Java / Spring Boot

> 环境要求: JDK 17+（推荐双击 setup.cmd 自动校验；或用 mvnw.cmd，无需预装 Maven）

## 快速启动

```bash
# 首次运行需联网下载 Maven 依赖
mvn spring-boot:run                # 默认端口 3000（application.properties）

# 或指定端口
PORT=8080 mvn spring-boot:run

# 或打包后运行
mvn -B -q -DskipTests package
java -jar target/key-value-store-1.0.0.jar            # 默认端口 3000
java -jar target/key-value-store-1.0.0.jar --server.port=8080
```

启动后访问 http://localhost:3000/health 确认服务正常。

## 项目结构

```
java/
├── pom.xml
├── FEATURES.md                        # <<< 待实现功能清单，从这里开始
└── src/
    ├── main/
    │   ├── java/com/interview/kvstore/
    │   │   ├── KvStoreApiApplication.java      # 应用入口 + 健康检查 + 时钟注入端点（已实现）
    │   │   ├── models/
    │   │   │   ├── SetRequest.java             # 设置请求体（已实现）
    │   │   │   ├── KvItem.java                 # 键值项模型（已实现）
    │   │   │   ├── KeyList.java                # 键列表响应（已实现）
    │   │   │   └── KeyMeta.java                # 键元数据响应（已实现）
    │   │   ├── storage/
    │   │   │   └── KvStore.java                # 内存存储层（已实现）
    │   │   └── routes/
    │   │       └── KvController.java           # 路由处理器（待实现）
    │   └── resources/application.properties
    └── test/java/com/interview/kvstore/
        └── KvTestSupport.java                  # 测试夹具（已实现）
```

## AI Usage

请在此说明你使用了哪些 AI 工具，在哪些环节使用，哪些代码经过人工修改。