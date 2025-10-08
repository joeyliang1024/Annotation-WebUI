import streamlit as st
import pandas as pd
import re
from pathlib import Path
import sqlite3
from datetime import datetime

# --- 基本設定與頁面配置 ---
st.set_page_config(
    page_title="模型輸出標注工具 v2",
    page_icon="✍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 資料庫與檔案路徑 ---
DATA_FILE = Path("data/translation_comparasion/translated_data_100.csv")
DB_FILE = Path("record/annotations.db")

# --- 資料庫核心功能 ---

def init_db():
    """初始化資料庫，建立 annotations 表格"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # 建立表格，UNIQUE 約束確保同一個使用者對同一筆資料只有一筆標注
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS annotations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_index INTEGER NOT NULL,
            annotator TEXT NOT NULL,
            best_model TEXT,
            worst_model TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(data_index, annotator)
        )
    """)
    conn.commit()
    conn.close()

def save_annotation_to_db(data_index, annotator, best_model, worst_model):
    """將單筆標注儲存或更新至資料庫 (UPSERT)"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # 使用 INSERT OR REPLACE 來實現 UPSERT 功能
    # 如果 (data_index, annotator) 已存在，則更新，否則插入新的一筆
    cursor.execute("""
        INSERT OR REPLACE INTO annotations (data_index, annotator, best_model, worst_model, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, (data_index, annotator, best_model, worst_model, datetime.now()))
    conn.commit()
    conn.close()

