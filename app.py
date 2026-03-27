import streamlit as st

# 幅設定
st.set_page_config(layout="wide")

# 各ページの情報を定義 (ファイルパスと表示タイトル)
pages_data = [
    {"file": "pages/lead_analyzer.py", "title": "Lead Analyzer"},
]
# st.navigation用にst.Pageオブジェクトのリストを作成
st_pages = [st.Page(p["file"], title=p["title"]) for p in pages_data]

# ナビゲーション実行 (UIは表示しない)
pg = st.navigation(st_pages, position="hidden")
## 個別にページ表示を設定
for page in pages_data:
    st.sidebar.page_link(page=page["file"], label=page["title"])
st.sidebar.divider()

# 選択されたページの内容を表示
pg.run()

