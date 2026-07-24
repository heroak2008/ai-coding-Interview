# secondhand-market (Java / Spring Boot)

闲置转让 REST API。

## 快速开始

```bash
mvn spring-boot:run
# 服务启动在 http://localhost:8000

# 健康检查
curl http://localhost:8000/health
```

## 项目结构

```
src/main/java/com/interview/secondhand/
├── Application.java        # Spring Boot 入口
├── models/
│   ├── Item.java            # 商品模型
│   └── ItemStatus.java      # 状态枚举
├── storage/
│   └── ItemStore.java       # 存储层（已实现）
└── routes/
    └── ItemController.java  # 路由处理器（待实现）
```

## AI Usage

请在 README 中说明你使用了哪些 AI 工具、关键 Prompt 和采纳理由。