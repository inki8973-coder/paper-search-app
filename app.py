# -*- coding: utf-8 -*-
"""
Created on Mon Jan 12 15:00:16 2026

@author: user
"""

import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
import os
import re
import time

# --- 페이지 설정 ---
st.set_page_config(page_title="Nano-Meta Research Hub", page_icon="🔬", layout="wide")

# --- 1. 저널 ISSN 매핑 (추가됨) ---
JOURNAL_ISSNS = {
    "Nature": "0028-0836",
    "Science": "0036-8075",
    "Nature Photonics": "1749-4885",
    "Nature Nanotechnology": "1748-3387",
    "Nature Materials": "1476-1122",
    "Nature Communications": "2041-1723",
    "Nature Methods": "1548-7091",  # 추가됨
    "Nature Biomedical Engineering": "2157-846X",  # 추가됨
    "Science Advances": "2375-2548",
    "Light: Science & Applications": "2047-7538",
    "Advanced Materials": "0935-9648",
    "Nano Letters": "1530-6984",
    "ACS Photonics": "2330-4022",
    "Optica": "2334-2536",
    "Physical Review Letters": "0031-9007"
}

DEFAULT_KEYWORDS = [
    "nanophotonics", "metamaterials", "metasurfaces", 
    "optics", "biophotonics", "nanofabrication",
    "topological", "plasmonics"
]

