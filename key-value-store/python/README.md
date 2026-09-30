# Key-Value Store API — Python / FastAPI

## 快速启动

```bash
# 首次运行：创建虚拟环境并安装依赖
setup.cmd（双击）或 .\setup.ps1

# 激活虚拟环境
.venv\Scripts\activate

# 启动服务
uvicorn main:app --reload --port 3000
```

启动后访问 http://localhost:3000/health 确认服务正常。

## 项目结构

```
starter/python/
├── main.py              # 应用入口 + 健康检查 + 测试时钟注入端点（PUT /__test__/clock）
├── requirements.txt     # Python 依赖
├── setup.ps1            # 环境初始化脚本
├── FEATURES.md          # <<< 待实现功能清单，从这里开始
├── models/
│   └── kv.py            # KV 数据模型（已实现）
├── storage/
│   └── kvstore.py       # 内存存储层（已实现）
├── routes/
│   └── kv.py            # 路由处理器（待实现）
└── tests/
    └── conftest.py      # 测试夹具（已实现）
```

## AI Usage

请在此说明你使用了哪些 AI 工具，在哪些环节使用，哪些代码经过人工修改。
