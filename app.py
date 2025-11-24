"""
OpenDART 기반 주식 매매 의견 생성 스트림릿 앱
"""
import streamlit as st
import os
from dotenv import load_dotenv
from opendart_client import OpenDartClient
from stock_analyzer import StockAnalyzer
from stock_data_reader import StockDataReader
import pandas as pd
from datetime import datetime

# .env 파일에서 환경 변수 로드
load_dotenv()


# 페이지 설정
st.set_page_config(
    page_title="주식 매매 의견 생성기",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 세션 상태 초기화
if 'analysis_result' not in st.session_state:
    st.session_state.analysis_result = None
if 'company_summary' not in st.session_state:
    st.session_state.company_summary = None


def format_number(num):
    """숫자를 읽기 쉬운 형식으로 변환"""
    if num is None:
        return "N/A"
    try:
        num = float(num)
        if abs(num) >= 1_000_000_000_000:
            return f"{num / 1_000_000_000_000:.2f}조원"
        elif abs(num) >= 1_000_000_000:
            return f"{num / 1_000_000_000:.2f}억원"
        elif abs(num) >= 1_000_000:
            return f"{num / 1_000_000:.2f}백만원"
        else:
            return f"{num:,.0f}원"
    except (ValueError, TypeError):
        return "N/A"


def format_percentage(num):
    """퍼센트 형식으로 변환"""
    if num is None:
        return "N/A"
    try:
        num = float(num)
        return f"{num:.2f}%"
    except (ValueError, TypeError):
        return "N/A"


def main():
    st.title("📈 주식 매매 의견 생성기")
    st.markdown("OpenDART 공시 정보 + FinanceDataReader 주가 정보를 활용한 AI 기반 주식 투자 의견 생성 시스템")
    
    # 사이드바 설정
    with st.sidebar:
        st.header("⚙️ 설정")
        
        # API 키 입력 (.env에서 자동 로드)
        st.subheader("API 키 설정")
        opendart_api_key = st.text_input(
            "OpenDART API 키",
            type="password",
            value=os.getenv("OPENDART_API_KEY", ""),
            help=".env 파일에서 자동으로 로드됩니다. 필요시 수정할 수 있습니다."
        )
        
        # LLM 설정
        st.subheader("AI 분석 설정")
        llm_provider = st.selectbox(
            "LLM 제공자",
            ["openai", "azure"],
            help="AI 분석에 사용할 LLM 제공자를 선택하세요."
        )
        
        if llm_provider == "openai":
            openai_api_key = st.text_input(
                "OpenAI API 키",
                type="password",
                value=os.getenv("OPENAI_API_KEY", ""),
                help=".env 파일에서 자동으로 로드됩니다. 필요시 수정할 수 있습니다."
            )
            if openai_api_key:
                os.environ["OPENAI_API_KEY"] = openai_api_key
        else:
            azure_endpoint = st.text_input(
                "Azure OpenAI Endpoint",
                value=os.getenv("AZURE_OPENAI_ENDPOINT", ""),
                help="Azure OpenAI 엔드포인트를 입력하세요."
            )
            azure_api_key = st.text_input(
                "Azure OpenAI API 키",
                type="password",
                value=os.getenv("AZURE_OPENAI_API_KEY", ""),
                help="Azure OpenAI API 키를 입력하세요."
            )
            if azure_endpoint:
                os.environ["AZURE_OPENAI_ENDPOINT"] = azure_endpoint
            if azure_api_key:
                os.environ["AZURE_OPENAI_API_KEY"] = azure_api_key
        
        st.markdown("---")
        st.markdown("### 📖 사용 방법")
        st.markdown("""
        1. OpenDART API 키를 입력하세요
        2. 기업코드를 입력하거나 기업명으로 검색하세요
        3. '분석 시작' 버튼을 클릭하세요
        4. AI가 생성한 매매 의견을 확인하세요
        """)
    
    # 메인 영역
    # .env에서 자동으로 로드된 API 키 사용
    if not opendart_api_key:
        opendart_api_key = os.getenv("OPENDART_API_KEY", "")
    
    if not opendart_api_key:
        st.warning("⚠️ OpenDART API 키가 설정되지 않았습니다.")
        st.info("""
        **해결 방법:**
        1. `.env` 파일에 `OPENDART_API_KEY=your_key` 추가
        2. 또는 사이드바에서 직접 입력
        
        OpenDART API 키는 [OpenDART 홈페이지](https://opendart.fss.or.kr/)에서 무료로 발급받을 수 있습니다.
        """)
        return
    
    # 기업코드 입력 방식
    st.header("🔍 기업 정보 입력")
    
    input_method = st.radio(
        "입력 방식 선택",
        ["기업코드 직접 입력", "기업명으로 검색"],
        horizontal=True
    )
    
    selected_company = None
    corp_code = None
    
    if input_method == "기업코드 직접 입력":
        corp_code_input = st.text_input(
            "기업코드 (8자리)를 입력하세요",
            placeholder="예: 00126380",
            key="corp_code_input"
        )
        
        if corp_code_input:
            try:
                client = OpenDartClient(opendart_api_key)
                company_info = client.get_company_info(corp_code_input)
                
                if company_info:
                    selected_company = company_info
                    corp_code = corp_code_input
                    st.success(f"✅ 기업 정보를 찾았습니다: {company_info.get('corp_name', 'N/A')}")
                else:
                    st.warning("해당 기업코드의 정보를 찾을 수 없습니다.")
            except Exception as e:
                st.error(f"기업 정보 조회 중 오류가 발생했습니다: {str(e)}")
    
    else:  # 기업명으로 검색
        company_name = st.text_input(
            "기업명을 입력하세요",
            placeholder="예: 삼성전자, SK하이닉스, 네이버",
            key="company_search"
        )
        
        if company_name:
            try:
                with st.spinner("기업 검색 중..."):
                    client = OpenDartClient(opendart_api_key)
                    companies = client.search_company(company_name)
                
                if companies:
                    st.success(f"✅ {len(companies)}개의 기업을 찾았습니다.")
                    
                    # 기업 선택
                    company_options = {
                        f"{c.get('corp_name', '')} ({c.get('stock_code', 'N/A')})": c 
                        for c in companies
                    }
                    
                    selected_company_name = st.selectbox(
                        "기업을 선택하세요",
                        options=list(company_options.keys()),
                        key="company_select"
                    )
                    
                    selected_company = company_options[selected_company_name]
                    corp_code = selected_company.get('corp_code')
                    
                    # 선택된 기업 정보 미리보기
                    with st.expander("선택된 기업 정보 미리보기"):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("기업명", selected_company.get('corp_name', 'N/A'))
                        with col2:
                            st.metric("종목코드", selected_company.get('stock_code', 'N/A'))
                        with col3:
                            st.metric("법인등록번호", selected_company.get('corp_code', 'N/A'))
                else:
                    st.warning("검색 결과가 없습니다. 다른 기업명으로 시도해보세요.")
            except Exception as e:
                st.error(f"기업 검색 중 오류가 발생했습니다: {str(e)}")
    
    # 분석 실행
    if corp_code and selected_company:
        st.markdown("---")
        st.header("📊 분석 실행")
        
        if st.button("🚀 분석 시작", type="primary", use_container_width=True):
            corp_name = selected_company.get('corp_name', '알 수 없음')
            stock_code = selected_company.get('stock_code', '')
            
            try:
                # 진행 상황 표시
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # 1. OpenDART 기업 정보 수집
                status_text.text("📥 OpenDART에서 기업 정보 수집 중...")
                progress_bar.progress(20)
                
                client = OpenDartClient(opendart_api_key)
                company_summary = client.get_company_summary(corp_code)
                st.session_state.company_summary = company_summary
                
                # 2. 주가 정보 수집
                status_text.text("📈 FinanceDataReader에서 주가 정보 수집 중...")
                progress_bar.progress(40)
                
                stock_reader = StockDataReader()
                stock_price_df = stock_reader.get_stock_price(stock_code)
                stock_indicators = {}
                
                if not stock_price_df.empty:
                    stock_indicators = stock_reader.calculate_technical_indicators(stock_price_df)
                else:
                    st.warning("⚠️ 주가 정보를 가져올 수 없습니다. 종목코드가 없거나 상장되지 않은 기업일 수 있습니다.")
                
                # 3. 분석 수행
                status_text.text("🤖 AI 분석 중 (재무 분석 + ML 모델 + LLM)...")
                progress_bar.progress(70)
                
                analyzer = StockAnalyzer(llm_provider=llm_provider)
                analysis_result = analyzer.analyze(company_summary, stock_indicators)
                st.session_state.analysis_result = analysis_result
                
                progress_bar.progress(100)
                status_text.text("✅ 분석 완료!")
                
                st.success(f"✅ {corp_name}의 분석이 완료되었습니다!")
                
            except Exception as e:
                st.error(f"분석 중 오류가 발생했습니다: {str(e)}")
                st.exception(e)
    
    # 분석 결과 표시
    if st.session_state.analysis_result:
        result = st.session_state.analysis_result
        st.markdown("---")
        st.header("📋 분석 결과")
        
        # 매매 의견 카드
        opinion = result['opinion']
        confidence = result['opinion'].get('confidence', 0)
        
        col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
        
        with col1:
            if opinion['opinion'] == "매수":
                st.success(f"## 🟢 {opinion['opinion']} 의견")
            elif opinion['opinion'] == "매도":
                st.error(f"## 🔴 {opinion['opinion']} 의견")
            else:
                st.warning(f"## 🟡 {opinion['opinion']} 의견")
        
        with col2:
            st.metric("신뢰도", f"{confidence}%")
        
        with col3:
            st.metric("ML 점수", f"{result.get('ml_prediction', {}).get('ml_score', 0):.0f}")
        
        with col4:
            st.metric("분석일시", result['analysis_date'].split()[0])
        
        # 의견 요약
        st.subheader("📝 의견 요약")
        st.info(opinion.get('summary', 'N/A'))
        
        # 상세 정보 탭
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "💰 재무 지표", "📊 재무 분석", "📈 주가 지표", "📰 최근 공시", "💡 투자 의견 상세"
        ])
        
        with tab1:
            st.subheader("주요 재무 지표")
            metrics = result['financial_metrics']
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("매출액", format_number(metrics.get('revenue')))
                st.metric("영업이익", format_number(metrics.get('operating_profit')))
                st.metric("당기순이익", format_number(metrics.get('net_income')))
                st.metric("총자산", format_number(metrics.get('total_assets')))
            
            with col2:
                st.metric("총부채", format_number(metrics.get('total_liabilities')))
                st.metric("자본", format_number(metrics.get('equity')))
                st.metric("유동자산", format_number(metrics.get('current_assets')))
                st.metric("유동부채", format_number(metrics.get('current_liabilities')))
            
            st.subheader("수익성 지표")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("부채비율", format_percentage(metrics.get('debt_ratio')))
            with col2:
                st.metric("ROE", format_percentage(metrics.get('roe')))
            with col3:
                st.metric("ROA", format_percentage(metrics.get('roa')))
            with col4:
                st.metric("영업이익률", format_percentage(metrics.get('operating_margin')))
        
        with tab2:
            st.subheader("재무 건전성 분석")
            financial_analysis = result['financial_analysis']
            industry_comparison = result.get('industry_comparison', {})
            
            score = financial_analysis.get('score', 0)
            st.metric("재무 건전성 점수", f"{score}/100")
            
            st.subheader("산업 평균 대비 비교")
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("부채비율 점수", f"{industry_comparison.get('debt_ratio_score', 0)}")
                st.metric("ROE 점수", f"{industry_comparison.get('roe_score', 0)}")
                st.metric("ROA 점수", f"{industry_comparison.get('roa_score', 0)}")
            
            with col2:
                st.metric("영업이익률 점수", f"{industry_comparison.get('operating_margin_score', 0)}")
                st.metric("유동비율 점수", f"{industry_comparison.get('current_ratio_score', 0)}")
                st.metric("종합 점수", f"{industry_comparison.get('total_score', 0)}")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("✅ 강점")
                for strength in financial_analysis.get('strengths', []):
                    st.success(f"• {strength}")
            
            with col2:
                st.subheader("⚠️ 약점")
                for weakness in financial_analysis.get('weaknesses', []):
                    st.error(f"• {weakness}")
            
            if financial_analysis.get('recommendations'):
                st.subheader("💡 권장사항")
                for rec in financial_analysis.get('recommendations', []):
                    st.info(f"• {rec}")
        
        with tab3:
            st.subheader("주가 지표")
            stock_indicators = result.get('stock_indicators', {})
            
            if stock_indicators:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric("현재가", format_number(stock_indicators.get('current_price')))
                    st.metric("1일 수익률", format_percentage(stock_indicators.get('price_change_1d')))
                    st.metric("1주 수익률", format_percentage(stock_indicators.get('price_change_1w')))
                    st.metric("1개월 수익률", format_percentage(stock_indicators.get('price_change_1m')))
                    st.metric("3개월 수익률", format_percentage(stock_indicators.get('price_change_3m')))
                
                with col2:
                    st.metric("52주 최고가", format_number(stock_indicators.get('high_52w')))
                    st.metric("52주 최저가", format_number(stock_indicators.get('low_52w')))
                    st.metric("52주 고점 대비", format_percentage(stock_indicators.get('price_vs_high_52w')))
                    st.metric("1개월 변동성", format_percentage(stock_indicators.get('volatility_1m')))
                    st.metric("거래량 비율", f"{stock_indicators.get('volume_ratio', 1):.2f}x")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("20일 이동평균", format_number(stock_indicators.get('ma_20')))
                with col2:
                    st.metric("60일 이동평균", format_number(stock_indicators.get('ma_60')))
                with col3:
                    st.metric("120일 이동평균", format_number(stock_indicators.get('ma_120')))
            else:
                st.info("주가 정보가 없습니다.")
        
        with tab4:
            st.subheader("최근 공시 정보")
            disclosures = result.get('recent_disclosures', [])
            
            if disclosures:
                disclosure_data = []
                for disc in disclosures:
                    disclosure_data.append({
                        '공시제목': disc.get('report_nm', 'N/A'),
                        '접수일자': disc.get('rcept_dt', 'N/A'),
                        '공시유형': disc.get('rm', 'N/A')
                    })
                
                df = pd.DataFrame(disclosure_data)
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                st.info("최근 공시 정보가 없습니다.")
        
        with tab5:
            st.subheader("투자 의견 상세")
            
            st.markdown("### 📌 의견 근거")
            for i, reason in enumerate(opinion.get('reasons', []), 1):
                st.markdown(f"{i}. {reason}")
            
            if opinion.get('risks'):
                st.markdown("### ⚠️ 리스크")
                for i, risk in enumerate(opinion.get('risks', []), 1):
                    st.markdown(f"{i}. {risk}")
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("목표가 범위", opinion.get('target_price_range', 'N/A'))
            with col2:
                st.metric("투자 기간", opinion.get('investment_horizon', 'N/A'))
            
            st.markdown("### 🤖 ML 모델 예측")
            ml_pred = result.get('ml_prediction', {})
            st.metric("ML 모델 의견", ml_pred.get('opinion', 'N/A'))
            st.metric("ML 모델 신뢰도", f"{ml_pred.get('confidence', 0)}%")
            st.metric("ML 모델 점수", f"{ml_pred.get('ml_score', 0)}/100")


if __name__ == "__main__":
    main()