# --- 2. 텍스트 처리 함수 ---
def smart_summary(text):
    if not text: return "요약할 내용이 없습니다."
    sentences = re.split(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s', text)
    clean_sentences = [s.strip() for s in sentences if len(s) > 20]
    
    if len(clean_sentences) <= 3:
        return "\n\n".join([f"• {s}" for s in clean_sentences])
    
    first = clean_sentences[0]
    middle = clean_sentences[len(clean_sentences)//2]
    last = clean_sentences[-1]
    return f"• {first}\n\n• {middle}\n\n• {last}"

# --- 3. Semantic Scholar API (초록 원문) ---
def fetch_paper_details(doi):
    if not doi: return None, None
    clean_doi = doi.replace("https://doi.org/", "")
    url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{clean_doi}?fields=abstract,tldr"
    try:
        r = requests.get(url, timeout=3)
        if r.status_code == 200:
            data = r.json()
            return data.get('abstract'), data.get('tldr', {}).get('text') if data.get('tldr') else None
        return None, None
    except:
        return None, None

# --- 4. 개별 저널 검색 함수 ---
def fetch_single_journal(journal_name, keywords, days_ago):
    base_url = "https://api.openalex.org/works"
    date_from = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    
    if journal_name not in JOURNAL_ISSNS:
        return []

    target_issn = JOURNAL_ISSNS[journal_name]
    keyword_query = "|".join(keywords)
    
    filter_param = (
        f"from_publication_date:{date_from},"
        f"primary_location.source.issn:{target_issn},"
        f"title_and_abstract.search:{keyword_query}"
    )
    
    params = {
        "filter": filter_param,
        "sort": "publication_date:desc",
        "per_page": 20,  # 최대 20개 제한
        "mailto": "researcher_app@example.com"
    }

    try:
        response = requests.get(base_url, params=params, timeout=5)
        if response.status_code == 200:
            return response.json().get('results', [])
        return []
    except:
        return []

# --- 5. CSV 저장 함수 ---
def save_to_csv(paper_data):
    file_path = "saved_papers.csv"
    df = pd.DataFrame([paper_data])
    if not os.path.exists(file_path):
        df.to_csv(file_path, index=False, encoding='utf-8-sig')
    else:
        df.to_csv(file_path, mode='a', header=False, index=False, encoding='utf-8-sig')

# --- 6. UI 구성 ---
st.title("🔬 Nano-Meta Research Hub")
st.markdown("""
<style>
    .summary-box { background-color: #f0f8ff; padding: 15px; border-radius: 8px; border-left: 5px solid #2e86c1; margin-bottom: 10px; }
    .full-abstract { font-size: 14px; color: #555; }
    .stTabs [data-baseweb="tab-list"] { gap: 2px; }
    .stTabs [data-baseweb="tab"] { height: 50px; white-space: pre-wrap; background-color: #f0f2f6; border-radius: 4px 4px 0 0; }
    .stTabs [aria-selected="true"] { background-color: #ffffff; border-top: 2px solid #ff4b4b; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("설정 (Settings)")
    journal_names = list(JOURNAL_ISSNS.keys())
    
    # 기본 선택값에 Nature Methods 등 예시로 포함
    selected_journals = st.multiselect(
        "검색할 저널 선택 (다중 선택 가능)", 
        journal_names, 
        default=["Nature Photonics", "Nature Methods", "Nature Biomedical Engineering"]
    )
    
    user_keywords = st.text_area("키워드 (OR 검색)", ", ".join(DEFAULT_KEYWORDS), height=150)
    days = st.slider("검색 기간 (일)", 7, 365, 90)
    search_btn = st.button("논문 검색 시작", type="primary")

# --- 메인 로직 ---
if search_btn:
    if not selected_journals:
        st.warning("저널을 선택해주세요.")
    else:
        keywords_list = [k.strip() for k in user_keywords.split(",") if k.strip()]
        
        st.markdown(f"##### 🔎 '{keywords_list[0]}...' 관련 최근 {days}일 논문 (저널당 최대 20건)")
        
        tabs = st.tabs(selected_journals)
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        total_journals = len(selected_journals)
        
        for i, (tab, target_journal) in enumerate(zip(tabs, selected_journals)):
            
            status_text.text(f"📡 검색 중: {target_journal} ({i+1}/{total_journals})...")
            progress_bar.progress((i) / total_journals)
            
            # API 과부하 방지
            time.sleep(1.0)
            
            with tab:
                papers = fetch_single_journal(target_journal, keywords_list, days)
                
                if not papers:
                    st.info(f"ℹ️ '{target_journal}'에서는 검색 결과가 없습니다.")
                else:
                    st.success(f"✅ {len(papers)}건 발견")
                    
                    for p in papers:
                        title = p.get('title', 'Untitled')
                        date = p['publication_date']
                        doi = p.get('doi', '')
                        cited = p.get('cited_by_count', 0)
                        
                        clean_abstract, tldr = fetch_paper_details(doi)
                        if not clean_abstract: clean_abstract = "초록 원문을 가져오지 못했습니다."
                        three_line_summary = smart_summary(clean_abstract)

                        with st.container():
                            st.markdown(f"### 📄 [{title}]({doi})")
                            c1, c2 = st.columns([0.8, 0.2])
                            c1.text(f"🗓️ {date}")
                            c2.markdown(f"**인용: {cited}**")
                            
                            st.markdown(f"""
                            <div class="summary-box">
                                <b>📝 3줄 핵심 요약:</b><br>
                                {three_line_summary}
                            </div>
                            """, unsafe_allow_html=True)
                            
                            col_btn1, col_btn2, col_btn3 = st.columns([0.25, 0.25, 0.5])
                            with col_btn1:
                                with st.expander("📖 초록 전문"):
                                    st.markdown(f"<div class='full-abstract'>{clean_abstract}</div>", unsafe_allow_html=True)
                            with col_btn2:
                                search_query = f"{title} schematic figure"
                                google_img_url = f"https://www.google.com/search?tbm=isch&q={search_query}"
                                st.markdown(f"[🖼️ 모식도 검색]({google_img_url})", unsafe_allow_html=True)
                            with col_btn3:
                                btn_key = f"{target_journal}_{p['id']}"
                                if st.button("💾 리스트 저장", key=btn_key):
                                    save_to_csv({'Title': title, 'Journal': target_journal, 'Date': date, 'DOI': doi})
                                    st.toast("저장 완료!", icon="✅")
                            
                            st.divider()

        progress_bar.progress(1.0)
        status_text.text("🎉 모든 검색이 완료되었습니다!")
        time.sleep(1)
        status_text.empty()
        progress_bar.empty()

st.markdown("---")
if os.path.exists("saved_papers.csv"):
    with st.expander("📂 내가 저장한 논문 목록 보기"):
        df = pd.read_csv("saved_papers.csv")

        st.dataframe(df, use_container_width=True)

