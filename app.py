import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
import streamlit as st
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# =========================================================
# 1. 화면 설정
# =========================================================

st.set_page_config(
    page_title="OpenDART 영업현금흐름 분석",
    page_icon="💵",
    layout="wide",
)

st.title("💵 OpenDART 기반 영업현금흐름 해석 지원 시스템")

st.subheader("프로젝트 목적")

st.write(
    "본 프로그램은 영업현금흐름이 증가하거나 감소한 원인을 "
    "운전자본 관점에서 분석하기 위해 개발되었습니다."
)

st.write(
    "매출채권과 재고자산의 변동을 매출 증감과 함께 교차 검증하여 "
    "회수효율 개선 가능성, 재고관리 개선 가능성, 재고 누적 가능성, "
    "영업규모 축소 영향 등을 자동으로 해석합니다."
)

with st.expander("왜 이 항목을 분석하나요?", expanded=True):
    st.write(
        "영업현금흐름은 감가상각비, 법인세비용, 운전자본 변동 등 "
        "다양한 조정항목이 함께 반영되어 산출됩니다."
    )

    st.write(
        "그러나 모든 조정항목을 자동으로 분석하려면 기업별 계정명과 "
        "공시방식의 차이, 여러 계정 간의 연관관계까지 함께 고려해야 하므로 "
        "구현 범위가 매우 커집니다."
    )

    st.write(
        "따라서 본 프로젝트에서는 해석 로직을 명확하게 구현할 수 있으면서도, "
        "영업현금흐름 해석에 의미 있는 정보를 제공하는 운전자본 항목인 "
        "매출채권과 재고자산에 분석 범위를 한정했습니다."
    )

    st.write(
        "다만 서비스 중심 기업은 재고자산이 영업활동에서 차지하는 중요도가 "
        "낮을 수 있습니다. 따라서 재고자산을 매출액과 비교하여 중요도를 먼저 "
        "판단하고, 중요도가 낮은 경우에는 재고 분석 결과를 참고정보로 제한합니다."
    )

st.info(
    "본 프로그램은 기업 전체의 재무건전성을 확정적으로 평가하는 도구가 아닙니다. "
    "매출채권과 재고자산 변동이 영업현금흐름 해석에 미치는 영향을 확인하는 "
    "보조 도구입니다."
)


# =========================================================
# 2. API 키 불러오기
# =========================================================

try:
    API_KEY = str(st.secrets["DART_API_KEY"]).strip()

    if not API_KEY:
        raise ValueError("API 키가 비어 있습니다.")

except Exception:
    st.error(
        "OpenDART API 키가 설정되지 않았습니다. "
        "Streamlit의 Settings → Secrets에 다음과 같이 입력해주세요.\n\n"
        'DART_API_KEY = "발급받은 API 키"'
    )
    st.stop()


# =========================================================
# 3. 공통 함수
# =========================================================

def normalize_text(text: str) -> str:
    if text is None:
        return ""

    return re.sub(
        r"[^가-힣a-zA-Z0-9]",
        "",
        str(text),
    ).lower()


def to_number(value) -> Optional[float]:
    if value is None:
        return None

    text = str(value).strip().replace(",", "")

    if text in {"", "-", "null", "None"}:
        return None

    if text.startswith("(") and text.endswith(")"):
        text = f"-{text[1:-1]}"

    try:
        return float(text)

    except (ValueError, TypeError):
        return None


def format_amount(value: Optional[float]) -> str:
    if value is None:
        return "확인 불가"

    return f"{value / 100_000_000:,.1f}억 원"


def calculate_growth(
    current: Optional[float],
    previous: Optional[float],
) -> Optional[float]:

    if current is None or previous is None or previous == 0:
        return None

    return (current - previous) / abs(previous) * 100


def calculate_ratio(
    numerator: Optional[float],
    denominator: Optional[float],
) -> Optional[float]:

    if numerator is None or denominator is None or denominator == 0:
        return None

    return numerator / abs(denominator) * 100


def format_percentage(value: Optional[float]) -> str:
    if value is None:
        return "계산 불가"

    return f"{value:+.1f}%"


def format_plain_percentage(value: Optional[float]) -> str:
    if value is None:
        return "계산 불가"

    return f"{value:.1f}%"


def format_percentage_point(value: Optional[float]) -> str:
    if value is None:
        return "계산 불가"

    sign = "+" if value > 0 else ""

    return f"{sign}{value:.1f}%p"


# =========================================================
# 4. OpenDART 안정화 요청 + 로컬 폴백 캐시
# =========================================================

CACHE_FILE = Path(__file__).resolve().parent / "financial_api_cache.json"


def _cache_key(corp_code: str, business_year: int, fs_division: str) -> str:
    return f"{corp_code}|{business_year}|{fs_division}"


