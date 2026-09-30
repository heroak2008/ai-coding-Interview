# Inventory Manager API — Node.js / Express

## 快速启动

```bash
# 推荐双击同目录 setup.cmd 自动初始化；手动方式:
npm install
node index.js
```

启动后访问 http://localhost:3000/health 确认服务正常。

## 项目结构

```
starter/nodejs/
├── index.js             # 应用入口 + 健康检查
├── package.json
├── FEATURES.md          # <<< 待实现功能清单，从这里开始
├── models/
│   └── item.js          # Item 构造函数与状态计算（已实现）
├── storage/
│   └── itemstore.js     # 内存存储层（已实现）
├── routes/
│   └── items.js         # 路由处理器（待实现）
└── tests/
    └── conftest.js      # 测试客户端（已实现）
```

## AI Usage

请在此说明你使用了哪些 AI 工具，在哪些环节使用，哪些代码经过人工修改。
