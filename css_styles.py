# css_styles.py
import streamlit as st

def inject_global_css():
    """注入應用程式所需的全局 CSS 樣式"""
    css = """
    <style>
    /* 如果你仍然需要底部導覽，保留這部分 */
    .fixed-bottom-nav {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: var(--card-background-color); /* Streamlit theme variable */
        padding: 10px 20px; /* Add some padding */
        border-top: 1px solid var(--border-color); /* Streamlit theme variable */
        z-index: 999; /* Ensure it stays on top */
        box-shadow: 0 -2px 4px rgba(0,0,0,0.1); /* Optional: add a subtle shadow */
        display: flex; /* Use flexbox for alignment */
        justify-content: center; /* Center buttons horizontally */
        gap: 20px; /* Space between buttons */
    }

    /* 確保側邊欄的內容不會因為新的進度條和登出按鈕而導致滾動問題 */
    /* Streamlit 側邊欄本身會處理滾動 */

    </style>
    """
    st.markdown(css, unsafe_allow_html=True)