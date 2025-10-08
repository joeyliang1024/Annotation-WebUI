import streamlit as st
import pandas as pd
import re
from pathlib import Path

DATA_FILE = Path("data/translated_data_100.csv") # 相對於主應用程式的正確路徑

@st.cache_data
def load_data(file_path):
    """從 CSV 檔案載入資料"""
    if not file_path.exists():
        st.error(f"錯誤：找不到資料檔案 '{file_path}'。請確認路徑是否正確：{file_path.absolute()}")
        return pd.DataFrame()
    return pd.read_csv(file_path)

@st.cache_data
def get_model_names(df):
    """從 DataFrame 的欄位名稱中提取模型名稱"""
    model_names = {match.group(1) for col in df.columns if (match := re.match(r"(.*)_generated_question", col))}
    return sorted(list(model_names))