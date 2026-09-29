# Event Scheduler API — Python / FastAPI

## 快速启动

```bash
# 创建虚拟环境并安装依赖
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

# 启动服务
uvicorn main:app --reload --port 3000
```

启动后访问 http://localhost:3000/health 确认服务正常。

## 项目结构

```
python/
├── main.py              # 应用入口 + 健康检查
├── requirements.txt     # Python 依赖
├── FEATURES.md          # <<< 待实现功能清单，从这里开始
├── models/
│   └── event.py         # Event 数据模型（已实现）
├── storage/
│   └── store.py         # 内存存储层（已实现）
├── routes/
│   └── events.py        # 路由处理器（待实现）
└── tests/
    └── ...              # 测试扩展
```

## AI Usage

请在此说明你使用了哪些 AI 工具，在哪些环节使用，哪些代码经过人工修改。