def _read_api_cache() -> dict:
    if not CACHE_FILE.exists():
        return {}
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _write_api_cache(cache: dict) -> None:
    try:
        CACHE_FILE.write_text(
            json.dumps(cache, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        # Streamlit 실행 환경이 쓰기 제한 상태여도 분석은 계속합니다.
        pass


@st.cache_resource(show_spinner=False)
def get_http_session() -> requests.Session:
    """연결을 재사용해 TLS 연결 지연을 줄입니다."""
    session = requests.Session()
    retry = Retry(
        total=1,
        connect=1,
        read=1,
        status=1,
        backoff_factor=0.35,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(
        max_retries=retry,
        pool_connections=10,
        pool_maxsize=10,
    )
    session.mount("https://", adapter)
    session.headers.update({
        "User-Agent": "OpenDART-Cashflow-Analyzer/1.0",
        "Accept": "application/json",
        "Connection": "keep-alive",
    })
    return session


def request_with_retry(
    url: str,
    params: dict,
    max_attempts: int = 2,
) -> requests.Response:
    """
    빠른 실패와 짧은 재시도를 적용합니다.
    긴 대기 대신 1회 재시도 후 로컬 캐시로 전환할 수 있게 합니다.
    """
    session = get_http_session()
    last_error = None

    for attempt in range(1, max_attempts + 1):
        try:
            response = session.get(
                url,
                params=params,
                timeout=(5, 18),
            )
            response.raise_for_status()
            return response
        except (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError,
        ) as error:
            last_error = error
            if attempt < max_attempts:
                time.sleep(0.6 * attempt)

    raise ConnectionError(
        "OpenDART 실시간 연결이 지연되고 있습니다."
    ) from last_error


# =========================================================
# 5. 기업 고유번호 CSV
# =========================================================

@st.cache_data(show_spinner=False)
def load_corp_codes() -> pd.DataFrame:

    csv_path = (
        Path(__file__).resolve().parent
        / "corp_code.csv"
    )

    if not csv_path.exists():
        raise FileNotFoundError(
            "corp_code.csv 파일을 찾을 수 없습니다. "
            "app.py와 같은 폴더에 저장해주세요."
        )

    dataframe = pd.read_csv(
        csv_path,
        dtype=str,
        encoding="utf-8-sig",
    )

    required_columns = {
        "corp_code",
        "corp_name",
        "stock_code",
    }

    if not required_columns.issubset(dataframe.columns):
        raise ValueError(
            "corp_code.csv의 열 구성이 올바르지 않습니다."
        )

    dataframe = dataframe.fillna("")

    dataframe["corp_code"] = (
        dataframe["corp_code"]
        .astype(str)
        .str.zfill(8)
    )

    return dataframe


def find_company(
    company_name: str,
    corporation_df: pd.DataFrame,
) -> Optional[dict]:

    search_name = company_name.strip()

    if not search_name:
        return None

    exact_match = corporation_df[
        corporation_df["corp_name"] == search_name
    ]

    if not exact_match.empty:
        return exact_match.iloc[0].to_dict()

    partial_match = corporation_df[
        corporation_df["corp_name"].str.contains(
            search_name,
            case=False,
            regex=False,
            na=False,
        )
    ]

    if partial_match.empty:
        return None

    listed_match = partial_match[
        partial_match["stock_code"].str.strip() != ""
    ]

    if not listed_match.empty:
        return listed_match.iloc[0].to_dict()

    return partial_match.iloc[0].to_dict()


# =========================================================
# 6. OpenDART 재무제표 조회
# =========================================================

@st.cache_data(
    ttl=86400,
    show_spinner=False,
)
def fetch_financial_statement_raw(
    corp_code: str,
    business_year: int,
    fs_division: str,
) -> pd.DataFrame:

    url = (
        "https://opendart.fss.or.kr/api/"
        "fnlttSinglAcntAll.json"
    )

    params = {
        "crtfc_key": API_KEY,
        "corp_code": corp_code,
        "bsns_year": str(business_year),
        "reprt_code": "11011",
        "fs_div": fs_division,
    }

    key = _cache_key(corp_code, business_year, fs_division)
    cache = _read_api_cache()

    try:
        response = request_with_retry(url=url, params=params)
        data = response.json()

        if data.get("status") != "000":
            message = data.get("message", "알 수 없는 OpenDART 오류")
            raise ValueError(
                f"{business_year}년 재무제표 조회 실패: {message}"
            )

        rows = data.get("list", [])
        if not rows:
            raise ValueError(
                f"{business_year}년 재무제표 데이터가 없습니다."
            )

        cache[key] = {
            "saved_at": int(time.time()),
            "rows": rows,
        }
        _write_api_cache(cache)
        return pd.DataFrame(rows)

    except (
        requests.exceptions.RequestException,
        ConnectionError,
        ValueError,
    ) as live_error:
        cached_item = cache.get(key)
        if cached_item and cached_item.get("rows"):
            return pd.DataFrame(cached_item["rows"])

        raise ConnectionError(
            "OpenDART 실시간 연결이 지연되었고 저장된 데이터도 없습니다."
        ) from live_error


@st.cache_data(
    ttl=86400,
    show_spinner=False,
)
def get_financial_statement_pair(
    corp_code: str,
    business_year: int,
    fs_division: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    한 번의 당기 사업연도 API 호출에서
    thstrm_amount(당기)와 frmtrm_amount(전기)를 함께 사용합니다.

    전기 금액이 공시 응답에 없을 때만 전년도 API를 한 번 추가 호출합니다.
    """

    dataframe = fetch_financial_statement_raw(
        corp_code=corp_code,
        business_year=business_year,
        fs_division=fs_division,
    )

    if "thstrm_amount" not in dataframe.columns:
        raise ValueError(
            f"{business_year}년 재무제표에서 당기 금액을 찾지 못했습니다."
        )

    current_df = dataframe.copy()
    current_df["amount"] = current_df[
        "thstrm_amount"
    ].apply(to_number)

    previous_df = dataframe.copy()

    if "frmtrm_amount" in previous_df.columns:
        previous_df["amount"] = previous_df[
            "frmtrm_amount"
        ].apply(to_number)
    else:
        previous_df["amount"] = None

    # 대부분의 사업보고서는 당기 조회 결과에 전기 금액도 포함합니다.
    # 전기 금액이 전혀 없을 때만 전년도 데이터를 별도로 조회합니다.
    if previous_df["amount"].notna().sum() == 0:
        fallback_df = fetch_financial_statement_raw(
            corp_code=corp_code,
            business_year=business_year - 1,
            fs_division=fs_division,
        )

        if "thstrm_amount" not in fallback_df.columns:
            raise ValueError(
                f"{business_year - 1}년 재무제표에서 "
                "전기 금액을 찾지 못했습니다."
            )

        previous_df = fallback_df.copy()
        previous_df["amount"] = previous_df[
            "thstrm_amount"
        ].apply(to_number)

    return current_df, previous_df


# =========================================================
# 7. 계정명 후보
# =========================================================

ACCOUNT_CANDIDATES = {
    "revenue": [
        "매출액",
        "매출",
        "영업수익",
        "수익",
        "Revenue",
        "Sales",
    ],

    "receivables": [
        "매출채권",
        "Trade receivables",
        "Accounts receivable trade",
    ],

    "inventory": [
        "재고자산",
        "Inventories",
        "Inventory",
    ],

    "operating_cash_flow": [
        "영업활동현금흐름",
        "영업활동으로인한현금흐름",
        "영업활동으로부터의현금흐름",
        "영업활동에서창출된현금흐름",
        "영업활동으로인한순현금흐름",
        "Net cash flows from operating activities",
        "Cash flows from operating activities",
    ],
}


RECEIVABLES_FALLBACK_CANDIDATES = [
    "매출채권 및 기타유동채권",
    "매출채권및기타유동채권",
    "매출채권 및 기타채권",
    "매출채권및기타채권",
    "매출채권 및 기타수취채권",
    "매출채권및기타수취채권",
    "Trade and other current receivables",
    "Trade and other receivables",
]


def is_composite_receivables_account(
    account_name: Optional[str],
) -> bool:
    """선택된 계정이 순수 매출채권이 아닌 복합계정인지 확인합니다."""

    if not account_name:
        return False

    normalized_name = normalize_text(account_name)

    exact_candidates = {
        normalize_text(candidate)
        for candidate in ACCOUNT_CANDIDATES["receivables"]
    }

    return normalized_name not in exact_candidates


# =========================================================
# 8. 계정 검색
# =========================================================

def find_account(
    dataframe: pd.DataFrame,
    account_type: str,
) -> tuple[Optional[float], Optional[str]]:

    if dataframe.empty or "account_nm" not in dataframe.columns:
        return None, None

    work_df = dataframe.copy()

    work_df["normalized_account"] = (
        work_df["account_nm"].apply(normalize_text)
    )

    if "sj_div" in work_df.columns:

        if account_type in {
            "receivables",
            "inventory",
        }:
            preferred_df = work_df[
                work_df["sj_div"] == "BS"
            ]

        elif account_type == "operating_cash_flow":
            preferred_df = work_df[
                work_df["sj_div"] == "CF"
            ]

        else:
            preferred_df = work_df[
                work_df["sj_div"].isin(["IS", "CIS"])
            ]

        if not preferred_df.empty:
            work_df = preferred_df

    work_df = work_df[
        work_df["amount"].notna()
    ]

    candidates = [
        normalize_text(candidate)
        for candidate in ACCOUNT_CANDIDATES[
            account_type
        ]
    ]

    # 매출채권은 정확한 단일계정을 최우선으로 사용합니다.
    # 단일계정이 없을 때만 복합계정을 보조 후보로 사용합니다.
    if account_type == "receivables":

        for candidate in candidates:

            matched_df = work_df[
                work_df["normalized_account"] == candidate
            ]

            if not matched_df.empty:
                row = matched_df.iloc[0]

                return (
                    row["amount"],
                    row["account_nm"],
                )

        fallback_candidates = [
            normalize_text(candidate)
            for candidate in RECEIVABLES_FALLBACK_CANDIDATES
        ]

        for candidate in fallback_candidates:

            matched_df = work_df[
                work_df["normalized_account"] == candidate
            ]

            if not matched_df.empty:
                row = matched_df.iloc[0]

                return (
                    row["amount"],
                    row["account_nm"],
                )

        korean_composite_df = work_df[
            work_df["normalized_account"].str.contains(
                normalize_text("매출채권"),
                regex=False,
                na=False,
            )
            & work_df["normalized_account"].str.contains(
                normalize_text("기타"),
                regex=False,
                na=False,
            )
        ]

        if not korean_composite_df.empty:
            korean_composite_df = korean_composite_df.assign(
                account_name_length=(
                    korean_composite_df[
                        "normalized_account"
                    ].str.len()
                )
            ).sort_values("account_name_length")

            row = korean_composite_df.iloc[0]

            return (
                row["amount"],
                row["account_nm"],
            )

        return None, None

    # 완전일치 우선
    for candidate in candidates:

        matched_df = work_df[
            work_df["normalized_account"] == candidate
        ]

        if not matched_df.empty:
            row = matched_df.iloc[0]

            return (
                row["amount"],
                row["account_nm"],
            )

    # 완전일치가 없으면 포함검색
    for candidate in candidates:

        matched_df = work_df[
            work_df[
                "normalized_account"
            ].str.contains(
                candidate,
                regex=False,
                na=False,
            )
        ]

        if matched_df.empty:
            continue

        matched_df = matched_df.assign(
            account_name_length=(
                matched_df[
                    "normalized_account"
                ].str.len()
            )
        ).sort_values(
            "account_name_length"
        )

        row = matched_df.iloc[0]

        return (
            row["amount"],
            row["account_nm"],
        )

    return None, None


# =========================================================
# 9. 재고 중요도 판단
# =========================================================

def classify_inventory_importance(
    inventory_to_revenue: Optional[float],
) -> dict:

    if inventory_to_revenue is None:
        return {
            "level": "확인 불가",
            "status": "neutral",
            "description": (
                "재고자산 또는 매출액 데이터가 부족하여 "
                "재고 중요도를 계산하지 못했습니다."
            ),
        }

    if inventory_to_revenue < 1:
        return {
            "level": "낮음",
            "status": "low",
            "description": (
                "재고자산이 매출액의 1% 미만으로, "
                "전체 영업활동을 설명하는 대표 지표로 보기 어렵습니다."
            ),
        }

    if inventory_to_revenue < 5:
        return {
            "level": "제한적",
            "status": "limited",
            "description": (
                "재고자산이 매출액의 1% 이상 5% 미만으로, "
                "재고 분석 결과는 제한적인 참고지표로 활용해야 합니다."
            ),
        }

    return {
        "level": "유의미",
        "status": "meaningful",
        "description": (
            "재고자산이 매출액의 5% 이상으로, "
            "재고 변동을 영업활동 해석에 활용할 의미가 있습니다."
        ),
    }


# =========================================================
# 10. 매출채권 해석
# =========================================================

def interpret_receivables(
    revenue_growth: Optional[float],
    receivables_growth: Optional[float],
) -> dict:

    if revenue_growth is None or receivables_growth is None:
        return {
            "status": "neutral",
            "label": "판단 보류",
            "summary": (
                "매출 또는 매출채권의 비교 데이터가 부족합니다."
            ),
            "detail": (
                "매출 증감률과 매출채권 증감률이 모두 확인되어야 "
                "회수효율과 외상매출 변동을 비교할 수 있습니다."
            ),
        }

    difference = receivables_growth - revenue_growth

    if revenue_growth > 0 and receivables_growth < 0:
        return {
            "status": "positive",
            "label": "회수효율 개선 가능성",
            "summary": (
                "매출은 증가했지만 매출채권은 감소하여 "
                "매출대금 회수효율이 개선됐을 가능성이 있습니다."
            ),
            "detail": (
                "영업규모가 확대되었음에도 아직 회수하지 못한 "
                "매출채권 잔액은 감소했습니다. 외상매출 대금의 회수가 "
                "원활했거나 현금판매 비중이 높아졌을 가능성이 있습니다."
            ),
        }

    if revenue_growth < 0 and receivables_growth < 0:
        return {
            "status": "caution",
            "label": "매출 감소 영향 가능성",
            "summary": (
                "매출채권이 감소했지만 매출도 함께 감소하여 "
                "회수효율 개선으로만 해석하기 어렵습니다."
            ),
            "detail": (
                "판매 자체가 줄면 외상매출 규모와 매출채권 잔액도 "
                "자연스럽게 감소할 수 있습니다. 매출채권 감소가 "
                "회수관리 개선 때문인지 매출 감소 때문인지 구분해야 합니다."
            ),
        }

    if revenue_growth < 0 and receivables_growth > 0:
        return {
            "status": "negative",
            "label": "현금회수 주의",
            "summary": (
                "매출은 감소했지만 매출채권은 증가하여 "
                "매출대금 회수가 지연되고 있을 가능성이 있습니다."
            ),
            "detail": (
                "판매 규모는 줄었지만 아직 회수하지 못한 매출대금은 "
                "증가했습니다. 거래처 지급 지연, 외상판매 조건 완화 또는 "
                "부실채권 증가 가능성을 점검해야 합니다."
            ),
        }

    if revenue_growth >= 0 and receivables_growth > revenue_growth:
        return {
            "status": "caution",
            "label": "회수속도 점검 필요",
            "summary": (
                "매출채권 증가율이 매출 증가율보다 높아 "
                "매출의 현금 전환속도를 확인할 필요가 있습니다."
            ),
            "detail": (
                f"매출채권 증가율이 매출 증가율보다 "
                f"{format_percentage_point(difference)} 높습니다. "
                "외상매출 잔액이 판매 증가보다 빠르게 늘고 있어 "
                "매출 증가분의 현금 회수가 지연됐을 가능성이 있습니다."
            ),
        }

    return {
        "status": "neutral",
        "label": "매출 성장 동반",
        "summary": (
            "매출과 매출채권이 함께 증가했으며, "
            "매출채권 증가율이 매출 증가율을 초과하지 않았습니다."
        ),
        "detail": (
            "영업규모가 확대되면서 외상매출도 함께 증가한 결과일 "
            "가능성이 있습니다. 현재 수치만으로는 회수속도가 크게 "
            "악화됐다고 보기 어렵지만 실제 회수기간은 추가 확인이 필요합니다."
        ),
    }


# =========================================================
# 11. 재고자산 해석
# =========================================================

def interpret_inventory(
    revenue_growth: Optional[float],
    inventory_growth: Optional[float],
    inventory_to_revenue: Optional[float],
) -> dict:

    importance = classify_inventory_importance(
        inventory_to_revenue
    )

    # 재고 중요도가 매우 낮은 경우 증감 해석을 제한
    if importance["status"] == "low":
        return {
            "status": "neutral",
            "label": "재고 분석 중요도 낮음",
            "summary": (
                f"재고자산이 매출액의 "
                f"{format_plain_percentage(inventory_to_revenue)}로 "
                "낮아 재고 증감의 의미가 제한적입니다."
            ),
            "detail": (
                "서비스·용역 중심 기업은 재고자산이 전체 영업활동에서 "
                "차지하는 비중이 작을 수 있습니다. 따라서 재고자산이 "
                "증가하거나 감소했더라도 이를 기업의 전반적인 재고관리 "
                "효율이나 영업상태의 대표 지표로 해석하기 어렵습니다. "
                "해당 결과는 참고정보로만 확인해야 합니다."
            ),
            "importance": importance,
        }

    if revenue_growth is None or inventory_growth is None:
        return {
            "status": "neutral",
            "label": "판단 보류",
            "summary": (
                "매출 또는 재고자산의 비교 데이터가 부족합니다."
            ),
            "detail": (
                "매출 증감률과 재고자산 증감률이 모두 확인되어야 "
                "재고 변동의 원인을 판단할 수 있습니다."
            ),
            "importance": importance,
        }

    difference = inventory_growth - revenue_growth

    if revenue_growth > 0 and inventory_growth < 0:
        result = {
            "status": "positive",
            "label": "재고관리 개선 가능성",
            "summary": (
                "매출은 증가했지만 재고자산은 감소하여 "
                "재고관리 효율이 개선됐을 가능성이 있습니다."
            ),
            "detail": (
                "더 많은 매출을 기록하면서 보유 재고는 줄었습니다. "
                "기존 재고 판매가 원활했거나 구매·생산·재고관리 과정이 "
                "효율적으로 운영됐을 가능성이 있습니다."
            ),
        }

    elif revenue_growth < 0 and inventory_growth < 0:
        result = {
            "status": "caution",
            "label": "영업규모 축소 가능성",
            "summary": (
                "재고자산이 감소했지만 매출도 함께 감소하여 "
                "영업규모 축소의 영향일 가능성이 있습니다."
            ),
            "detail": (
                "판매와 생산 규모가 축소되면 보유해야 할 재고도 "
                "자연스럽게 줄어들 수 있습니다. 따라서 재고 감소를 "
                "관리 효율 개선으로만 해석하기 어렵습니다."
            ),
        }

    elif revenue_growth < 0 and inventory_growth > 0:
        result = {
            "status": "negative",
            "label": "재고 부담 주의",
            "summary": (
                "매출은 감소했지만 재고자산은 증가하여 "
                "판매 부진에 따른 재고 누적 가능성이 있습니다."
            ),
            "detail": (
                "판매 규모는 줄었는데 보유 재고가 늘었습니다. "
                "수요예측 실패, 판매 부진 또는 과잉생산으로 재고가 "
                "쌓이고 있을 가능성을 점검해야 합니다."
            ),
        }

    elif revenue_growth >= 0 and inventory_growth > revenue_growth:
        result = {
            "status": "caution",
            "label": "재고 증가속도 점검",
            "summary": (
                "재고자산 증가율이 매출 증가율보다 높아 "
                "판매보다 재고가 빠르게 쌓이는지 확인해야 합니다."
            ),
            "detail": (
                f"재고자산 증가율이 매출 증가율보다 "
                f"{format_percentage_point(difference)} 높습니다. "
                "향후 판매 확대에 대비한 재고 확보일 수도 있지만, "
                "판매 증가보다 재고가 빠르게 누적됐다면 재고 부담과 "
                "평가손실 위험이 커질 수 있습니다."
            ),
        }

    else:
        result = {
            "status": "neutral",
            "label": "영업 확대 동반 가능성",
            "summary": (
                "매출과 재고자산이 함께 증가했으며, "
                "재고자산 증가율이 매출 증가율을 초과하지 않았습니다."
            ),
            "detail": (
                "판매 증가에 대응하기 위해 원재료·상품·제품 재고를 "
                "추가로 확보한 결과일 가능성이 있습니다. 현재 수치만으로는 "
                "과도한 재고 누적으로 보기 어렵습니다."
            ),
        }

    # 중요도가 제한적인 경우 안내문 추가
    if importance["status"] == "limited":
        result["summary"] += (
            " 다만 재고가 매출에서 차지하는 비중이 낮아 "
            "해석은 제한적으로 활용해야 합니다."
        )

        result["detail"] += (
            f"\n\n재고자산은 매출액의 "
            f"{format_plain_percentage(inventory_to_revenue)}로, "
            "프로그램 내부 기준상 '제한적' 중요도에 해당합니다."
        )

    result["importance"] = importance

    return result


# =========================================================
# 12. 결과 표시
# =========================================================

def display_result(result: dict) -> None:

    message = (
        f"**{result['label']}**\n\n"
        f"{result['summary']}"
    )

    if result["status"] == "positive":
        st.success(message)

    elif result["status"] == "negative":
        st.error(message)

    elif result["status"] == "caution":
        st.warning(message)

    else:
        st.info(message)

    with st.expander(
        f"❓ '{result['label']}' 상세 해석 보기"
    ):
        st.write(result["detail"])


# =========================================================
# 13. 기업 분석
# =========================================================

def analyze_company(
    company_name: str,
    business_year: int,
    fs_division: str,
    corporation_df: pd.DataFrame,
) -> dict:

    company = find_company(
        company_name,
        corporation_df,
    )

    if company is None:
        raise ValueError(
            f"'{company_name}' 기업을 찾지 못했습니다."
        )

    current_df, previous_df = get_financial_statement_pair(
        corp_code=company["corp_code"],
        business_year=business_year,
        fs_division=fs_division,
    )

    current_values = {}
    previous_values = {}
    matched_accounts = {}

    for account_type in ACCOUNT_CANDIDATES:

        current_value, current_account = find_account(
            current_df,
            account_type,
        )

        previous_value, previous_account = find_account(
            previous_df,
            account_type,
        )

        current_values[account_type] = current_value
        previous_values[account_type] = previous_value

        matched_accounts[account_type] = {
            "current": current_account,
            "previous": previous_account,
            "current_is_composite": (
                is_composite_receivables_account(current_account)
                if account_type == "receivables"
                else False
            ),
            "previous_is_composite": (
                is_composite_receivables_account(previous_account)
                if account_type == "receivables"
                else False
            ),
        }

    revenue_growth = calculate_growth(
        current_values["revenue"],
        previous_values["revenue"],
    )

    receivables_growth = calculate_growth(
        current_values["receivables"],
        previous_values["receivables"],
    )

    inventory_growth = calculate_growth(
        current_values["inventory"],
        previous_values["inventory"],
    )

    inventory_to_revenue = calculate_ratio(
        current_values["inventory"],
        current_values["revenue"],
    )

    receivables_result = interpret_receivables(
        revenue_growth,
        receivables_growth,
    )

    inventory_result = interpret_inventory(
        revenue_growth,
        inventory_growth,
        inventory_to_revenue,
    )

    receivables_cash_effect = None
    inventory_cash_effect = None

    if (
        current_values["receivables"] is not None
        and previous_values["receivables"] is not None
    ):
        receivables_cash_effect = (
            previous_values["receivables"]
            - current_values["receivables"]
        )

    if (
        current_values["inventory"] is not None
        and previous_values["inventory"] is not None
    ):
        inventory_cash_effect = (
            previous_values["inventory"]
            - current_values["inventory"]
        )

    available_effects = [
        effect
        for effect in [
            receivables_cash_effect,
            inventory_cash_effect,
        ]
        if effect is not None
    ]

    selected_cash_effect = (
        sum(available_effects)
        if available_effects
        else None
    )

    operating_cash_flow = current_values[
        "operating_cash_flow"
    ]

    selected_effect_ratio = None

    if (
        selected_cash_effect is not None
        and operating_cash_flow not in {None, 0}
    ):
        selected_effect_ratio = (
            selected_cash_effect
            / abs(operating_cash_flow)
            * 100
        )

    return {
        "company_name": company["corp_name"],
        "current": current_values,
        "previous": previous_values,
        "matched_accounts": matched_accounts,
        "revenue_growth": revenue_growth,
        "receivables_growth": receivables_growth,
        "inventory_growth": inventory_growth,
        "inventory_to_revenue": inventory_to_revenue,
        "receivables_result": receivables_result,
        "inventory_result": inventory_result,
        "receivables_cash_effect": receivables_cash_effect,
        "inventory_cash_effect": inventory_cash_effect,
        "selected_effect_ratio": selected_effect_ratio,
    }


# =========================================================
# 14. 입력 화면
# =========================================================

st.divider()
st.subheader("1. 분석 조건 설정")

st.caption(
    "OpenDART API 키는 프로그램 서버에 설정되어 있어 "
    "사용자가 별도로 입력할 필요가 없습니다."
)

st.caption(
    "성공한 조회 결과는 24시간 캐시하고, 일시적인 연결 지연 시 "
    "저장된 결과를 자동으로 사용합니다."
)

main_company = st.text_input(
    "분석기업",
    value="삼성전자",
)

comparison_text = st.text_input(
    "비교기업",
    value="SK하이닉스, LG전자",
    help="여러 기업은 쉼표로 구분해주세요.",
)

column1, column2 = st.columns(2)

with column1:
    base_year = st.selectbox(
        "기준 사업연도",
        [2025, 2024, 2023, 2022, 2021],
        index=1,
    )

with column2:
    statement_name = st.radio(
        "재무제표 구분",
        ["연결재무제표", "별도재무제표"],
        horizontal=True,
    )

fs_division = (
    "CFS"
    if statement_name == "연결재무제표"
    else "OFS"
)

analyze_button = st.button(
    "기업 분석 시작",
    type="primary",
    use_container_width=True,
)


# =========================================================
# 15. 분석 실행
# =========================================================

if analyze_button:

    if not main_company.strip():
        st.error("분석기업을 입력해주세요.")
        st.stop()

    try:
        corporation_df = load_corp_codes()

    except Exception as error:
        st.error(str(error))
        st.stop()

    comparison_companies = [
        company.strip()
        for company in comparison_text.split(",")
        if company.strip()
    ]

    company_names = list(
        dict.fromkeys(
            [
                main_company.strip(),
                *comparison_companies,
            ]
        )
    )

    result_map = {}
    error_messages = []

    progress_bar = st.progress(0)
    status_area = st.empty()

    max_workers = min(2, len(company_names))

    status_area.write(
        f"{len(company_names)}개 기업의 재무제표를 빠르게 조회하고 있습니다."
    )

    with ThreadPoolExecutor(
        max_workers=max_workers
    ) as executor:

        future_to_company = {
            executor.submit(
                analyze_company,
                company_name,
                base_year,
                fs_division,
                corporation_df,
            ): company_name
            for company_name in company_names
        }

        completed_count = 0

        for future in as_completed(
            future_to_company
        ):
            company_name = future_to_company[
                future
            ]

            try:
                result_map[company_name] = (
                    future.result()
                )

            except Exception as error:
                error_messages.append(
                    f"{company_name}: {error}"
                )

            completed_count += 1

            progress_bar.progress(
                completed_count
                / len(company_names)
            )

            status_area.write(
                f"{completed_count}/{len(company_names)}개 기업 조회 완료"
            )

    # 병렬 작업의 완료 순서와 관계없이
    # 분석기업 → 비교기업 입력 순서를 유지합니다.
    results = [
        result_map[company_name]
        for company_name in company_names
        if company_name in result_map
    ]

    progress_bar.empty()
    status_area.empty()

    if error_messages and results:
        st.info(
            "일부 비교기업은 실시간 연결 지연으로 제외되었습니다. "
            "완료된 기업 결과를 먼저 표시합니다."
        )

    if not results:
        st.warning(
            "현재 OpenDART 실시간 연결이 지연되고 있습니다. "
            "잠시 뒤 분석 버튼을 한 번만 다시 눌러주세요."
        )
        st.stop()

    st.success(
        f"{len(results)}개 기업의 분석이 완료되었습니다."
    )

    main_result = results[0]


    # =====================================================
    # 16. 상세 분석
    # =====================================================

    st.divider()

    st.subheader(
        f"2. {main_result['company_name']} 상세 분석"
    )

    metric1, metric2, metric3, metric4 = st.columns(4)

    with metric1:
        st.metric(
            "영업현금흐름",
            format_amount(
                main_result[
                    "current"
                ]["operating_cash_flow"]
            ),
        )

    with metric2:
        st.metric(
            "매출 증감률",
            format_percentage(
                main_result["revenue_growth"]
            ),
        )

    with metric3:
        st.metric(
            "매출채권 증감률",
            format_percentage(
                main_result["receivables_growth"]
            ),
        )

    with metric4:
        st.metric(
            "재고자산 증감률",
            format_percentage(
                main_result["inventory_growth"]
            ),
        )


    # =====================================================
    # 17. 매출채권 분석
    # =====================================================

    st.write("### 매출채권 교차 검증")

    st.write(
        f"**판단 근거:** "
        f"매출 증감률 "
        f"{format_percentage(main_result['revenue_growth'])}, "
        f"매출채권 증감률 "
        f"{format_percentage(main_result['receivables_growth'])}"
    )

    receivables_accounts = main_result[
        "matched_accounts"
    ]["receivables"]

    if (
        receivables_accounts["current_is_composite"]
        or receivables_accounts["previous_is_composite"]
    ):
        selected_account_names = [
            account_name
            for account_name in [
                receivables_accounts["previous"],
                receivables_accounts["current"],
            ]
            if account_name
        ]

        unique_account_names = list(
            dict.fromkeys(selected_account_names)
        )

        st.warning(
            "정확한 단일 '매출채권' 계정을 찾지 못해 "
            f"복합계정({', '.join(unique_account_names)})을 사용했습니다. "
            "이 계정에는 미수금 등 기타 채권이 포함될 수 있으므로 "
            "매출채권 증감률과 현금효과는 참고용으로 해석해야 합니다."
        )

    display_result(
        main_result["receivables_result"]
    )


    # =====================================================
    # 18. 재고자산 분석
    # =====================================================

    st.write("### 재고자산 교차 검증")

    inventory_importance = (
        main_result[
            "inventory_result"
        ]["importance"]
    )

    inventory_column1, inventory_column2 = st.columns(2)

    with inventory_column1:
        st.metric(
            "재고자산/매출액",
            format_plain_percentage(
                main_result[
                    "inventory_to_revenue"
                ]
            ),
        )

    with inventory_column2:
        st.metric(
            "재고 분석 중요도",
            inventory_importance["level"],
        )

    st.caption(
        "재고 중요도 기준은 본 프로그램의 분석 기준입니다. "
        "재고/매출 비율 1% 미만은 낮음, 1% 이상 5% 미만은 제한적, "
        "5% 이상은 유의미로 구분합니다."
    )

    st.write(
        f"**판단 근거:** "
        f"매출 증감률 "
        f"{format_percentage(main_result['revenue_growth'])}, "
        f"재고자산 증감률 "
        f"{format_percentage(main_result['inventory_growth'])}"
    )

    display_result(
        main_result["inventory_result"]
    )

    with st.expander("재고 중요도 판단 근거 보기"):
        st.write(
            inventory_importance[
                "description"
            ]
        )


    # =====================================================
    # 19. 추정 현금효과
    # =====================================================

    st.write(
        "### 매출채권·재고자산의 추정 현금효과"
    )

    effect1, effect2, effect3 = st.columns(3)

    with effect1:
        st.metric(
            "매출채권 변동 효과",
            format_amount(
                main_result[
                    "receivables_cash_effect"
                ]
            ),
        )

    with effect2:
        st.metric(
            "재고자산 변동 효과",
            format_amount(
                main_result[
                    "inventory_cash_effect"
                ]
            ),
        )

    with effect3:
        st.metric(
            "영업현금흐름 대비 비중",
            format_percentage(
                main_result[
                    "selected_effect_ratio"
                ]
            ),
        )

    st.caption(
        "위 금액은 재무상태표의 전기·당기 잔액 차이를 이용한 추정치입니다. "
        "환율변동, 기업결합, 채권 제각, 계정 재분류 등의 영향으로 "
        "현금흐름표의 실제 조정금액과 다를 수 있습니다."
    )


    # =====================================================
    # 20. 기업 비교표
    # =====================================================

    st.divider()
    st.subheader("3. 기업 비교")

    comparison_rows = []

    for result in results:

        operating_cash_flow = result[
            "current"
        ]["operating_cash_flow"]

        comparison_rows.append(
            {
                "기업": result["company_name"],

                "영업현금흐름(억원)": (
                    operating_cash_flow
                    / 100_000_000
                    if operating_cash_flow
                    is not None
                    else None
                ),

                "매출 증감률(%)": (
                    result["revenue_growth"]
                ),

                "매출채권 증감률(%)": (
                    result["receivables_growth"]
                ),

                "재고자산 증감률(%)": (
                    result["inventory_growth"]
                ),

                "재고/매출 비율(%)": (
                    result["inventory_to_revenue"]
                ),

                "재고 분석 중요도": (
                    result[
                        "inventory_result"
                    ]["importance"]["level"]
                ),

                "매출채권 계정 구분": (
                    "복합계정(참고용)"
                    if (
                        result["matched_accounts"]["receivables"][
                            "current_is_composite"
                        ]
                        or result["matched_accounts"]["receivables"][
                            "previous_is_composite"
                        ]
                    )
                    else (
                        "단일계정"
                        if result["matched_accounts"]["receivables"][
                            "current"
                        ] is not None
                        else "확인 불가"
                    )
                ),

                "매출채권 해석": (
                    result[
                        "receivables_result"
                    ]["label"]
                ),

                "재고자산 해석": (
                    result[
                        "inventory_result"
                    ]["label"]
                ),

                "운전자본 효과 비중(%)": (
                    result[
                        "selected_effect_ratio"
                    ]
                ),
            }
        )

    comparison_df = pd.DataFrame(
        comparison_rows
    )

    st.dataframe(
        comparison_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "영업현금흐름(억원)": (
                st.column_config.NumberColumn(
                    format="%.1f"
                )
            ),

            "매출 증감률(%)": (
                st.column_config.NumberColumn(
                    format="%.1f"
                )
            ),

            "매출채권 증감률(%)": (
                st.column_config.NumberColumn(
                    format="%.1f"
                )
            ),

            "재고자산 증감률(%)": (
                st.column_config.NumberColumn(
                    format="%.1f"
                )
            ),

            "재고/매출 비율(%)": (
                st.column_config.NumberColumn(
                    format="%.2f"
                )
            ),

            "운전자본 효과 비중(%)": (
                st.column_config.NumberColumn(
                    format="%.1f"
                )
            ),
        },
    )


    # =====================================================
    # 21. 비교기업 상세 해석
    # =====================================================

    if len(results) > 1:

        with st.expander(
            "비교기업별 상세 해석 보기"
        ):

            for result in results[1:]:

                st.write(
                    f"### {result['company_name']}"
                )

                st.write(
                    f"**매출채권:** "
                    f"{result['receivables_result']['label']}"
                )

                st.write(
                    result[
                        "receivables_result"
                    ]["summary"]
                )

                st.write(
                    f"**재고자산:** "
                    f"{result['inventory_result']['label']}"
                )

                st.write(
                    result[
                        "inventory_result"
                    ]["summary"]
                )

                st.write(
                    f"**재고/매출 비율:** "
                    f"{format_plain_percentage(result['inventory_to_revenue'])}"
                )

                st.write(
                    f"**재고 분석 중요도:** "
                    f"{result['inventory_result']['importance']['level']}"
                )

                st.divider()


    # =====================================================
    # 22. 자동 종합해석
    # =====================================================

    st.divider()
    st.subheader("4. 자동 종합해석")

    st.write(
        f"**{main_result['company_name']}**의 "
        f"{base_year}년 영업현금흐름은 "
        f"**{format_amount(main_result['current']['operating_cash_flow'])}**입니다."
    )

    st.write(
        f"매출채권 분석 결과는 "
        f"**{main_result['receivables_result']['label']}**입니다. "
        f"{main_result['receivables_result']['summary']}"
    )

    st.write(
        f"재고자산 분석 결과는 "
        f"**{main_result['inventory_result']['label']}**입니다. "
        f"{main_result['inventory_result']['summary']}"
    )

    st.write(
        f"재고자산은 매출액의 "
        f"**{format_plain_percentage(main_result['inventory_to_revenue'])}**이며, "
        f"재고 분석 중요도는 "
        f"**{inventory_importance['level']}**으로 분류됐습니다."
    )

    with st.expander(
        "자동 종합해석의 상세 근거 보기"
    ):

        st.write("#### 매출채권 상세 근거")

        st.write(
            main_result[
                "receivables_result"
            ]["detail"]
        )

        st.write("#### 재고자산 상세 근거")

        st.write(
            main_result[
                "inventory_result"
            ]["detail"]
        )


    # =====================================================
    # 23. 사용한 재무데이터
    # =====================================================

    with st.expander(
        "프로그램이 사용한 재무데이터 보기"
    ):

        account_labels = {
            "revenue": "매출",
            "receivables": "매출채권",
            "inventory": "재고자산",
            "operating_cash_flow": "영업현금흐름",
        }

        evidence_rows = []

        for account_type, label in account_labels.items():

            evidence_rows.append(
                {
                    "분석항목": label,

                    f"{base_year - 1}년 선택계정": (
                        main_result[
                            "matched_accounts"
                        ][account_type]["previous"]
                    ),

                    f"{base_year}년 선택계정": (
                        main_result[
                            "matched_accounts"
                        ][account_type]["current"]
                    ),

                    f"{base_year - 1}년 금액": (
                        format_amount(
                            main_result[
                                "previous"
                            ][account_type]
                        )
                    ),

                    f"{base_year}년 금액": (
                        format_amount(
                            main_result[
                                "current"
                            ][account_type]
                        )
                    ),
                }
            )

        st.dataframe(
            pd.DataFrame(evidence_rows),
            use_container_width=True,
            hide_index=True,
        )

        receivables_account_info = main_result[
            "matched_accounts"
        ]["receivables"]

        if receivables_account_info["current"] is None:
            st.warning(
                "해당 기업의 재무제표에서 '매출채권' 또는 "
                "사용 가능한 매출채권 복합계정을 찾지 못했습니다."
            )

        elif (
            receivables_account_info["current_is_composite"]
            or receivables_account_info["previous_is_composite"]
        ):
            st.warning(
                "매출채권 분석에 단일 '매출채권'이 아닌 복합계정을 "
                "사용했습니다. 복합계정에는 미수금 등 기타 채권이 "
                "포함될 수 있으므로 결과는 참고용입니다."
            )
