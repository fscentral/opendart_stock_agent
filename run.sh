#!/bin/bash
# 스트림릿 앱 실행 스크립트

echo "🚀 주식 매매 의견 생성기 시작..."
echo ""

# venv_agent 가상환경 활성화
VENV_AGENT_PATH="/mnt/d/PJT/fscentral/venv_agent"
if [ -d "$VENV_AGENT_PATH" ]; then
    echo "📦 venv_agent 가상환경 활성화 중..."
    source "$VENV_AGENT_PATH/bin/activate"
    echo "✅ 가상환경 활성화 완료"
else
    echo "⚠️  venv_agent 가상환경을 찾을 수 없습니다: $VENV_AGENT_PATH"
    echo "기본 Python 환경을 사용합니다."
fi

# 패키지 설치 확인
echo "📋 패키지 확인 중..."
pip install -q -r requirements.txt

# 스트림릿 앱 실행
echo "🌐 스트림릿 앱 실행 중..."
echo "브라우저에서 http://localhost:8501 로 접속하세요."
echo ""

streamlit run app.py

