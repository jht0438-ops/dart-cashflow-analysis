
cb7c1a52-c519-467a-832c-03df7eb0d1be.png

app수정본.py
Python
API를 여기에_실제_API키가_있었다 이렇게 바꿨어. 그리고 지금 문제는 오른쪽 처럼 응답이 지연된다고만 떠.. 문제는 이게 이럴 때도 있고 안그럴 때도 있더라고. https://dart-cashflow-analysis-njrhgxnwvobufy9x27y4x9.streamlit.app/ 이건 streamlit 주소야

f561e39f-5cd6-4eab-a87d-ff287cd44dfe.png
General에 Repsoitory가 없는데?


app.py수정본.txt
문서

d3b1b11a-ab8f-41c1-bd3b-6def24e1ad27.png
처음 streamlit화면에 이런 화면이 떠

8e93d568-ba89-4120-85f2-5896aefec1c9.png
이렇게 떠

9fb3f236-9181-4413-9c10-d3e03e7aae0e.png
여기서 로그인을 어캐하는지 모르겠어

619c687c-4e0b-455b-9812-ce50e377594c.png
이렇게 5개 파일을 첨부한 상태면 된거지? 참고로 이 파일들 중에서는 API를 수정한 건 없어

246e857e-afcf-4396-b5ba-f22744b5a7ee.png

7a5d039e-5a7b-4569-af8e-a3f8bfa3a0bf.png
이렇게... 뜬다...

b812edc3-c5a9-4d9e-a91a-5d1621d71470.png

2491318d-f5b6-43e4-8072-18bed3dd1db5.png

80bb3ca9-b845-4bd4-a28f-819a37948282.png

좋아. requirements.txt는 문제가 없어.

streamlit
pandas
requests
이렇게만 있는 게 정상이다.

그럼 원인이 하나로 좁혀졌어.
GZipResponder.__init__() 오류는 네 코드 때문이 아니라 Streamlit Community Cloud에서 설치된 Streamlit 버전과 내부 의존성(Starlette) 조합이 꼬인 경우에 나타나는 오류야.

그래서 가장 효과적인 해결 방법은 Streamlit 버전을 고정하는 거야.

1단계
requirements.txt를 아래처럼 수정해.

streamlit==1.49.1
pandas
requests
(기존 streamlit 한 줄을 streamlit==1.49.1로만 바꾸면 된다.)

Commit Changes를 눌러.

2단계
Streamlit에서

Manage app → Reboot app

을 눌러.

없으면 2~3분 기다리면 자동으로 다시 배포된다.

만약 그래도 안 되면
그때는 내가 requirements.txt 문제가 아니라 Streamlit Cloud 자체 캐시를 의심할 거야.

하나만 더 확인해줘.
Manage app → General에 들어가면

Python version

아래에 Advanced settings나 Clear cache 또는 Reboot app 버튼이 보여?

그 화면을 캡처해서 보내줘.

그리고 중요한 질문 하나.
혹시 이 앱을 처음 만들었을 때부터 계속 같은 Streamlit 앱을 수정해서 쓰고 있는 거야?

아니면

예전 앱 삭제

새 앱 생성

을 한 적이 있어?

이게 중요해. 같은 앱을 오래 수정해 온 경우에는 Cloud 환경 캐시 때문에 지금 같은 현상이 생기는 경우가 있어서, 새 앱으로 5분 만에 해결되는 사례도 꽤 있다.


54483a33-40ca-4609-a2a0-596f6b447e42.png
해결했다. 그런데 하나 코드를 추가로 바꾸고 싶은게 있어. 모든 회사의 재무제표가 그런건 아니야. 그런데 SK바이오사이언스의 재무재표를 분석하라고 시키면 이렇게 매출채권은 분석을 못해. 삼성전자(분석되는 기업)은 재무상태표를 보니까 딱그냥 '매출채권'이라는 계정과목이 있는 반면에 SK바이오사이언스는 매출채권 및 기타유동채권 이라는 계정과목으로 표시되어 있어서 그런건가 싶어(내 추측임)내말대로 우리가 지금 올린 가장 최신의 코드 기준으로 오로지 '매출채권'만 인식하도록 한 것이 원인이야? 아님 다른 원인이 있어?

네 추측이 맞아. 현재 최신 코드가 매출채권에 대해서만 “정확히 일치하는 계정명”을 찾도록 막아둔 것이 직접적인 원인이야.

코드에 실제로 이렇게 되어 있어.

# 매출채권은 복합계정을 제외하고 정확한 계정만 사용
if account_type == "receivables":
    ...
    work_df["normalized_account"] == candidate
