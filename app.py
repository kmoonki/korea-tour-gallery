import streamlit as st
import requests

# 1. 페이지 기본 설정
st.set_page_config(page_title="대한민국 지역별 관광정보 뷰어", page_icon="🗺️", layout="wide")

st.title("🗺️ 지역별 관광정보 갤러리")
st.caption("공공데이터포털 한국관광공사 국문 관광정보 서비스(areaBasedList1) 기반")

# 2. API 인증키 로드 (Streamlit Secrets 활용)
try:
    API_KEY = st.secrets["TOUR_API_KEY"]
except KeyError:
    st.error("API 인증키가 설정되지 않았습니다. `.streamlit/secrets.toml` 또는 Streamlit Cloud의 Secrets 설정을 확인해주세요.")
    st.stop()

# 3. 지역 코드 및 관광 타입 매핑 딕셔너리
AREA_CODES = {
    "서울": 1, "인천": 2, "대전": 3, "대구": 4, "광주": 5,
    "부산": 6, "울산": 7, "세종": 8, "경기": 31, "강원": 32,
    "충북": 33, "충남": 34, "경북": 35, "경남": 36, "전북": 37,
    "전남": 38, "제주": 39
}

CONTENT_TYPES = {
    "전체": "",
    "관광지": 12,
    "문화시설": 14,
    "축제/공연/행사": 15,
    "레포츠": 28,
    "숙박": 32,
    "쇼핑": 38,
    "음식점": 39
}

# 4. API 호출 함수 (캐싱 적용으로 불필요한 중복 호출 방지)
@st.cache_data(ttl=3600)
def fetch_tour_data(area_code: int, content_type_id, num_of_rows: int = 30):
    url = "https://apis.data.go.kr/B551011/KorService2/areaBasedList2"
    params = {
        "serviceKey": API_KEY,
        "numOfRows": num_of_rows,
        "pageNo": 1,
        "MobileOS": "ETC",
        "MobileApp": "StreamlitTourApp",
        "_type": "json",
        "arrange": "Q",  # Q: 수정일순(대표이미지 보유 우선 정렬), O: 제목순
        "areaCode": area_code,
    }
    if content_type_id != "":
        params["contentTypeId"] = content_type_id

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    items = data.get("response", {}).get("body", {}).get("items", {})
    if not items:
        return []
    return items.get("item", [])

# 5. 상단 컨트롤 영역 (지역 및 카테고리 선택)
col_filter1, col_filter2, col_filter3 = st.columns([2, 2, 1])

with col_filter1:
    selected_area = st.selectbox("📍 지역 선택", list(AREA_CODES.keys()), index=0)

with col_filter2:
    selected_type = st.selectbox("🏷️ 관광 분류", list(CONTENT_TYPES.keys()), index=1)

with col_filter3:
    only_with_image = st.checkbox("이미지 있는 항목만", value=True)

st.divider()

# 6. 데이터 조회 및 하단 시각화 목록 뷰 렌더링
area_code = AREA_CODES[selected_area]
content_type_id = CONTENT_TYPES[selected_type]

with st.spinner(f"{selected_area} 지역의 관광정보를 불러오는 중입니다..."):
    try:
        tour_items = fetch_tour_data(area_code, content_type_id, num_of_rows=36)
    except Exception as e:
        st.error(f"API 호출 중 오류가 발생했습니다: {e}")
        st.stop()

# 이미지 보유 여부 필터링
if only_with_image:
    tour_items = [item for item in tour_items if item.get("firstimage")]

if not tour_items:
    st.info("조건에 해당하는 관광정보가 없습니다. 다른 지역이나 분류를 선택해보세요.")
else:
    st.subheader(f"✨ {selected_area} 추천 {selected_type} ({len(tour_items)}건)")

    # 3열 카드 그리드 레이아웃 생성
    cols_per_row = 3
    for i in range(0, len(tour_items), cols_per_row):
        cols = st.columns(cols_per_row)
        for idx, col in enumerate(cols):
            if i + idx < len(tour_items):
                item = tour_items[i + idx]
                with col:
                    with st.container(border=True):
                        img_url = item.get("firstimage")
                        if img_url:
                            st.image(img_url, use_container_width=True)
                        else:
                            st.markdown(
                                "<div style='height:180px; background-color:#f0f2f6; display:flex; "
                                "align-items:center; justify-content:center; border-radius:6px; color:#888;'>"
                                "이미지 없음</div>",
                                unsafe_allow_html=True
                            )
                        st.markdown(f"**{item.get('title', '제목 없음')}**")
                        addr = item.get("addr1", "주소 정보 없음")
                        st.caption(f"📌 {addr}")