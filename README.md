# Annotation-WebUI
這是一個為了給人工標注選取資料所創建的 Repository。
- 支援不同使用者使用
- 用 SQL 紀錄
- 有儀表板紀錄和視覺化目前標注成果
- 可以匯出標注成果

## Get Start
For install dependencies:
```bash
pip install pandas,plotly
```
Start the Server
```bash
# this will launch the webui with port 5002 (default).
bash launch.sh
```

## Example Data and Database
For default, this project use the [example data](data/translated_data_100.csv).
If you want to change the path, you should try to edit [`data_loader.py`](data_loader.py)
```python
DATA_FILE = Path("data/translated_data_100.csv") # 相對於主應用程式的正確路徑
```
For record, the database was saved at [`record/annotations.db`](record/annotations.db).
You can also edit the default path at [`database.py`](database.py) also.
```python
DB_FILE = Path("record/annotations.db") # 相對於主應用程式的路徑
```

## SSL Configuration
If you got an SSL config, you can edit it at [`.streamlit/config.toml`](.streamlit/config.toml)
