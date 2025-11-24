"""
OpenDART API 클라이언트 모듈
기업 정보 및 공시 정보를 가져오는 기능 제공
"""
import os
from typing import Dict, List, Optional, Any
import requests
import pandas as pd
from datetime import datetime, timedelta


class OpenDartClient:
    """OpenDART API를 사용하여 기업 정보를 가져오는 클라이언트"""
    
    def __init__(self, api_key: str, corpcode_csv_path: str = "corpcode.csv"):
        """
        Args:
            api_key: OpenDART API 키
            corpcode_csv_path: 기업 코드 CSV 파일 경로
        """
        self.api_key = api_key
        self.base_url = "https://opendart.fss.or.kr/api"
        self.corpcode_csv_path = corpcode_csv_path
        self._corpcode_df = None
    
    def _load_corpcode_df(self) -> pd.DataFrame:
        """corpcode.csv 파일 로드"""
        if self._corpcode_df is None:
            try:
                self._corpcode_df = pd.read_csv(self.corpcode_csv_path, encoding='utf-8', dtype=str)
            except UnicodeDecodeError:
                # UTF-8 실패 시 다른 인코딩 시도
                try:
                    self._corpcode_df = pd.read_csv(self.corpcode_csv_path, encoding='cp949', dtype=str)
                except:
                    self._corpcode_df = pd.read_csv(self.corpcode_csv_path, encoding='euc-kr', dtype=str)
            # corp_code를 문자열로 변환하고 공백 제거
            if 'corp_code' in self._corpcode_df.columns:
                self._corpcode_df['corp_code'] = self._corpcode_df['corp_code'].astype(str).str.strip()
        return self._corpcode_df
    
    def _request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """API 요청을 수행하는 내부 메서드"""
        params['crtfc_key'] = self.api_key
        url = f"{self.base_url}/{endpoint}"
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f"API 요청 실패: {str(e)}")
    
    def search_company(self, company_name: str) -> List[Dict[str, Any]]:
        """
        기업명으로 기업 검색 (corpcode.csv 사용)
        
        Args:
            company_name: 검색할 기업명
            
        Returns:
            검색된 기업 목록
        """
        df = self._load_corpcode_df()
        
        if df.empty:
            return []
        
        # 회사명으로 검색 (부분 일치)
        matches = df[df['corp_name'].str.contains(company_name, na=False, case=False)]
        
        if matches.empty:
            return []
        
        # 최대 20개까지만 반환
        return matches.head(20).to_dict('records')
    
    def get_company_info(self, corp_code: str) -> Dict[str, Any]:
        """
        기업 기본 정보 조회 (corpcode.csv에서 조회)
        
        Args:
            corp_code: 기업 고유번호
            
        Returns:
            기업 기본 정보
        """
        df = self._load_corpcode_df()
        
        if df.empty:
            return {}
        
        # corp_code를 문자열로 변환하고 공백 제거
        corp_code = str(corp_code).strip()
        
        # 정확히 일치하는 경우
        match = df[df['corp_code'] == corp_code]
        
        if match.empty:
            # 앞에 0이 빠진 경우를 대비하여 zfill로 8자리 맞춰서 재시도
            if len(corp_code) < 8:
                corp_code_padded = corp_code.zfill(8)
                match = df[df['corp_code'] == corp_code_padded]
        
        if match.empty:
            return {}
        
        return match.iloc[0].to_dict()
    
    def get_financial_statements(self, corp_code: str, bsns_year: str, reprt_code: str = "11013") -> Dict[str, Any]:
        """
        재무제표 조회
        
        Args:
            corp_code: 기업 고유번호
            bsns_year: 사업연도 (예: "2023")
            reprt_code: 보고서 코드 (11013: 1분기, 11012: 반기, 11014: 3분기, 11011: 사업보고서)
            
        Returns:
            재무제표 정보
        """
        endpoint = "fnlttSinglAcnt.json"
        params = {
            'corp_code': corp_code,
            'bsns_year': bsns_year,
            'reprt_code': reprt_code
        }
        
        result = self._request(endpoint, params)
        
        if result.get('status') == '000':
            return result.get('list', [])
        else:
            raise Exception(f"재무제표 조회 실패: {result.get('message', '알 수 없는 오류')}")
    
    def get_recent_disclosures(self, corp_code: str, bgn_de: Optional[str] = None, 
                              end_de: Optional[str] = None, 
                              last_reprt_at: Optional[str] = None,
                              pblntf_ty: Optional[str] = None) -> Dict[str, Any]:
        """
        최근 공시 정보 조회 (OpenDART API 개발 가이드 기준)
        
        Args:
            corp_code: 기업 고유번호
            bgn_de: 시작일 (YYYYMMDD 형식, None이면 end_de와 동일)
            end_de: 종료일 (YYYYMMDD 형식, None이면 오늘)
            last_reprt_at: 최종보고서 검색여부 (Y/N, None이면 N)
            pblntf_ty: 공시유형 (A:정기공시, B:주요사항보고, C:발행공시, D:지분공시, E:기타공시, F:외부감사관련, G:펀드공시)
            
        Returns:
            공시 정보 목록
        """
        if end_de is None:
            end_de = datetime.now().strftime("%Y%m%d")
        if bgn_de is None:
            bgn_de = end_de  # 기본값은 end_de와 동일
        
        endpoint = "list.json"
        params = {
            'corp_code': corp_code,
            'bgn_de': bgn_de,
            'end_de': end_de
        }
        
        # 선택적 파라미터 추가
        if last_reprt_at:
            params['last_reprt_at'] = last_reprt_at
        if pblntf_ty:
            params['pblntf_ty'] = pblntf_ty
        
        result = self._request(endpoint, params)
        
        if result.get('status') == '000':
            return {
                'total_count': result.get('total_count', 0),
                'total_page': result.get('total_page', 0),
                'page_no': result.get('page_no', 1),
                'page_count': result.get('page_count', 0),
                'list': result.get('list', [])
            }
        else:
            raise Exception(f"공시 정보 조회 실패: {result.get('message', '알 수 없는 오류')}")
    
    def get_company_summary(self, corp_code: str) -> Dict[str, Any]:
        """
        기업 요약 정보 조회 (재무제표 + 공시 정보)
        
        Args:
            corp_code: 기업 고유번호
            
        Returns:
            기업 요약 정보
        """
        current_year = datetime.now().year
        summary = {
            'corp_code': corp_code,
            'company_info': None,
            'financial_statements': {},
            'recent_disclosures': []
        }
        
        # 기업 기본 정보
        try:
            summary['company_info'] = self.get_company_info(corp_code)
        except Exception as e:
            print(f"기업 정보 조회 오류: {e}")
        
        # 최근 재무제표 (최근 2년)
        for year in [current_year, current_year - 1]:
            for reprt_code in ["11011", "11014", "11012", "11013"]:  # 사업보고서, 3분기, 반기, 1분기
                try:
                    fs = self.get_financial_statements(corp_code, str(year), reprt_code)
                    if fs:
                        summary['financial_statements'][f"{year}_{reprt_code}"] = fs
                        break  # 가장 최근 보고서만 가져옴
                except Exception as e:
                    continue
        
        # 최근 공시 정보 (최근 30일)
        try:
            disclosures = self.get_recent_disclosures(corp_code)
            # 최대 20개까지만 가져오기
            summary['recent_disclosures'] = disclosures.get('list', [])[:20]
        except Exception as e:
            print(f"공시 정보 조회 오류: {e}")
        
        return summary
