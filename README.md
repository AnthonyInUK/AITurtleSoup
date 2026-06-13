# 🐢 AI 海龟汤 · 关系测试游戏

双人 AI 对战游戏，支持 5 种模式：道德积分、预测对方、Death by AI、卧底、海龟汤。
游戏结束后生成可分享的关系档案卡，一键保存发朋友圈。

## 模式介绍

| 模式 | 说明 |
|------|------|
| 🧠 道德积分 | 两人同时回答道德题，看价值观重合度 |
| 🔮 预测对方 | 猜对方会怎么答，谁更懂对方 |
| ⚡ Death by AI | 囚徒困境，AI 判生死 |
| 🎭 卧底 | 一人持密词，另一人找出卧底 |
| 🐢 海龟汤 | 横向思维推理，5 轮提问 + 最终猜题 |

## 技术栈

- **后端**：FastAPI + SQLite（`web/`）
- **前端**：React 19 + Vite（`frontend/`）
- **AI**：Ollama 本地模型（`qwen2.5:7b`），OpenAI 兼容接口

## 环境准备

1. 安装 Ollama 并拉取模型：
   ```bash
   ollama pull qwen2.5:7b
   ```

2. 复制环境变量文件：
   ```bash
   cp .env.example .env
   # 填入你的 DEEPSEEK_API_KEY（可选，不填则用 Ollama）
   ```

3. 安装 Python 依赖：
   ```bash
   pip install -r requirements.txt
   ```

4. 安装前端依赖：
   ```bash
   cd frontend && npm install
   ```

## 启动

```bash
# 方式一：一键启动（后端 :8000 + 前端 :5742）
bash dev.sh

# 方式二：分开启动
python -m uvicorn web.app:app --reload --port 8000
cd frontend && npm run dev
```

浏览器打开 `http://localhost:5742`

## 目录结构

```
turtle-soup/
├── web/
│   ├── app.py           # FastAPI 入口
│   ├── db.py            # SQLite 数据库操作
│   ├── game_engine.py   # 游戏调度层
│   ├── card_generator.py # 结果卡生成（模板，即时）
│   └── modes/           # 各模式逻辑
│       ├── casual.py
│       ├── predict.py
│       ├── death_by_ai.py
│       ├── imposter.py
│       └── turtle_soup.py
└── frontend/
    └── src/
        ├── components/  # Room, ResultCard, etc.
        ├── modes/       # 各模式 UI 板
        ├── hooks/       # useRoom 轮询
        └── api.js       # API 封装
```