즉 후보가 매출채권이라면,

매출채권 → 인식

매출채권및기타유동채권 → 불인식

매출채권및기타채권 → 불인식

매출채권및기타비유동채권 → 불인식

하도록 설계돼 있어. 그리고 코드 마지막 안내문도 복합계정은 분석에서 제외하도록 설정했다고 명시하고 있어. 

 


그래서 SK바이오사이언스에서 매출채권 증감률이 계산 불가로 나온 건, 지금 확인한 코드 기준으로는 API 오류나 다른 계산 오류라기보다 계정명 매칭 규칙 때문일 가능성이 매우 높아.

다만 바로 매출채권이 포함된 모든 계정을 허용하면 문제가 생길 수 있어. 예를 들어 매출채권 및 기타유동채권에는 순수 매출채권 외에 미수금 같은 다른 채권이 섞여 있을 수 있어서, 숫자를 그대로 “매출채권”이라고 해석하면 정확성이 떨어질 수 있어.

가장 적절한 수정 방향은 이거야.

정확한 매출채권이 있으면 최우선 사용

없을 때만 매출채권 및 기타유동채권, 매출채권 및 기타채권을 보조 후보로 사용

복합계정을 사용한 경우 화면에
“순수 매출채권이 아니라 복합계정이므로 참고용 분석”이라고 표시

이렇게 하면 삼성전자처럼 정확한 계정이 있는 기업은 기존 방식 그대로 유지하고, SK바이오사이언스처럼 복합계정만 있는 기업도 분석할 수 있어. 동시에 분석의 한계도 숨기지 않게 돼.


어 그러면 너말대로 보조후보만 있는 상황일때 복합계정이라고 알려주는 메시지를 띄우는 쪽으로 코드를 다시 짜줘. 이것도 마찬가지로 처음부터 끝까지 내가 복붙할 수 있게끔 아예 파일로 줘

완성했어. 최신 코드 기준으로 아래 기능을 추가했고, 전체 파일 문법 검사도 통과했어.

정확한 매출채권 계정이 있으면 기존처럼 그것을 우선 사용

없을 때만 매출채권 및 기타유동채권, 매출채권 및 기타채권 같은 복합계정을 사용

복합계정을 사용하면 상세 분석 화면에 참고용 분석이라는 경고 메시지 표시

비교표에도 복합계정(참고용)으로 표시

사용한 재무데이터 화면에서도 복합계정 사용 사실 안내

기존 병렬조회, Secrets, 연결 오류 개선 기능 유지

app_복합계정지원.py

GitHub에서는 기존 app.py 내용을 전부 지우고, 이 파일 내용을 처음부터 끝까지 복사해서 붙여넣은 뒤 Commit changes를 누르면 돼. GitHub의 파일 이름은 반드시 app.py로 유지해야 해. 


app_복합계정지원.py
코드


라이브러리
/
app_복합계정지원.py


import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
import streamlit as st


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
# 4. OpenDART 재시도 요청
# =========================================================

