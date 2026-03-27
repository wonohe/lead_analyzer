import streamlit as st
import pandas as pd
import re
import plotly.express as px
import utils.data as ud
from streamlit.column_config import TextColumn

# ====== タイトル ======
st.title("Lead Analyzer")

# ====== Snowflake接続 ======
conn = st.connection("snowflake")
session = conn.session()

def combine_data(selected_dfs):
    if not selected_dfs:
        return pd.DataFrame()
    dfs = [item['df'] for item in selected_dfs]
    return pd.concat(dfs, ignore_index=True, sort=False)

# サイドバー
with st.sidebar:
    st.header("📤 ファイル管理")
    st.markdown("email列は必須です")
    uploaded_files = st.file_uploader(
        "CSVをアップロードしてね！",
        type="csv",
        accept_multiple_files=True,
        help="メールアドレスは必須です。「email」という列名でCSVに含んでください"
    )

    selected_dfs = []
    if uploaded_files:
        for file in uploaded_files:
            safe_name = re.sub(r'[^\w.-]', '_', file.name)
            df = pd.read_csv(file)
            if not ('email' in df.columns):
                st.error(f"❌ {safe_name}: email列ないじゃん！")
            else:
                selected_dfs.append({'name': safe_name, 'df': df})

    # フィルタ設定
    st.subheader("🔎 フィルタ設定")
    filter_conditions = {}
    all_columns = set()
    col2vals = {}

    # 契約イベント計測の閾値日付
    sql_filter_date = st.date_input("契約イベントの対象開始日（設定日を含む）", value=pd.to_datetime("2025-04-01"))

    for item in selected_dfs:
        df = item['df']
        for col in df.columns:
            all_columns.add(col)
            if col not in col2vals:
                col2vals[col] = set()
            col2vals[col].update(df[col].dropna().unique())

    # emailを先頭に
    sorted_cols = sorted(all_columns)
    if 'email' in sorted_cols:
        sorted_cols.remove('email')
        sorted_cols.insert(0, 'email')

    for col in sorted_cols:
        unique_vals = list(col2vals[col])
        if len(unique_vals) > 20:
            input_val = st.text_input(f"{col} で検索", key=f"filter_{col}")
            if input_val:
                filter_conditions[col] = input_val
        else:
            selected = st.multiselect(f"{col} で絞り込み", unique_vals, key=f"filter_{col}")
            if selected:
                filter_conditions[col] = selected

