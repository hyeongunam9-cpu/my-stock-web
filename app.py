import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import os
from streamlit_autorefresh import st_autorefresh

# 1. 2분마다 자동 갱신
st_autorefresh(interval=120000, key="datarefresh")

SAVE_FILE = "my_stocks.csv"

def load_data():
    if os.path.exists(SAVE_FILE):
        return pd.read_csv(SAVE_FILE, dtype={'코드': str}).to_dict('records')
    return []

def save_data(data):
    pd.DataFrame(data).to_csv(SAVE_FILE, index=False, encoding='utf-8-sig')

def get_naver_price(code):
    try:
        url = f"https://finance.naver.com/item/main.naver?code={code}"
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        res = requests.get(url, headers=headers)
        soup = BeautifulSoup(res.text, 'html.parser')
        
        # 정밀 가격 추출 (현재가)
        price_tag = soup.select_one(".no_today .blind")
        current_price = int(price_tag.text.replace(",", ""))
        
        # 종목명
        name = soup.select_one(".wrap_company h2 a").text
        return name, current_price
    except:
        return None, None

# --- 화면 설정 ---
st.set_page_config(page_title="주식 관리", layout="wide")
st.title("📂 주식 관리 대시보드") # 제목 깔끔하게 수정

if 'my_stocks' not in st.session_state:
    st.session_state.my_stocks = load_data()

# --- 사이드바: 종목 추가 ---
with st.sidebar:
    st.header("➕ 종목 추가")
    input_code = st.text_input("종목코드 (6자리)", placeholder="예: 005930")
    input_price = st.number_input("추천가 입력", min_value=0, step=100)
    
    if st.button("등록하기"):
        name, _ = get_naver_price(input_code)
        if name:
            st.session_state.my_stocks.append({"종목명": name, "코드": input_code, "추천가": input_price})
            save_data(st.session_state.my_stocks)
            st.rerun()
        else:
            st.error("코드를 확인해주세요.")

# --- 메인 화면 ---
if st.session_state.my_stocks:
    display_data = []
    for s in st.session_state.my_stocks:
        _, latest_p = get_naver_price(s["코드"])
        if latest_p:
            profit = ((latest_p - s["추천가"]) / s["추천가"]) * 100
            display_data.append({
                "종목명": s["종목명"],
                "코드": s["코드"],
                "추천가": s["추천가"],
                "현재가": latest_p,
                "수익률": profit
            })
    
    df = pd.DataFrame(display_data)

    # 🎨 수익률 색깔 입히는 함수
    def color_profit(val):
        color = 'red' if val > 0 else 'blue' if val < 0 else 'black'
        return f'color: {color}; font-weight: bold'

    st.subheader("📋 내 종목 리스트")
    
    # 표 출력 (색깔 적용)
    styled_df = df.style.format({
        "추천가": "₩{:,.0f}",
        "현재가": "₩{:,.0f}",
        "수익률": "{:+.2f}%"
    }).applymap(color_profit, subset=['수익률'])

    st.table(styled_df) # 색깔을 위해 다시 st.table로 복귀

    # --- 수정 및 삭제 도구 ---
    st.divider()
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("⚙️ 가격 수정")
        edit_target = st.selectbox("수정할 종목", [s["종목명"] for s in st.session_state.my_stocks], key="edit_sel")
        new_price = st.number_input("새 추천가", min_value=0, step=100)
        if st.button("추천가 업데이트"):
            for s in st.session_state.my_stocks:
                if s["종목명"] == edit_target:
                    s["추천가"] = new_price
            save_data(st.session_state.my_stocks)
            st.success("수정 완료!")
            st.rerun()

    with col2:
        st.subheader("🗑️ 종목 삭제")
        delete_target = st.selectbox("삭제할 종목", [s["종목명"] for s in st.session_state.my_stocks], key="del_sel")
        if st.button("리스트에서 삭제"):
            st.session_state.my_stocks = [s for s in st.session_state.my_stocks if s["종목명"] != delete_target]
            save_data(st.session_state.my_stocks)
            st.rerun()
else:
    st.info("왼쪽에서 종목을 추가해주세요!")