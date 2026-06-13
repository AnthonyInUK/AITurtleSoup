#!/usr/bin/env bash
# 同时启动后端 + 前端，Ctrl+C 全部关掉

trap 'kill 0' EXIT

echo "▶ 启动后端 http://localhost:8742"
python -m uvicorn web.app:app --reload --port 8742 &

echo "▶ 启动前端 http://localhost:5742"
(cd frontend && npm run dev) &

wait
