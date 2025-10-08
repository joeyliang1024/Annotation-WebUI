# main.py
import streamlit as st
from pathlib import Path

# 從新的檔案中導入功能
import database
import data_loader
import ui_components
import css_styles

# --- 基本設定與頁面配置 ---
st.set_page_config(
    page_title="韓文翻譯模型輸出標注工具",
    page_icon="✍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 主應用程式邏輯 ---
def main():
    # 應用啟動時，注入 CSS 樣式
    css_styles.inject_global_css()

    # 應用啟動時，初始化資料庫
    database.init_db()

    data_df = data_loader.load_data(data_loader.DATA_FILE)
    if data_df.empty:
        st.error("無法載入資料。請檢查 'data/translated_data_100.csv' 檔案是否存在且格式正確。")
        return

    model_names = data_loader.get_model_names(data_df)

    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        # 如果未登入，只顯示登入頁面
        ui_components.render_login_page()
    else:
        # 在使用者登入後，立刻初始化/載入他的進度
        if 'annotations' not in st.session_state:
            ui_components.initialize_session_state(data_df, st.session_state.username)
        
        # 確保 current_index 有一個初始值
        if 'current_index' not in st.session_state:
            st.session_state.current_index = 0

        st.sidebar.title("導覽列")
        st.sidebar.markdown(f"使用者: **{st.session_state.username}**")
        
        # 將進度條移到側邊欄
        st.sidebar.markdown("---") # 分隔線
        st.sidebar.subheader("標注進度")
        progress_val = (st.session_state.current_index + 1) / len(data_df) if len(data_df) > 0 else 0
        st.sidebar.progress(progress_val, text=f"已完成: {st.session_state.current_index + 1} / {len(data_df)} ({progress_val:.0%})")
        
        st.sidebar.markdown("---") # 分隔線
        page = st.sidebar.radio(
            "選擇頁面",
            ("標注頁面", "儀表板", "匯出結果")
        )

        # 登出按鈕移到側邊欄底部
        st.sidebar.markdown("---") # 分隔線
        if st.sidebar.button("登出", key="logout_sidebar_app"):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.clear() # 清除所有 session_state 以確保完全登出
            st.rerun()
            
        if page == "標注頁面":
            ui_components.render_annotation_page(data_df, model_names)
        elif page == "儀表板":
            ui_components.render_dashboard_page(model_names)
        elif page == "匯出結果":
            ui_components.render_export_page(data_df)

if __name__ == "__main__":
    main()