# URL Shortener API — Java / Spring Boot

> 环境要求: JDK 17+（推荐双击 setup.cmd 自动校验；或用 mvnw.cmd，无需预装 Maven）

## 快速启动

```bash
# 首次运行需联网下载 Maven 依赖
mvn spring-boot:run                # 默认端口 3000（application.properties）

# 或指定端口
PORT=8080 mvn spring-boot:run

# 或打包后运行
mvn -B -q -DskipTests package
java -jar target/url-shortener-api-1.0.0.jar            # 默认端口 3000
java -jar target/url-shortener-api-1.0.0.jar --server.port=8080
```

启动后访问 http://localhost:3000/health 确认服务正常。

## 项目结构

```
java/
├── pom.xml
├── FEATURES.md                        # <<< 待实现功能清单，从这里开始
└── src/
    ├── main/
    │   ├── java/com/interview/shortener/
    │   │   ├── UrlShortenerApiApplication.java  # 应用入口 + 健康检查 + seed 端点（已实现）
    │   │   ├── models/
    │   │   │   ├── ShortenRequest.java          # 创建短链请求体（已实现）
    │   │   │   ├── LinkItem.java                # 短链项模型（已实现）
    │   │   │   ├── LinkList.java                # 短链列表响应（已实现）
    │   │   │   ├── LinkStats.java               # 点击统计响应（已实现）
    │   │   │   └── UrlUtils.java                # URL/短码工具函数（已实现）
    │   │   ├── storage/
    │   │   │   └── LinkStore.java               # 内存存储层（已实现）
    │   │   └── routes/
    │   │       └── LinksController.java         # 路由处理器（待实现）
    │   └── resources/application.properties
    └── test/java/com/interview/shortener/
        └── LinkTestSupport.java                 # 测试夹具（已实现）
```

## AI Usage

请在此说明你使用了哪些 AI 工具，在哪些环节使用，哪些代码经过人工修改。