def request_with_retry(
    url: str,
    params: dict,
    max_attempts: int = 4,
) -> requests.Response:
    """
    OpenDART의 일시적인 지연·접속 오류·서버 오류를 재시도합니다.
    인증 오류나 잘못된 요청처럼 재시도로 해결되지 않는 응답은 즉시 반환합니다.
    """

    last_error = None
    retryable_status_codes = {429, 500, 502, 503, 504}

    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=(30, 60),
            )

            if response.status_code in retryable_status_codes:
                raise requests.exceptions.HTTPError(
                    f"일시적인 HTTP 오류: {response.status_code}",
                    response=response,
                )

            response.raise_for_status()
            return response

        except (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError,
        ) as error:
            last_error = error

            is_retryable_http_error = (
                isinstance(error, requests.exceptions.HTTPError)
                and error.response is not None
                and error.response.status_code in retryable_status_codes
            )

            if (
                isinstance(
                    error,
                    (
                        requests.exceptions.Timeout,
                        requests.exceptions.ConnectionError,
                    ),
                )
                or is_retryable_http_error
            ):
                if attempt < max_attempts:
                    time.sleep(2 ** attempt)
                    continue

            # API 키가 포함된 원본 요청 URL이 화면에 노출되지 않도록
            # 사용자에게는 정리된 오류만 전달합니다.
            if isinstance(error, requests.exceptions.Timeout):
                raise ConnectionError(
                    "OpenDART 연결 시간이 초과되었습니다. "
                    "잠시 후 다시 분석해주세요."
                ) from error

            if isinstance(error, requests.exceptions.ConnectionError):
                raise ConnectionError(
                    "OpenDART 서버에 연결하지 못했습니다. "
                    "잠시 후 다시 분석해주세요."
                ) from error

            raise ConnectionError(
                "OpenDART 서버에서 일시적인 오류가 발생했습니다. "
                "잠시 후 다시 분석해주세요."
            ) from error

    raise ConnectionError(
        "OpenDART 서버 연결이 반복적으로 지연되었습니다. "
        "잠시 후 다시 분석해주세요."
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
    ttl=3600,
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

    response = request_with_retry(
        url=url,
        params=params,
    )

    try:
        data = response.json()
    except ValueError as error:
        raise ValueError(
            "OpenDART 응답을 JSON 형식으로 해석하지 못했습니다."
        ) from error

    if data.get("status") != "000":
        message = data.get(
            "message",
            "알 수 없는 OpenDART 오류",
        )

        raise ValueError(
            f"{business_year}년 재무제표 조회 실패: {message}"
        )

    rows = data.get("list", [])

    if not rows:
        raise ValueError(
            f"{business_year}년 재무제표 데이터가 없습니다."
        )

    return pd.DataFrame(rows)


@st.cache_data(
    ttl=3600,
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
        f"{len(company_names)}개 기업의 재무제표를 동시에 조회하고 있습니다."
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

    for error_message in error_messages:
        st.warning(error_message)

    if not results:
        st.error(
            "분석 가능한 기업 데이터가 없습니다."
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
라이브러리
/
app_복합계정지원.py


import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
import streamlit as st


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
# 4. OpenDART 재시도 요청
# =========================================================

def request_with_retry(
    url: str,
    params: dict,
    max_attempts: int = 4,
) -> requests.Response:
    """
    OpenDART의 일시적인 지연·접속 오류·서버 오류를 재시도합니다.
    인증 오류나 잘못된 요청처럼 재시도로 해결되지 않는 응답은 즉시 반환합니다.
    """

    last_error = None
    retryable_status_codes = {429, 500, 502, 503, 504}

    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=(30, 60),
            )

            if response.status_code in retryable_status_codes:
                raise requests.exceptions.HTTPError(
                    f"일시적인 HTTP 오류: {response.status_code}",
                    response=response,
                )

            response.raise_for_status()
            return response

        except (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError,
        ) as error:
            last_error = error

            is_retryable_http_error = (
                isinstance(error, requests.exceptions.HTTPError)
                and error.response is not None
                and error.response.status_code in retryable_status_codes
            )

            if (
                isinstance(
                    error,
                    (
                        requests.exceptions.Timeout,
                        requests.exceptions.ConnectionError,
                    ),
                )
                or is_retryable_http_error
            ):
                if attempt < max_attempts:
                    time.sleep(2 ** attempt)
                    continue

            # API 키가 포함된 원본 요청 URL이 화면에 노출되지 않도록
            # 사용자에게는 정리된 오류만 전달합니다.
            if isinstance(error, requests.exceptions.Timeout):
                raise ConnectionError(
                    "OpenDART 연결 시간이 초과되었습니다. "
                    "잠시 후 다시 분석해주세요."
                ) from error

            if isinstance(error, requests.exceptions.ConnectionError):
                raise ConnectionError(
                    "OpenDART 서버에 연결하지 못했습니다. "
                    "잠시 후 다시 분석해주세요."
                ) from error

            raise ConnectionError(
                "OpenDART 서버에서 일시적인 오류가 발생했습니다. "
                "잠시 후 다시 분석해주세요."
            ) from error

    raise ConnectionError(
        "OpenDART 서버 연결이 반복적으로 지연되었습니다. "
        "잠시 후 다시 분석해주세요."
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
    ttl=3600,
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

    response = request_with_retry(
        url=url,
        params=params,
    )

    try:
        data = response.json()
    except ValueError as error:
        raise ValueError(
            "OpenDART 응답을 JSON 형식으로 해석하지 못했습니다."
        ) from error

    if data.get("status") != "000":
        message = data.get(
            "message",
            "알 수 없는 OpenDART 오류",
        )

        raise ValueError(
            f"{business_year}년 재무제표 조회 실패: {message}"
        )

    rows = data.get("list", [])

    if not rows:
        raise ValueError(
            f"{business_year}년 재무제표 데이터가 없습니다."
        )

    return pd.DataFrame(rows)


@st.cache_data(
    ttl=3600,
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
        f"{len(company_names)}개 기업의 재무제표를 동시에 조회하고 있습니다."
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

    for error_message in error_messages:
        st.warning(error_message)

    if not results:
        st.error(
            "분석 가능한 기업 데이터가 없습니다."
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