def load_annotations_from_db(annotator, data_size):
    """從資料庫為特定使用者載入已有的標注"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT data_index, best_model, worst_model FROM annotations WHERE annotator=?", (annotator,))
    rows = cursor.fetchall()
    conn.close()

    # 初始化一個空的標注列表
    annotations = [{} for _ in range(data_size)]
    for row in rows:
        idx, best, worst = row
        if idx < data_size: # 確保索引在範圍內
            annotations[idx] = {'best': best, 'worst': worst}
    return annotations


# --- 資料載入與處理 ---

@st.cache_data
def load_data(file_path):
    """從 CSV 檔案載入資料"""
    if not file_path.exists():
        st.error(f"錯誤：找不到資料檔案 '{file_path}'。")
        return pd.DataFrame()
    return pd.read_csv(file_path)

@st.cache_data
def get_model_names(df):
    """從 DataFrame 的欄位名稱中提取模型名稱"""
    model_names = {match.group(1) for col in df.columns if (match := re.match(r"(.*)_generated_question", col))}
    return sorted(list(model_names))

# --- Session State 初始化 ---

def initialize_session_state(data_df, username):
    """初始化 session state，用於儲存使用者進度與標注"""
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
        st.session_state.username = ""
    
    # 登入成功後，載入該使用者的進度
    if username:
        annotations = load_annotations_from_db(username, len(data_df))
        st.session_state.annotations = annotations

        # 尋找第一筆未完成的標注，作為起始點
        first_incomplete = next((i for i, anno in enumerate(annotations) if not anno), 0)
        st.session_state.current_index = first_incomplete


# --- 頁面渲染函式 ---

def render_login_page():
    """渲染登入頁面"""
    st.header("✍️ 歡迎使用資料標注工具 v2 (SQL版)")
    username = st.text_input("請輸入您的標注者名稱：", key="username_input")
    
    if st.button("開始標注", type="primary"):
        if username:
            st.session_state.username = username
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.warning("請輸入名稱！")

def render_annotation_page(data_df, model_names):
    """渲染標注主頁面"""
    # --- 固定頂部的進度條和登出按鈕 ---
    top_bar_css = """
    <style>
    .fixed-top-bar {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        background-color: var(--card-background-color); /* Use Streamlit's theme variable */
        padding: 10px 20px; /* Add some padding */
        border-bottom: 1px solid var(--border-color); /* Use Streamlit's theme variable */
        z-index: 999; /* Higher z-index to ensure it stays on top */
        box-shadow: 0 2px 4px rgba(0,0,0,0.1); /* Optional: add a subtle shadow */
        display: flex; /* Use flexbox for alignment */
        align-items: center; /* Vertically center items */
        gap: 20px; /* Space between progress bar and button */
    }
    .fixed-top-bar .stProgress {
        flex-grow: 1; /* Progress bar takes available space */
    }
    .fixed-top-bar .stButton {
        flex-shrink: 0; /* Button doesn't shrink */
    }
    /* Adjust main content padding to prevent overlap with fixed top/bottom bars */
    .st-emotion-cache-1jicfl2 { /* Streamlit specific class for the main content block */
        padding-top: 5rem; /* Adjust based on top bar height */
        padding-bottom: 5rem; /* Adjust based on bottom bar height */
    }
    /* Hide the default Streamlit header margin to avoid double padding */
    .st-emotion-cache-z5fcl4 { /* Streamlit specific class for the main content block's padding */
        padding-top: 0; 
    }
    </style>
    """
    st.markdown(top_bar_css, unsafe_allow_html=True)

    with st.container():
        st.markdown('<div class="fixed-top-bar">', unsafe_allow_html=True)
        # 顯示進度條
        progress_val = (st.session_state.current_index + 1) / len(data_df)
        st.progress(progress_val, text=f"進度: {progress_val:.0%}")
        
        # 登出按鈕
        if st.button("登出", key="logout_top_bar"):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    st.title(f"資料標注介面")
    st.markdown(f"你好，**{st.session_state.username}**！目前正在標注第 **{st.session_state.current_index + 1}** / **{len(data_df)}** 筆資料。")
    st.markdown("---")

    idx = st.session_state.current_index
    source_data = data_df.iloc[idx]
    
    # 1. 顯示來源資料 (Source)
    with st.container(border=True):
        st.subheader("來源資料 (Source)")
        st.markdown(f"**問題 (Question):**")
        st.info(source_data["source_question"])
        st.markdown(f"**答案 (Answer):**")
        st.success(source_data["source_answer"])

    st.markdown("---")

    # 2. 顯示各模型詳細輸出
    st.subheader("各模型詳細輸出")
    cols = st.columns(len(model_names))
    
    # 建立一個從原始模型名稱到 "Model X" 的映射
    model_display_names = {model: f"Model {i+1}" for i, model in enumerate(model_names)}
    display_to_original_model = {v: k for k, v in model_display_names.items()}

    for i, model in enumerate(model_names):
        with cols[i]:
            # 顯示 Model 1, Model 2... 並置中
            st.markdown(f'<h3 style="text-align: center;">{model_display_names[model]}</h3>', unsafe_allow_html=True)
            with st.container(border=True, height=250): # 整個模型輸出的大框，並固定高度
                # 使用 Streamlit 內建的 st.info 和 st.success，讓它自動適應深色模式
                st.markdown(f"**問題:**")
                st.info(source_data[f'{model}_generated_question'])
                
                st.markdown(f"**答案:**")
                st.success(source_data[f'{model}_generated_answer'])
    
    st.markdown("---")

    # 3. 選擇最好與最差
    st.subheader("請選擇最好和最差的模型")
    current_annotation = st.session_state.annotations[idx]
    
    # 將原始模型名稱轉換為顯示名稱
    current_best_display = model_display_names.get(current_annotation.get('best'))
    current_worst_display = model_display_names.get(current_annotation.get('worst'))

    # 使用顯示名稱作為 radio button 的選項
    display_options = list(model_display_names.values())

    form_cols = st.columns(2)
    with form_cols[0]:
        best_choice_display = st.radio(
            "**✅ 選擇最好 (Best):**",
            display_options,
            key=f"best_{idx}",
            index=display_options.index(current_best_display) if current_best_display else None
        )

    with form_cols[1]:
        worst_choice_display = st.radio(
            "**❌ 選擇最差 (Worst):**",
            display_options,
            key=f"worst_{idx}",
            index=display_options.index(current_worst_display) if current_worst_display else None
        )

    # 將選擇的顯示名稱轉換回原始模型名稱，以便儲存
    best_choice_original = display_to_original_model.get(best_choice_display)
    worst_choice_original = display_to_original_model.get(worst_choice_display)

    # 如果選項有變更且有效，就更新 session_state 並即時存入資料庫
    if best_choice_original and worst_choice_original:
        if best_choice_original == worst_choice_original:
             st.warning("⚠️ 「最好」和「最差」不能選擇同一個模型！")
        else:
            # 檢查是否有變動
            if current_annotation.get('best') != best_choice_original or current_annotation.get('worst') != worst_choice_original:
                st.session_state.annotations[idx] = {'best': best_choice_original, 'worst': worst_choice_original}
                save_annotation_to_db(idx, st.session_state.username, best_choice_original, worst_choice_original)
                st.toast(f"第 {idx+1} 筆標注已儲存！", icon="💾")

    # --- 固定底部的導覽按鈕 ---
    bottom_nav_css = """
    <style>
    .fixed-bottom-nav {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: var(--card-background-color); /* Use Streamlit's theme variable */
        padding: 10px 20px; /* Add some padding */
        border-top: 1px solid var(--border-color); /* Use Streamlit's theme variable */
        z-index: 999; /* Ensure it stays on top */
        box-shadow: 0 -2px 4px rgba(0,0,0,0.1); /* Optional: add a subtle shadow */
        display: flex; /* Use flexbox for alignment */
        justify-content: center; /* Center buttons horizontally */
        gap: 20px; /* Space between buttons */
    }
    </style>
    """
    st.markdown(bottom_nav_css, unsafe_allow_html=True)

    with st.container():
        st.markdown('<div class="fixed-bottom-nav">', unsafe_allow_html=True)
        # 在 footer 內部使用 columns，或直接讓 flexbox 處理
        # 移除原有的 progress bar，因為已經移到頂部
        
        # 導覽按鈕
        nav_cols_bottom = st.columns([1, 1, 1]) # 使用3列來容納兩個按鈕和中間間隔
        with nav_cols_bottom[0]:
            if st.button("⬅️ 上一筆", key="nav_prev_bottom", use_container_width=True):
                if st.session_state.current_index > 0:
                    st.session_state.current_index -= 1
                    st.rerun()
        with nav_cols_bottom[2]: # 將下一筆放在第三列
            if st.button("下一筆 ➡️", key="nav_next_bottom", use_container_width=True):
                if st.session_state.current_index < len(data_df) - 1:
                    st.session_state.current_index += 1
                    st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)


def render_dashboard_page(model_names):
    """渲染儀表板與排名頁面"""
    st.title("📊 標注結果儀表板")
    st.info("此儀表板即時從資料庫讀取所有標注者的匯總結果。")

    conn = sqlite3.connect(DB_FILE)
    # 讀取所有有效的標注
    query = "SELECT best_model, worst_model FROM annotations WHERE best_model IS NOT NULL AND worst_model IS NOT NULL"
    db_df = pd.read_sql_query(query, conn)
    conn.close()
    
    if db_df.empty:
        st.warning("資料庫中目前沒有任何已完成的標注資料。")
        return

    best_counts = db_df['best_model'].value_counts()
    worst_counts = db_df['worst_model'].value_counts()

    # 建立一個從原始模型名稱到 "Model X" 的映射
    model_display_names = {model: f"Model {i+1}" for i, model in enumerate(model_names)}
    
    # 準備用於顯示的 DataFrame 索引
    display_model_names = [model_display_names[model] for model in model_names]

    ranking_df = pd.DataFrame(index=display_model_names)
    ranking_df['被選為最佳次數'] = best_counts.reindex(model_names, fill_value=0).values # 使用原始名稱 reindex, 然後取值
    ranking_df['被選為最差次數'] = worst_counts.reindex(model_names, fill_value=0).values # 同上
    ranking_df['綜合評分'] = ranking_df['被選為最佳次數'] - ranking_df['被選為最差次數']
    ranking_df = ranking_df.sort_values(by='綜合評分', ascending=False)

    st.subheader("綜合排名")
    st.dataframe(ranking_df, use_container_width=True)

    st.subheader("視覺化圖表")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("#### ✅ 最佳選擇分佈")
        st.bar_chart(ranking_df['被選為最佳次數'])
    with col2:
        st.markdown("#### ❌ 最差選擇分佈")
        st.bar_chart(ranking_df['被選為最差次數'])
    with col3:
        st.markdown("#### 🏆 綜合評分")
        st.bar_chart(ranking_df['綜合評分'])

def render_export_page(data_df):
    """渲染資料匯出頁面"""
    st.title("💾 從資料庫匯出標注結果")
    st.write("點擊下方按鈕，將資料庫中所有標注結果與原始資料合併，並匯出成一個 CSV 檔案。")

    if st.button("產生並下載匯出檔案", type="primary"):
        conn = sqlite3.connect(DB_FILE)
        query = "SELECT data_index, annotator, best_model, worst_model, timestamp FROM annotations"
        annotations_df = pd.read_sql_query(query, conn)
        conn.close()

        if annotations_df.empty:
            st.warning("資料庫中沒有標注資料可供匯出。")
            return

        # 合併原始資料與標注資料
        # 將標注資料的索引設為 data_index 以便合併
        annotations_df.set_index('data_index', inplace=True)
        # 使用 left join，保留所有原始資料
        merged_df = data_df.join(annotations_df)

        csv = merged_df.to_csv(index=False).encode('utf-8-sig')
        st.success("🎉 匯出檔案已產生！")
        st.download_button(
            label="點此下載 CSV",
            data=csv,
            file_name="exported_annotations.csv",
            mime="text/csv",
        )

# --- 主應用程式邏輯 ---
def main():
    # 應用啟動時，初始化資料庫
    init_db()

    data_df = load_data(DATA_FILE)
    if data_df.empty:
        return

    model_names = get_model_names(data_df)

    if 'logged_in' not in st.session_state or not st.session_state.logged_in:
        render_login_page()
    else:
        # 在使用者登入後，立刻初始化/載入他的進度
        if 'annotations' not in st.session_state:
            initialize_session_state(data_df, st.session_state.username)

        st.sidebar.title("導覽列")
        st.sidebar.markdown(f"使用者: **{st.session_state.username}**")
        page = st.sidebar.radio(
            "選擇頁面",
            ("標注頁面", "儀表板", "匯出結果")
        )
        
        if page == "標注頁面":
            render_annotation_page(data_df, model_names)
        elif page == "儀表板":
            render_dashboard_page(model_names)
        elif page == "匯出結果":
            render_export_page(data_df)

if __name__ == "__main__":
    main()