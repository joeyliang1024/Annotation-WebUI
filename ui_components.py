import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px # 導入 plotly.express
import plotly.colors # 導入 plotly.colors
from database import save_annotation_to_db, load_all_annotations_for_dashboard
# from data_loader import get_model_names # 為了儀表板獲取模型名稱，如果只是傳入，則不需要在這裏導入

def initialize_session_state(data_df, username):
    """初始化 session state，用於儲存使用者進度與標注"""
    from database import load_annotations_from_db # 在需要時才導入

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

def render_login_page():
    """渲染登入頁面"""
    # 這裡不顯示進度條和登出按鈕，因為這些邏輯已經移到 app.py 中根據登入狀態判斷
    st.header("✍️ 歡迎使用資料標注工具")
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
    # 頂部進度條和登出按鈕已在 app.py 中根據登入狀態處理，這裡不再需要重複渲染
    
    idx = st.session_state.current_index
    source_data = data_df.iloc[idx]
    
    # st.title 和 st.markdown 的內容會隨著頁面捲動
    st.title(f"資料標注介面")
    st.markdown(f"你好，**{st.session_state.username}**！目前正在標注第 **{st.session_state.current_index + 1}** / **{len(data_df)}** 筆資料。")
    st.markdown("---")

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
    with st.container():
        st.markdown('<div class="fixed-bottom-nav">', unsafe_allow_html=True)
        nav_cols_bottom = st.columns([1, 1, 1]) 
        with nav_cols_bottom[0]:
            if st.button("⬅️ 上一筆", key="nav_prev_bottom", use_container_width=True):
                if st.session_state.current_index > 0:
                    st.session_state.current_index -= 1
                    st.rerun()
        with nav_cols_bottom[2]: 
            if st.button("下一筆 ➡️", key="nav_next_bottom", use_container_width=True):
                if st.session_state.current_index < len(data_df) - 1:
                    st.session_state.current_index += 1
                    st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)


