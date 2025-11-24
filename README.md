# 📈 주식 매매 의견 생성기

OpenDART 공시 정보를 활용한 AI 기반 주식 투자 의견 생성 시스템

## 🎯 주요 기능

- **기업 정보 검색**: corpcode.csv 파일을 활용한 기업 검색 및 정보 조회
- **재무제표 분석**: OpenDART API를 통한 최근 재무제표 데이터 수집 및 분석
- **주가 정보 수집**: FinanceDataReader를 활용한 실시간 주가 및 기술적 지표 분석
- **산업별 비교 분석**: 산업 평균 대비 재무 지표 비교 및 스코어링
- **ML 모델 기반 예측**: 머신러닝 모델을 활용한 매매 의견 생성
- **AI 기반 의견 생성**: LLM을 활용한 종합적인 매수/매도/보유 의견 생성
- **공시 정보 조회**: 최근 공시 정보를 통한 기업 동향 파악
- **직관적인 UI**: Streamlit 기반의 사용하기 쉬운 웹 인터페이스

## 📋 필요 사항

- Python 3.8 이상
- OpenDART API 키 (무료 발급 가능)
- OpenAI API 키 또는 Azure OpenAI API 키 (선택사항, LLM 분석 사용 시)
- corpcode.csv 파일 (프로젝트 폴더에 포함되어 있어야 함)

## 🚀 설치 방법

1. 저장소 클론 또는 디렉토리 이동
```bash
cd opendart_stock_agent
```

2. 가상환경 생성 및 활성화 (선택사항)
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 또는
venv\Scripts\activate  # Windows
```

3. 패키지 설치
```bash
pip install -r requirements.txt
```

## 🔑 API 키 발급

### OpenDART API 키
1. [OpenDART 홈페이지](https://opendart.fss.or.kr/) 접속
2. 회원가입 및 로그인
3. "오픈API" 메뉴에서 API 키 신청
4. 발급받은 API 키를 앱 실행 시 입력

### OpenAI API 키 (선택사항)
- [OpenAI Platform](https://platform.openai.com/)에서 API 키 발급
- 또는 Azure OpenAI Service 사용 가능

## 💻 실행 방법

```bash
streamlit run app.py
```

브라우저에서 자동으로 열리며, 기본 주소는 `http://localhost:8501`입니다.

## 📖 사용 방법

1. **API 키 설정**
   - 사이드바에서 OpenDART API 키 입력
   - AI 분석을 사용하려면 OpenAI 또는 Azure OpenAI API 키 입력

2. **기업 검색**
   - 메인 화면에서 기업명 입력 (예: 삼성전자, SK하이닉스)
   - 검색 결과에서 원하는 기업 선택

3. **분석 실행**
   - "분석 시작" 버튼 클릭
   - 기업 정보 수집 및 AI 분석 진행

4. **결과 확인**
   - 매매 의견 (매수/매도/보유) 확인
   - 재무 지표, 재무 분석, 최근 공시 정보 등 상세 정보 확인

## 📊 분석 항목

### 재무 지표
- 매출액, 영업이익, 당기순이익
- 총자산, 총부채, 자본
- 부채비율, ROE, ROA

### 재무 건전성 분석
- 재무 건전성 점수 (0-100)
- 강점 및 약점 분석
- 권장사항 제시

### AI 의견
- 매수/매도/보유 의견
- 신뢰도 점수
- 의견 근거 및 리스크 분석
- 목표가 범위 및 투자 기간 권장사항

## ⚠️ 주의사항

- 본 시스템은 참고용 정보를 제공하며, 실제 투자 결정에 대한 책임은 사용자에게 있습니다.
- AI가 생성한 의견은 참고 자료일 뿐이며, 투자 전 전문가의 조언을 구하는 것을 권장합니다.
- 재무 데이터는 OpenDART에서 제공하는 공시 정보를 기반으로 하며, 실시간 주가 정보는 포함되지 않습니다.

## 📝 라이선스

이 프로젝트는 교육 및 연구 목적으로 제공됩니다.

## 🤝 기여

버그 리포트 및 기능 제안은 이슈로 등록해주세요.

