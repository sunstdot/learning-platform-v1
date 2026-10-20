#!/bin/bash

# TopDown Learning Platform - 一键启动脚本
# 同时启动前端和后端服务

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

# 颜色
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

# # 检查环境变量
# if [ -z "$OPENAI_API_KEY" ]; then
#   echo -e "${RED}[错误] 请先设置 OPENAI_API_KEY 环境变量${NC}"
#   echo "  export OPENAI_API_KEY=\"你的API密钥\""
#   echo "  export OPENAI_BASE_URL=\"https://api.moonshot.cn/v1\""
#   echo "  export LLM_MODEL=\"kimi-k2-5\""
#   exit 1
# fi

# 清理函数：退出时杀掉子进程
cleanup() {
  echo ""
  echo -e "${BLUE}[TopDown] 正在停止服务...${NC}"
  kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
  wait $BACKEND_PID $FRONTEND_PID 2>/dev/null
  echo -e "${GREEN}[TopDown] 已停止${NC}"
  exit 0
}
trap cleanup SIGINT SIGTERM

# 启动后端
echo -e "${BLUE}[TopDown] 启动后端服务...${NC}"
cd "$ROOT_DIR/backend"
source venv/bin/activate
python scripts/rebuild_curriculum.py || exit 1
python -m uvicorn main:app --reload --port 8002 &
BACKEND_PID=$!

# 启动前端
echo -e "${BLUE}[TopDown] 启动前端服务...${NC}"
cd "$ROOT_DIR/frontend"
npx vite --port 5173 &
FRONTEND_PID=$!

sleep 2
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  TopDown Learning Platform 已启动${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "  前端: ${BLUE}http://localhost:5173${NC}"
echo -e "  后端: ${BLUE}http://localhost:8002${NC}"
echo -e "  API文档: ${BLUE}http://localhost:8002/docs${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "  CLI上传书籍: cd backend && python cli.py"
echo -e "  直接导入: cd backend && python cli.py github <URL>"
echo -e "${GREEN}========================================${NC}"
echo -e "  按 Ctrl+C 停止所有服务"
echo ""

# 等待子进程
wait
