#!/bin/bash
set -e
D="/home/admin/app"
L="/home/admin/logs"
mkdir -p $D $L
cd $D
if [ -d ".git" ];then git pull;else git clone --depth 1 https://gitee.com/deng-hao-tian/123.git .;fi
P="/usr/local/python3.11.6/bin/python3.11"
[ ! -f "$P" ]&&P=$(which python3.11||which python3)
[ -z "$P" ]&&echo "Python not found"&&exit 1
[ ! -d "venv" ]&&$P -m venv venv
source venv/bin/activate
pip install -r requirements.txt -q
pkill -f "uvicorn main:app" 2>/dev/null||true
pkill -f "streamlit run app.py" 2>/dev/null||true
sleep 2
nohup python -m uvicorn main:app --host 0.0.0.0 --port 8000 >$L/b.log 2>&1 &
nohup python -m streamlit run app.py --server.port 8501 --server.address 0.0.0.0 >$L/f.log 2>&1 &
