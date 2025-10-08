import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime

DB_FILE = Path("record/annotations.db") # 相對於主應用程式的路徑

def init_db():
    """初始化資料庫，建立 annotations 表格"""
    DB_FILE.parent.mkdir(parents=True, exist_ok=True) # 確保 record 資料夾存在
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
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

    annotations = [{} for _ in range(data_size)]
    for row in rows:
        idx, best, worst = row
        if idx < data_size:
            annotations[idx] = {'best': best, 'worst': worst}
    return annotations

def load_all_annotations_for_dashboard():
    """從資料庫載入所有有效的標注，用於儀表板"""
    conn = sqlite3.connect(DB_FILE)
    query = "SELECT best_model, worst_model FROM annotations WHERE best_model IS NOT NULL AND worst_model IS NOT NULL"
    db_df = pd.read_sql_query(query, conn)
    conn.close()
    return db_df