tab1, tab2 = st.tabs(["📊 Analyzer", "📝 使い方"])
with tab1:

    if not selected_dfs:
        st.info("💡 分析するCSVファイルを選んでね")
    else:
        combined_df = combine_data(selected_dfs)
        if not combined_df.empty:
            # フィルタ適用
            filtered_df = combined_df.copy()
            for col, condition in filter_conditions.items():
                if isinstance(condition, list):
                    filtered_df = filtered_df[filtered_df[col].isin(condition)]
                else:
                    filtered_df = filtered_df[filtered_df[col].astype(str).str.contains(condition, na=False)]

            if filtered_df.empty:
                st.warning("フィルタがきつすぎ！緩くして〜😭")
            else:
                # メールアドレスユニーク数表示
                st.info(f"📧 フィルタ後のメールアドレスユニーク数: {filtered_df['email'].nunique()}")

                with st.expander("📧 対象メールアドレス一覧（クリックで開閉）"):
                    emails = sorted(filtered_df['email'].astype(str).unique())
                    st.write(pd.DataFrame(emails, columns=["メールアドレス"]))

                # --- ここからSQL実行 ---
                if emails and sql_filter_date:
                    email_list_str = ", ".join(
                        e.replace("'", "''") for e in emails
                    )
                    sql = f"""
※ここにはメールアドレスから必要なデータを取得するSQLを記載する※
                    """
                    st.markdown("#### 対象メールアドレスでの検索結果")
                    # データ取得
                    # st.info(f"実行SQL: {sql}")
                    df_result = ud.get_data(session, sql)

                    # # フィルタ準備
                    # paid_cv_filter = st.selectbox("有料契約済み（bool_paid_cv）", options=["ALL", "TRUE", "FALSE"], index=0)
                    # trial_filter = st.selectbox("トライアル開始済み（bool_trial）", options=["ALL", "TRUE", "FALSE"], index=0)
                    # upgrade_filter = st.selectbox("アップグレード済み（bool_upgrade）", options=["ALL", "TRUE", "FALSE"], index=0)

                    # # ここでdf_resultを絞る
                    # filtered_df_result = df_result.copy()
                    # if paid_cv_filter != "ALL":
                    #     filtered_df_result = filtered_df_result[filtered_df_result['bool_paid_cv'] == paid_cv_filter]

                    # # さらにemailでselected_dfsも絞る
                    # filtered_emails = filtered_df_result['email'].unique()
                    # filtered_selected_dfs = [
                    #     {'name': item['name'], 'df': item['df'][item['df']['email'].isin(filtered_emails)]}
                    #     for item in selected_dfs if 'email' in item['df'].columns
                    # ]

                    # KPI表示処理
                    trial_space_cnt = df_result[df_result['bool_trial'] == 'TRUE']['space_id'].nunique()
                    paid_space_cnt = df_result[df_result['bool_paid_cv'] == 'TRUE']['space_id'].nunique()
                    upgrade_space_cnt = df_result[df_result['bool_upgrade'] == 'TRUE']['space_id'].nunique()
                    trial_user_num = df_result[df_result['bool_trial'] == 'TRUE']['email'].nunique()
                    paid_user_cnt = df_result[df_result['bool_paid_cv'] == 'TRUE']['email'].nunique()
                    upgrade_user_cnt = df_result[df_result['bool_upgrade'] == 'TRUE']['email'].nunique()
                    # 1段目
                    col1 = st.columns(3)
                    trial_filter = col1[0].selectbox("トライアル開始済み（bool_trial）", options=["ALL", "TRUE", "FALSE"], index=0)
                    paid_cv_filter = col1[1].selectbox("有料契約開始済み（bool_paid_cv）", options=["ALL", "TRUE", "FALSE"], index=0)
                    upgrade_filter = col1[2].selectbox("アップグレード済み (bool_upgrade)", options=["ALL", "TRUE", "FALSE"], index=0)
                    st.markdown("---")
                    # 2段目
                    cols2 = st.columns(3)
                    cols2[0].metric(label="トライアル開始スペース数", value=trial_space_cnt)
                    cols2[1].metric(label="有料契約開始スペース数", value=paid_space_cnt)
                    cols2[2].metric(label="プランアップグレード（スペース）", value=upgrade_space_cnt)
                    # 3段目
                    cols3 = st.columns(3)
                    cols3[0].metric(label="トライアル開始ユーザー数", value=trial_user_num)
                    cols3[1].metric(label="有料契約開始ユーザー数", value=paid_user_cnt)
                    cols3[2].metric(label="プランアップグレード（ユーザー）", value=upgrade_user_cnt)

                    # 表
                    df_result = pd.merge(filtered_df, df_result, on='email', how='inner')

                    # フィルタ処理
                    ## SQL結果のdatafremeの絞り込み
                    if trial_filter != "ALL":
                        df_result = df_result[df_result['bool_trial'] == trial_filter]
                    if paid_cv_filter != "ALL":
                        df_result = df_result[df_result['bool_paid_cv'] == paid_cv_filter]
                    if upgrade_filter != "ALL":
                        df_result = df_result[df_result['bool_upgrade'] == upgrade_filter]
                    ## 分析のdataframeの絞り込み
                    filtered_df = filtered_df[filtered_df['email'].isin(df_result['email'].unique())]

                    # Dataframe表示処理
                    column_config = {
                        'company_name': TextColumn(pinned=True)
                    }
                    ud.disp_df(df_result,column_config=column_config)
                    # st.dataframe(df_result, use_container_width=True, height=800)
                else:
                    st.warning("対象メールアドレスがありません")
                # --- ここまでSQL実行 ---

                target_columns = [col for col in filtered_df.columns if col != 'email']

                # 分析表示
                for i in range(0, len(target_columns), 2):
                    cols = st.columns(2, gap="large")
                    for j in range(2):
                        if i + j < len(target_columns):
                            col_name = target_columns[i + j]
                            with cols[j]:
                                st.markdown(f"### 🔍 {col_name} の分析")
                                # ユニークメールアドレス数で集計
                                vc = (
                                    filtered_df.groupby(col_name)['email']
                                    .nunique()
                                    .reset_index()
                                    .rename(columns={'email': 'ユニークメール数'})
                                )
                                if vc.shape[0] > 20:
                                    st.warning("種類が多すぎるからグラフは省略するね！🙏")
                                else:
                                    fig = px.pie(
                                        vc,
                                        names=col_name,
                                        values='ユニークメール数',
                                        title=f"{col_name}ごとのメール分布",
                                        hole=0.3
                                    )
                                    st.plotly_chart(fig, use_container_width=True)
                                ud.disp_df(vc)
                                st.markdown("**基本統計**")
                                st.dataframe(filtered_df[col_name].describe())
                                st.markdown(f"**ユニークな値の数**: {filtered_df[col_name].nunique()}")
                                st.markdown("---")

with tab2:
    st.markdown("""
#### 基本の使い方
- 1. サイドバーからCSVをアップロードする
  - 1-1. 列名として「email」は必須です
  - 1-2. 「email」以外は列がいくつあっても良いです
- 2. メインエリア（右）に、email列以外の統計情報が表示されます。サイドバーには、フィルタが表示されます
- 3. メインエリアの最上部には、emailと現在の契約状況を紐づけた情報が表示されます
  - 3-1. Snowflake内のデータを参照しています
- 4. 3の情報を表示する場合に、特定の日付以降の契約イベントのみを対象にする場合は「契約イベントの対象開始日」を操作してください

#### 注意点
- アップロードしたファイルは保存されません。リロードすると消えてしまうので、都度アップロードしてください
- 表示されている表はダウンロード可能です。表の右上に出てくるダウンロードボタンから、ダウンロードしてください
- メインエリアの「対象メールアドレスでの検索結果」は「ユニークなメールアドレス数」になります
    - アップロードファイルに複数の同一メールアドレスがあっても、１つとみなします
- 「トライアル開始スペース数」などの「スペース数」は、ユニーク数になります
    - 複数メールアドレスで同一スペースのレコードがあったとしても、１としてカウントしています
""")
