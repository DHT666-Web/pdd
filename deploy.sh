#!/bin/bash
# 阿里云云效 ECS 部署脚本
# 适用于 Python 3.11.6 + FastAPI + Streamlit 项目

set -e

APP_DIR="/home/admin/app"
LOG_DIR="/home/admin/logs"
BACKEND_PORT=8000
FRONTEND_PORT=8501
PYTHON_BIN="/usr/local/python3.11.6/bin/python3"
PIP_BIN="/usr/local/python3.11.6/bin/pip3"

# 如果 Python 不在上述路径，尝试查找
if [ ! -f "$PYTHON_BIN" ]; then
    PYTHON_BIN=$(which python3.11 || which python3 || echo "")
    PIP_BIN=$(which pip3.11 || which pip3 || echo "")
fi

if [ -z "$PYTHON_BIN" ]; then
    echo "Error: Python 3.11 not found"
    exit 1
fi

echo "Using Python: $PYTHON_BIN"

# 创建日志目录
mkdir -p $LOG_DIR

# 1. 解压制品包（云效会自动将制品下载到配置的下载路径）
# 如果制品是 tar.gz 格式，取消下面注释
# tar zxvf /home/admin/app/package.tgz -C $APP_DIR

echo "=== Step 1: Installing dependencies ==="
cd $APP_DIR
$PIP_BIN install -r requirements.txt --user -q

echo "=== Step 2: Stopping existing services ==="
# 查找并停止已有的后端和前端进程
pkill -f "uvicorn main:app" || true
pkill -f "streamlit run app.py" || true

# 等待进程完全退出
sleep 2

echo "=== Step 3: Starting backend service (FastAPI) ==="
nohup $PYTHON_BIN -m uvicorn main:app --host 0.0.0.0 --port $BACKEND_PORT --workers 2 > $LOG_DIR/backend.log 2>&1 &
echo $! > $LOG_DIR/backend.pid

echo "=== Step 4: Starting frontend service (Streamlit) ==="
nohup $PYTHON_BIN -m streamlit run app.py --server.port $FRONTEND_PORT --server.address 0.0.0.0 > $LOG_DIR/frontend.log 2>&1 &
echo $! > $LOG_DIR/frontend.pid

sleep 3

echo "=== Step 5: Checking service status ==="
if curl -s http://localhost:$BACKEND_PORT/api/users > /dev/null; then
    echo "Backend service is running on port $BACKEND_PORT"
else
    echo "Warning: Backend service may not be ready yet"
fi

if curl -s http://localhost:$FRONTEND_PORT > /dev/null; then
    echo "Frontend service is running on port $FRONTEND_PORT"
else
    echo "Warning: Frontend service may not be ready yet"
fi

echo "=== Deployment completed ==="
echo "Backend log: $LOG_DIR/backend.log"
echo "Frontend log: $LOG_DIR/frontend.log"
