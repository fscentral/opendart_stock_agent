"""
FinanceDataReader를 사용한 주가 정보 수집 모듈
"""
import FinanceDataReader as fdr
import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import numpy as np


class StockDataReader:
    """FinanceDataReader를 사용하여 주가 정보를 수집하는 클래스"""
    
    def __init__(self):
        """초기화"""
        pass
    
    def get_stock_price(self, stock_code: str, start_date: Optional[str] = None, 
                       end_date: Optional[str] = None) -> pd.DataFrame:
        """
        주가 정보 조회
        
        Args:
            stock_code: 종목코드 (6자리, 예: "005930" for 삼성전자)
            start_date: 시작일 (YYYY-MM-DD 형식, None이면 1년 전)
            end_date: 종료일 (YYYY-MM-DD 형식, None이면 오늘)
            
        Returns:
            주가 정보 DataFrame
        """
        if not stock_code or pd.isna(stock_code) or stock_code == '':
            return pd.DataFrame()
        
        # 종목코드가 6자리가 아니면 빈 DataFrame 반환
        stock_code_str = str(stock_code).zfill(6)
        
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        
        try:
            df = fdr.DataReader(stock_code_str, start_date, end_date)
            return df
        except Exception as e:
            print(f"주가 정보 조회 오류 ({stock_code_str}): {e}")
            return pd.DataFrame()
    
    def calculate_technical_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        기술적 지표 계산
        
        Args:
            df: 주가 정보 DataFrame
            
        Returns:
            기술적 지표 딕셔너리
        """
        if df.empty:
            return {}
        
        indicators = {}
        
        try:
            # 기본 통계
            if 'Close' in df.columns:
                close_prices = df['Close']
                indicators['current_price'] = float(close_prices.iloc[-1]) if len(close_prices) > 0 else None
                indicators['price_change_1d'] = float(close_prices.pct_change().iloc[-1] * 100) if len(close_prices) > 1 else None
                indicators['price_change_1w'] = float(close_prices.pct_change(periods=5).iloc[-1] * 100) if len(close_prices) > 5 else None
                indicators['price_change_1m'] = float(close_prices.pct_change(periods=20).iloc[-1] * 100) if len(close_prices) > 20 else None
                indicators['price_change_3m'] = float(close_prices.pct_change(periods=60).iloc[-1] * 100) if len(close_prices) > 60 else None
                indicators['price_change_1y'] = float(close_prices.pct_change(periods=252).iloc[-1] * 100) if len(close_prices) > 252 else None
                
                # 변동성
                indicators['volatility_1m'] = float(close_prices.pct_change().tail(20).std() * np.sqrt(252) * 100) if len(close_prices) > 20 else None
                indicators['volatility_3m'] = float(close_prices.pct_change().tail(60).std() * np.sqrt(252) * 100) if len(close_prices) > 60 else None
                
                # 이동평균
                indicators['ma_20'] = float(close_prices.tail(20).mean()) if len(close_prices) >= 20 else None
                indicators['ma_60'] = float(close_prices.tail(60).mean()) if len(close_prices) >= 60 else None
                indicators['ma_120'] = float(close_prices.tail(120).mean()) if len(close_prices) >= 120 else None
                
                # 최고/최저
                indicators['high_52w'] = float(close_prices.tail(252).max()) if len(close_prices) >= 252 else float(close_prices.max())
                indicators['low_52w'] = float(close_prices.tail(252).min()) if len(close_prices) >= 252 else float(close_prices.min())
                
                # 현재가 대비 52주 고점/저점 비율
                if indicators['current_price'] and indicators['high_52w']:
                    indicators['price_vs_high_52w'] = (indicators['current_price'] / indicators['high_52w'] - 1) * 100
                if indicators['current_price'] and indicators['low_52w']:
                    indicators['price_vs_low_52w'] = (indicators['current_price'] / indicators['low_52w'] - 1) * 100
            
            # 거래량
            if 'Volume' in df.columns:
                volume = df['Volume']
                indicators['avg_volume_20d'] = float(volume.tail(20).mean()) if len(volume) >= 20 else None
                indicators['current_volume'] = float(volume.iloc[-1]) if len(volume) > 0 else None
                if indicators['avg_volume_20d'] and indicators['current_volume']:
                    indicators['volume_ratio'] = indicators['current_volume'] / indicators['avg_volume_20d'] if indicators['avg_volume_20d'] > 0 else None
            
        except Exception as e:
            print(f"기술적 지표 계산 오류: {e}")
        
        return indicators
    
    def get_market_index(self, index_code: str = "KS11", start_date: Optional[str] = None,
                        end_date: Optional[str] = None) -> pd.DataFrame:
        """
        시장 지수 조회
        
        Args:
            index_code: 지수 코드 (KS11: 코스피, KQ11: 코스닥)
            start_date: 시작일
            end_date: 종료일
            
        Returns:
            지수 정보 DataFrame
        """
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        
        try:
            df = fdr.DataReader(index_code, start_date, end_date)
            return df
        except Exception as e:
            print(f"시장 지수 조회 오류 ({index_code}): {e}")
            return pd.DataFrame()