def render_dashboard_page(all_model_names_from_df): # 接收原始模型名稱
    """渲染儀表板與排名頁面"""
    st.title("📊 標注結果儀表板")
    st.info("此儀表板即時從資料庫讀取所有標注者的匯總結果。")

    db_df = load_all_annotations_for_dashboard() # 從資料庫加載數據
    
    if db_df.empty:
        st.warning("資料庫中目前沒有任何已完成的標注資料。")
        return

    best_counts = db_df['best_model'].value_counts()
    worst_counts = db_df['worst_model'].value_counts()

    # 直接使用原始模型名稱作為 DataFrame 的索引
    ranking_df = pd.DataFrame(index=all_model_names_from_df)
    ranking_df['被選為最佳次數'] = best_counts.reindex(all_model_names_from_df, fill_value=0).values
    ranking_df['被選為最差次數'] = worst_counts.reindex(all_model_names_from_df, fill_value=0).values
    ranking_df['綜合評分'] = ranking_df['被選為最佳次數'] - ranking_df['被選為最差次數']
    
    # 添加排名，這裡假設綜合評分越高排名越好
    ranking_df['綜合排名'] = ranking_df['綜合評分'].rank(method='dense', ascending=False).astype(int)
    ranking_df['最佳排名'] = ranking_df['被選為最佳次數'].rank(method='dense', ascending=False).astype(int)
    ranking_df['最差排名'] = ranking_df['被選為最差次數'].rank(method='dense', ascending=True).astype(int) # 最差是越少越好，所以升序

    ranking_df = ranking_df.sort_values(by='綜合評分', ascending=False)

    st.subheader("綜合排名")
    # 顯示排名和原始數據
    st.dataframe(ranking_df, use_container_width=True)

    st.subheader("視覺化圖表")

    # 針對每個指標創建水平條形圖
    def create_horizontal_bar_chart(df, value_col, title, rank_col, color_col=None, color_sequence=None):
        fig = px.bar(
            df.reset_index(), # 將索引轉換為列，以便在 Plotly 中使用
            y='index',       # Y 軸顯示模型名稱
            x=value_col,     # X 軸顯示數值
            orientation='h', # 水平條形圖
            title=title,
            labels={'index': '模型名稱', value_col: '次數/評分'},
            text_auto=True,  # 自動顯示數值
            color=color_col, # 如果需要，可以根據某一列上色
            color_continuous_scale=color_sequence, # 注意這裡改為 color_continuous_scale
            hover_data={
                'index': False, # 不在 hover 中重複顯示模型名稱
                value_col: True,
                rank_col: True  # 在 hover 中顯示排名
            }
        )
        fig.update_layout(showlegend=False) # 除非有特殊上色需求，否則不顯示圖例
        fig.update_yaxes(categoryarray=df.index.tolist(), categoryorder='array') # 保持原始排序
        return fig

    # 第一個圖表
    st.markdown("#### ✅ 最佳選擇分佈 (排名：越高越好)")
    fig_best = create_horizontal_bar_chart(
        ranking_df.sort_values(by='被選為最佳次數', ascending=True), # 為了讓 plotly 圖表Y軸從下往上排，先升序
        '被選為最佳次數',
        '最佳選擇分佈',
        '最佳排名',
        color_col='被選為最佳次數', # 可以根據數值深淺上色
        color_sequence=plotly.colors.sequential.Greens # 使用 plotly.colors.sequential
    )
    st.plotly_chart(fig_best, use_container_width=True)
    
    # 第二個圖表
    st.markdown("#### ❌ 最差選擇分佈 (排名：越低越好)")
    fig_worst = create_horizontal_bar_chart(
        ranking_df.sort_values(by='被選為最差次數', ascending=True), # 為了讓 plotly 圖表Y軸從下往上排，先升序
        '被選為最差次數',
        '最差選擇分佈',
        '最差排名',
        color_col='被選為最差次數',
        color_sequence=plotly.colors.sequential.Reds_r # 使用 plotly.colors.sequential，並反轉顏色
    )
    st.plotly_chart(fig_worst, use_container_width=True)
    
    # 第三個圖表
    st.markdown("#### 🏆 綜合評分 (排名：越高越好)")
    fig_overall = create_horizontal_bar_chart(
        ranking_df.sort_values(by='綜合評分', ascending=True), # 為了讓 plotly 圖表Y軸從下往上排，先升序
        '綜合評分',
        '綜合評分',
        '綜合排名',
        color_col='綜合評分',
        color_sequence=plotly.colors.diverging.RdYlGn # 正確使用 plotly.colors.diverging
    )
    st.plotly_chart(fig_overall, use_container_width=True)


def render_export_page(data_df):
    """渲染資料匯出頁面"""
    st.title("💾 從資料庫匯出標注結果")
    st.write("點擊下方按鈕，將資料庫中所有標注結果與原始資料合併，並匯出成一個 CSV 檔案。")

    if st.button("產生並下載匯出檔案", type="primary"):
        from database import DB_FILE # 從 database 模組獲取 DB_FILE 路徑
        conn = sqlite3.connect(DB_FILE)
        full_annotations_query = "SELECT data_index, annotator, best_model, worst_model, timestamp FROM annotations"
        full_annotations_df = pd.read_sql_query(full_annotations_query, conn)
        conn.close()

        if full_annotations_df.empty:
             st.warning("資料庫中沒有標注資料可供匯出。")
             return

        full_annotations_df.set_index('data_index', inplace=True)

        merged_df = data_df.join(full_annotations_df, how='left')

        csv = merged_df.to_csv(index=False).encode('utf-8-sig')
        st.success("🎉 匯出檔案已產生！")
        st.download_button(
            label="點此下載 CSV",
            data=csv,
            file_name="exported_annotations.csv",
            mime="text/csv",
        )