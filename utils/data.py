import streamlit as st
import pandas as pd
import datetime
from pandas import DataFrame
import uuid
# streamlit in snowflakeがaggridに未対応なので一旦コメントアウト
# from st_aggrid import AgGrid,GridOptionsBuilder

@st.cache_data(show_spinner="Data Loading")
def get_data(_session,query) -> DataFrame:
    _df = _session.sql(query).to_pandas()
    _df.columns = _df.columns.str.lower() # カラム小文字化
    return _df

def disp_df(df, options=None, column_config=None):
    # gb = GridOptionsBuilder.from_dataframe(df)
    # gb.configure_pagination(paginationAutoPageSize=True)
    # gb.configure_default_column(editable=False, groupable=False, sortable=True, filter=True)
    # grid_options = gb.build()
    # if options:
    #     grid_options = options
    # 表示
    #AgGrid(df, gridOptions=grid_options)
    st.dataframe(df, column_config=column_config)

def disp_csv_download(df):
    csv = df.to_csv(index=False).encode('utf-8-sig')
    now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"data_{now}.csv"
    st.download_button("📥 CSV Download", csv, filename, "text/csv",key=str(uuid.uuid4()))
