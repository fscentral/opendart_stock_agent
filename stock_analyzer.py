"""
주식 분석 및 매매 의견 생성 에이전트
OpenDART 데이터와 주가 데이터를 분석하여 매수/매도/보유 의견을 생성
"""
from typing import Dict, List, Any, Optional
import json
from datetime import datetime
import os
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import pickle


class StockAnalyzer:
    """주식 분석 및 매매 의견을 생성하는 에이전트"""
    
    def __init__(self, llm_provider: str = "openai", api_key: Optional[str] = None):
        """
        Args:
            llm_provider: LLM 제공자 ("openai" 또는 "azure")
            api_key: LLM API 키 (None이면 환경변수에서 가져옴)
        """
        self.llm_provider = llm_provider
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("AZURE_OPENAI_API_KEY")
        
        # ML 모델 초기화
        self.ml_model = None
        self.scaler = StandardScaler()
        self._init_ml_model()
        
        # LLM 초기화
        self._init_llm()
        
        # 산업별 평균 지표 (예시 데이터, 실제로는 DB나 API에서 가져와야 함)
        self.industry_averages = {
            'default': {
                'debt_ratio': 100.0,
                'roe': 10.0,
                'roa': 5.0,
                'operating_margin': 8.0,
                'current_ratio': 1.5,
                'price_change_1m': 2.0,
                'volatility_1m': 25.0
            }
        }
    
    def _init_ml_model(self):
        """ML 모델 초기화 (간단한 랜덤 포레스트)"""
        try:
            # 실제로는 학습된 모델을 로드하거나 학습해야 함
            # 여기서는 기본 모델을 생성
            self.ml_model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
        except Exception as e:
            print(f"ML 모델 초기화 실패: {e}")
            self.ml_model = None
    
    def _init_llm(self):
        """LLM 초기화"""
        try:
            if self.llm_provider == "azure":
                from langchain_openai import AzureChatOpenAI
                self.llm = AzureChatOpenAI(
                    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                    api_key=self.api_key,
                    api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
                    deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4"),
                    temperature=0.3
                )
            else:
                from langchain_openai import ChatOpenAI
                self.llm = ChatOpenAI(
                    model_name=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                    api_key=self.api_key,
                    temperature=0.3
                )
        except Exception as e:
            print(f"LLM 초기화 실패: {e}")
            print("LLM 없이 기본 분석 로직을 사용합니다.")
            self.llm = None
    
    def _extract_financial_metrics(self, financial_statements: Dict[str, Any]) -> Dict[str, Any]:
        """재무제표에서 주요 지표 추출"""
        metrics = {
            'revenue': None,  # 매출액
            'operating_profit': None,  # 영업이익
            'net_income': None,  # 당기순이익
            'total_assets': None,  # 총자산
            'total_liabilities': None,  # 총부채
            'equity': None,  # 자본
            'current_assets': None,  # 유동자산
            'current_liabilities': None,  # 유동부채
            'debt_ratio': None,  # 부채비율
            'roe': None,  # ROE
            'roa': None,  # ROA
            'operating_margin': None,  # 영업이익률
            'current_ratio': None,  # 유동비율
        }
        
        # 가장 최근 재무제표 찾기
        latest_fs = None
        latest_key = None
        if financial_statements:
            sorted_keys = sorted(financial_statements.keys(), reverse=True)
            if sorted_keys:
                latest_key = sorted_keys[0]
                latest_fs = financial_statements[latest_key]
        
        if not latest_fs:
            return metrics
        
        # 재무제표 데이터 파싱
        for item in latest_fs:
            account_nm = item.get('account_nm', '')
            thstrm_amount = item.get('thstrm_amount', '0')
            
            try:
                amount = int(thstrm_amount) if thstrm_amount else 0
            except:
                amount = 0
            
            # 매출액
            if '매출액' in account_nm or '수익(매출액)' in account_nm:
                if metrics['revenue'] is None:
                    metrics['revenue'] = amount
            
            # 영업이익
            if '영업이익' in account_nm:
                if metrics['operating_profit'] is None:
                    metrics['operating_profit'] = amount
            
            # 당기순이익
            if '당기순이익' in account_nm or '순이익' in account_nm:
                if metrics['net_income'] is None:
                    metrics['net_income'] = amount
            
            # 총자산
            if '자산총계' in account_nm or '총자산' in account_nm:
                if metrics['total_assets'] is None:
                    metrics['total_assets'] = amount
            
            # 총부채
            if '부채총계' in account_nm or '총부채' in account_nm:
                if metrics['total_liabilities'] is None:
                    metrics['total_liabilities'] = amount
            
            # 자본
            if '자본총계' in account_nm or '총자본' in account_nm:
                if metrics['equity'] is None:
                    metrics['equity'] = amount
            
            # 유동자산
            if '유동자산' in account_nm:
                if metrics['current_assets'] is None:
                    metrics['current_assets'] = amount
            
            # 유동부채
            if '유동부채' in account_nm:
                if metrics['current_liabilities'] is None:
                    metrics['current_liabilities'] = amount
        
        # 부채비율 계산
        if metrics['equity'] and metrics['total_liabilities']:
            if metrics['equity'] > 0:
                metrics['debt_ratio'] = (metrics['total_liabilities'] / metrics['equity']) * 100
        
        # ROE 계산
        if metrics['equity'] and metrics['net_income']:
            if metrics['equity'] > 0:
                metrics['roe'] = (metrics['net_income'] / metrics['equity']) * 100
        
        # ROA 계산
        if metrics['total_assets'] and metrics['net_income']:
            if metrics['total_assets'] > 0:
                metrics['roa'] = (metrics['net_income'] / metrics['total_assets']) * 100
        
        # 영업이익률 계산
        if metrics['revenue'] and metrics['operating_profit']:
            if metrics['revenue'] > 0:
                metrics['operating_margin'] = (metrics['operating_profit'] / metrics['revenue']) * 100
        
        # 유동비율 계산
        if metrics['current_assets'] and metrics['current_liabilities']:
            if metrics['current_liabilities'] > 0:
                metrics['current_ratio'] = metrics['current_assets'] / metrics['current_liabilities']
        
        return metrics
    
    def _compare_with_industry_average(self, metrics: Dict[str, Any], industry: str = 'default') -> Dict[str, Any]:
        """산업별 평균과 비교"""
        industry_avg = self.industry_averages.get(industry, self.industry_averages['default'])
        comparison = {
            'debt_ratio_score': 0,
            'roe_score': 0,
            'roa_score': 0,
            'operating_margin_score': 0,
            'current_ratio_score': 0,
            'total_score': 0
        }
        
        # 부채비율 비교 (낮을수록 좋음)
        if metrics.get('debt_ratio') is not None:
            if metrics['debt_ratio'] < industry_avg['debt_ratio']:
                comparison['debt_ratio_score'] = 20
            elif metrics['debt_ratio'] < industry_avg['debt_ratio'] * 1.5:
                comparison['debt_ratio_score'] = 10
            else:
                comparison['debt_ratio_score'] = -10
        
        # ROE 비교 (높을수록 좋음)
        if metrics.get('roe') is not None:
            if metrics['roe'] > industry_avg['roe'] * 1.5:
                comparison['roe_score'] = 20
            elif metrics['roe'] > industry_avg['roe']:
                comparison['roe_score'] = 15
            elif metrics['roe'] > industry_avg['roe'] * 0.5:
                comparison['roe_score'] = 5
            else:
                comparison['roe_score'] = -10
        
        # ROA 비교 (높을수록 좋음)
        if metrics.get('roa') is not None:
            if metrics['roa'] > industry_avg['roa'] * 1.5:
                comparison['roa_score'] = 20
            elif metrics['roa'] > industry_avg['roa']:
                comparison['roa_score'] = 15
            elif metrics['roa'] > industry_avg['roa'] * 0.5:
                comparison['roa_score'] = 5
            else:
                comparison['roa_score'] = -10
        
        # 영업이익률 비교 (높을수록 좋음)
        if metrics.get('operating_margin') is not None:
            if metrics['operating_margin'] > industry_avg['operating_margin'] * 1.5:
                comparison['operating_margin_score'] = 20
            elif metrics['operating_margin'] > industry_avg['operating_margin']:
                comparison['operating_margin_score'] = 15
            elif metrics['operating_margin'] > 0:
                comparison['operating_margin_score'] = 5
            else:
                comparison['operating_margin_score'] = -20
        
        # 유동비율 비교 (높을수록 좋음, 단 너무 높으면 비효율)
        if metrics.get('current_ratio') is not None:
            if 1.5 <= metrics['current_ratio'] <= 3.0:
                comparison['current_ratio_score'] = 20
            elif metrics['current_ratio'] > 3.0:
                comparison['current_ratio_score'] = 10
            elif metrics['current_ratio'] >= 1.0:
                comparison['current_ratio_score'] = 5
            else:
                comparison['current_ratio_score'] = -10
        
        comparison['total_score'] = sum([
            comparison['debt_ratio_score'],
            comparison['roe_score'],
            comparison['roa_score'],
            comparison['operating_margin_score'],
            comparison['current_ratio_score']
        ])
        
        return comparison
    
    def _analyze_financial_health(self, metrics: Dict[str, Any], industry_comparison: Dict[str, Any]) -> Dict[str, Any]:
        """재무 건전성 분석"""
        analysis = {
            'score': 0,  # 0-100 점수
            'strengths': [],
            'weaknesses': [],
            'recommendations': []
        }
        
        # 산업 평균 대비 점수 반영
        analysis['score'] = max(0, min(100, 50 + industry_comparison['total_score']))
        
        # 부채비율 분석
        if metrics.get('debt_ratio') is not None:
            if industry_comparison['debt_ratio_score'] >= 15:
                analysis['strengths'].append(f"부채비율이 산업 평균 대비 양호합니다 ({metrics['debt_ratio']:.1f}%)")
            elif industry_comparison['debt_ratio_score'] < 0:
                analysis['weaknesses'].append(f"부채비율이 산업 평균 대비 높습니다 ({metrics['debt_ratio']:.1f}%)")
        
        # ROE 분석
        if metrics.get('roe') is not None:
            if industry_comparison['roe_score'] >= 15:
                analysis['strengths'].append(f"ROE가 산업 평균 대비 우수합니다 ({metrics['roe']:.1f}%)")
            elif industry_comparison['roe_score'] < 0:
                analysis['weaknesses'].append(f"ROE가 산업 평균 대비 낮습니다 ({metrics['roe']:.1f}%)")
        
        # ROA 분석
        if metrics.get('roa') is not None:
            if industry_comparison['roa_score'] >= 15:
                analysis['strengths'].append(f"ROA가 산업 평균 대비 우수합니다 ({metrics['roa']:.1f}%)")
            elif industry_comparison['roa_score'] < 0:
                analysis['weaknesses'].append(f"ROA가 산업 평균 대비 낮습니다 ({metrics['roa']:.1f}%)")
        
        # 영업이익률 분석
        if metrics.get('operating_margin') is not None:
            if industry_comparison['operating_margin_score'] >= 15:
                analysis['strengths'].append(f"영업이익률이 산업 평균 대비 우수합니다 ({metrics['operating_margin']:.1f}%)")
            elif industry_comparison['operating_margin_score'] < 0:
                analysis['weaknesses'].append(f"영업이익률이 마이너스입니다 ({metrics['operating_margin']:.1f}%)")
        
        return analysis
    
    def _prepare_ml_features(self, metrics: Dict[str, Any], stock_indicators: Dict[str, Any]) -> np.ndarray:
        """ML 모델 입력용 feature 벡터 생성"""
        features = []
        
        # 재무 지표
        features.append(metrics.get('debt_ratio', 0) or 0)
        features.append(metrics.get('roe', 0) or 0)
        features.append(metrics.get('roa', 0) or 0)
        features.append(metrics.get('operating_margin', 0) or 0)
        features.append(metrics.get('current_ratio', 0) or 0)
        
        # 주가 지표
        features.append(stock_indicators.get('price_change_1m', 0) or 0)
        features.append(stock_indicators.get('price_change_3m', 0) or 0)
        features.append(stock_indicators.get('volatility_1m', 0) or 0)
        features.append(stock_indicators.get('price_vs_high_52w', 0) or 0)
        features.append(stock_indicators.get('volume_ratio', 1) or 1)
        
        return np.array(features).reshape(1, -1)
    
    def _ml_predict(self, features: np.ndarray) -> Dict[str, Any]:
        """ML 모델을 사용한 예측 (간단한 규칙 기반으로 대체)"""
        # 실제로는 학습된 모델을 사용해야 하지만, 여기서는 규칙 기반으로 대체
        debt_ratio = features[0, 0]
        roe = features[0, 1]
        roa = features[0, 2]
        operating_margin = features[0, 3]
        price_change_1m = features[0, 5]
        
        score = 50
        
        # 재무 지표 기반 점수
        if debt_ratio < 100:
            score += 10
        if roe > 10:
            score += 10
        if roa > 5:
            score += 10
        if operating_margin > 5:
            score += 10
        
        # 주가 동향 기반 점수
        if price_change_1m > 5:
            score += 5
        elif price_change_1m < -10:
            score -= 10
        
        score = max(0, min(100, score))
        
        if score >= 70:
            opinion = "매수"
            confidence = min(90, 50 + score - 70)
        elif score >= 40:
            opinion = "보유"
            confidence = 50
        else:
            opinion = "매도"
            confidence = min(90, 50 + (40 - score))
        
        return {
            'opinion': opinion,
            'confidence': confidence,
            'ml_score': score
        }
    
    def _generate_llm_opinion(self, company_info: Dict[str, Any], 
                             metrics: Dict[str, Any], 
                             financial_analysis: Dict[str, Any],
                             stock_indicators: Dict[str, Any],
                             disclosures: List[Dict[str, Any]],
                             ml_prediction: Dict[str, Any]) -> Dict[str, Any]:
        """LLM을 사용하여 매매 의견 생성"""
        if not self.llm:
            return self._generate_basic_opinion(metrics, financial_analysis, ml_prediction)
        
        from langchain.schema import HumanMessage, SystemMessage
        
        # 프롬프트 구성
        system_prompt = """당신은 전문 증권 애널리스트입니다. 
기업의 재무제표, 공시 정보, 주가 정보를 종합적으로 분석하여 주식 매매 의견(매수/매도/보유)을 제시해야 합니다.
의견은 객관적이고 신중해야 하며, 근거를 명확히 제시해야 합니다."""

        # 데이터 요약
        company_name = company_info.get('corp_name', '') if company_info else '알 수 없음'
        
        # 재무 지표 포맷팅 (None 값 처리)
        revenue = metrics.get('revenue')
        revenue_str = f"{revenue:,}원" if revenue is not None else "N/A"
        
        operating_profit = metrics.get('operating_profit')
        operating_profit_str = f"{operating_profit:,}원" if operating_profit is not None else "N/A"
        
        net_income = metrics.get('net_income')
        net_income_str = f"{net_income:,}원" if net_income is not None else "N/A"
        
        debt_ratio = metrics.get('debt_ratio')
        debt_ratio_str = f"{debt_ratio:.1f}%" if debt_ratio is not None else "N/A"
        
        roe = metrics.get('roe')
        roe_str = f"{roe:.1f}%" if roe is not None else "N/A"
        
        roa = metrics.get('roa')
        roa_str = f"{roa:.1f}%" if roa is not None else "N/A"
        
        operating_margin = metrics.get('operating_margin')
        operating_margin_str = f"{operating_margin:.1f}%" if operating_margin is not None else "N/A"
        
        metrics_summary = f"""
주요 재무 지표:
- 매출액: {revenue_str}
- 영업이익: {operating_profit_str}
- 당기순이익: {net_income_str}
- 부채비율: {debt_ratio_str}
- ROE: {roe_str}
- ROA: {roa_str}
- 영업이익률: {operating_margin_str}
"""
        
        # 주가 지표 포맷팅 (None 값 처리)
        current_price = stock_indicators.get('current_price')
        current_price_str = f"{current_price:,}원" if current_price is not None else "N/A"
        
        price_change_1m = stock_indicators.get('price_change_1m')
        price_change_1m_str = f"{price_change_1m:.2f}%" if price_change_1m is not None else "N/A"
        
        price_change_3m = stock_indicators.get('price_change_3m')
        price_change_3m_str = f"{price_change_3m:.2f}%" if price_change_3m is not None else "N/A"
        
        volatility_1m = stock_indicators.get('volatility_1m')
        volatility_1m_str = f"{volatility_1m:.2f}%" if volatility_1m is not None else "N/A"
        
        stock_summary = f"""
주가 지표:
- 현재가: {current_price_str}
- 1개월 수익률: {price_change_1m_str}
- 3개월 수익률: {price_change_3m_str}
- 변동성: {volatility_1m_str}
"""
        
        analysis_summary = f"""
재무 건전성 점수: {financial_analysis.get('score', 0)}/100
ML 모델 예측: {ml_prediction.get('opinion', 'N/A')} (신뢰도: {ml_prediction.get('confidence', 0)}%)
강점: {', '.join(financial_analysis.get('strengths', []))}
약점: {', '.join(financial_analysis.get('weaknesses', []))}
"""
        
        disclosure_summary = ""
        if disclosures:
            recent_disclosures = disclosures[:5]  # 최근 5개만
            disclosure_summary = "\n최근 공시 정보:\n"
            for disc in recent_disclosures:
                disclosure_summary += f"- {disc.get('report_nm', '')}: {disc.get('rcept_dt', '')}\n"
        
        human_prompt = f"""
다음 정보를 바탕으로 {company_name}의 주식에 대한 매매 의견을 작성해주세요.

{metrics_summary}

{stock_summary}

{analysis_summary}

{disclosure_summary}

다음 형식으로 JSON 응답을 제공해주세요:
{{
    "opinion": "매수" 또는 "매도" 또는 "보유",
    "confidence": 0-100 사이의 신뢰도 점수,
    "summary": "의견 요약 (2-3문장)",
    "reasons": ["이유1", "이유2", "이유3"],
    "risks": ["리스크1", "리스크2"],
    "target_price_range": "목표가 범위 (있는 경우)",
    "investment_horizon": "투자 기간 권장사항"
}}
"""
        
        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]
            
            response = self.llm.invoke(messages)
            content = response.content
            
            # JSON 파싱 시도
            try:
                # JSON 코드 블록 제거
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                opinion = json.loads(content)
                return opinion
            except json.JSONDecodeError:
                # JSON 파싱 실패 시 기본 형식으로 변환
                return {
                    "opinion": "보유",
                    "confidence": 50,
                    "summary": content[:200],
                    "reasons": ["LLM 분석 결과"],
                    "risks": ["데이터 부족"],
                    "target_price_range": "N/A",
                    "investment_horizon": "중기"
                }
        except Exception as e:
            print(f"LLM 의견 생성 오류: {e}")
            return self._generate_basic_opinion(metrics, financial_analysis, ml_prediction)
    
    def _generate_basic_opinion(self, metrics: Dict[str, Any], 
                                financial_analysis: Dict[str, Any],
                                ml_prediction: Dict[str, Any]) -> Dict[str, Any]:
        """기본 분석 로직을 사용한 의견 생성"""
        # ML 예측과 재무 분석을 결합
        score = (financial_analysis.get('score', 50) + ml_prediction.get('ml_score', 50)) / 2
        
        if score >= 70:
            opinion = "매수"
            confidence = min(90, 50 + score - 70)
        elif score >= 40:
            opinion = "보유"
            confidence = 50
        else:
            opinion = "매도"
            confidence = min(90, 50 + (40 - score))
        
        return {
            "opinion": opinion,
            "confidence": confidence,
            "summary": f"재무 건전성 점수 {financial_analysis.get('score', 0)}점과 ML 모델 예측 {ml_prediction.get('ml_score', 0)}점을 종합하여 {opinion} 의견을 제시합니다.",
            "reasons": financial_analysis.get('strengths', []) + financial_analysis.get('recommendations', []),
            "risks": financial_analysis.get('weaknesses', []),
            "target_price_range": "N/A",
            "investment_horizon": "중기"
        }
    
    def analyze(self, company_summary: Dict[str, Any], stock_indicators: Dict[str, Any]) -> Dict[str, Any]:
        """
        기업 정보를 분석하여 매매 의견 생성
        
        Args:
            company_summary: OpenDartClient.get_company_summary()의 결과
            stock_indicators: StockDataReader.calculate_technical_indicators()의 결과
            
        Returns:
            분석 결과 및 매매 의견
        """
        # 재무 지표 추출
        metrics = self._extract_financial_metrics(company_summary.get('financial_statements', {}))
        
        # 산업 평균과 비교
        industry_comparison = self._compare_with_industry_average(metrics)
        
        # 재무 건전성 분석
        financial_analysis = self._analyze_financial_health(metrics, industry_comparison)
        
        # ML 모델 예측
        features = self._prepare_ml_features(metrics, stock_indicators)
        ml_prediction = self._ml_predict(features)
        
        # LLM을 사용한 의견 생성
        llm_opinion = self._generate_llm_opinion(
            company_summary.get('company_info', {}),
            metrics,
            financial_analysis,
            stock_indicators,
            company_summary.get('recent_disclosures', []),
            ml_prediction
        )
        
        return {
            'company_info': company_summary.get('company_info', {}),
            'financial_metrics': metrics,
            'stock_indicators': stock_indicators,
            'industry_comparison': industry_comparison,
            'financial_analysis': financial_analysis,
            'ml_prediction': ml_prediction,
            'recent_disclosures': company_summary.get('recent_disclosures', [])[:10],
            'opinion': llm_opinion,
            'analysis_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
