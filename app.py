import random
import pandas as pd
import altair as alt
import streamlit as st

st.set_page_config(page_title="零售观察 · 销售看板", page_icon="📊", layout="wide")


@st.cache_data
def sample():
    rng = random.Random(42)
    rows = []
    for date in pd.date_range("2025-01-01", "2025-12-31"):
        for region, factor in zip(["华东", "华南", "华北", "西南"], [12, 10, 8, 6]):
            for category, price in zip(["数码", "家居", "运动", "美妆"], [520, 310, 230, 180]):
                promo = 1.6 if date.month in (6, 11) else 1
                orders = round(factor * promo * (1 + date.month / 40) * rng.uniform(.4, 1.6))
                sales = round(orders * price * rng.uniform(.65, 1.35))
                rows.append((date, date.month, region, category, orders, sales,
                             round(sales * rng.uniform(.15, .38))))
    return pd.DataFrame(rows, columns=["日期", "月份", "区域", "品类", "订单数", "销售额", "毛利"])


data = sample()
st.caption("零售观察　 /　 2025 年度　 ·　 模拟数据，金额单位为人民币元")
st.title("销售概览")
a, b, c = st.columns([2, 1, 1])
start, end = a.slider("月份范围", 1, 12, (1, 12), format="%d 月")
region = b.selectbox("销售区域", ["全国", *data.区域.unique()])
category = c.selectbox("商品品类", ["全部", *data.品类.unique()])
df = data[data.月份.between(start, end)]
if region != "全国":
    df = df[df.区域 == region]
if category != "全部":
    df = df[df.品类 == category]
sales, orders, profit = df.销售额.sum(), df.订单数.sum(), df.毛利.sum()
for col, (label, value) in zip(st.columns(4), [
    ("销售额", f"¥{sales:,}"), ("订单数", f"{orders:,}"),
    ("客单价", f"¥{sales/orders:,.2f}"), ("毛利率", f"{profit/sales:.1%}")]):
    col.metric(label, value, border=True)

metric = st.radio("分析指标", ["销售额", "订单数", "毛利"], horizontal=True, label_visibility="collapsed")
left, right = st.columns([2, 1])
with left.container(border=True):
    st.subheader(f"每日{metric}")
    daily = df.groupby("日期", as_index=False)[metric].sum()
    chart = alt.Chart(daily).encode(
        x=alt.X("日期:T", title=None, axis=alt.Axis(format="%m/%d")),
        y=alt.Y(metric + ":Q", title=None, axis=alt.Axis(format="~s")),
        tooltip=[alt.Tooltip("日期:T", format="%Y-%m-%d"), alt.Tooltip(metric + ":Q", format=",")])
    st.altair_chart(chart.mark_area(color="#00897B", opacity=.13, line={"color":"#00897B"}).properties(height=245), width="stretch")
    peak = daily.loc[daily[metric].idxmax()]
    st.caption(f"单日峰值　{peak.日期:%m 月 %d 日}　·　{peak[metric]:,}")
with right.container(border=True):
    group = "区域" if category != "全部" and region == "全国" else "品类"
    st.subheader(f"{group}{metric}")
    rank = df.groupby(group, as_index=False)[metric].sum().sort_values(metric, ascending=False)
    bars = alt.Chart(rank).mark_bar(color="#4668BC", size=26, cornerRadiusEnd=5).encode(
        y=alt.Y(group + ":N", sort="-x", title=None),
        x=alt.X(metric + ":Q", axis=alt.Axis(format="~s"), title=None),
        tooltip=[group, alt.Tooltip(metric + ":Q", format=",")])
    st.altair_chart(bars.properties(height=245), width="stretch")
    st.caption(f"{rank.iloc[0][group]}占当前{metric}的 {rank.iloc[0][metric]/rank[metric].sum():.1%}")
with st.expander("查看与下载每日明细"):
    detail = df.drop(columns="月份").sort_values("日期", ascending=False)
    st.download_button("下载筛选结果 · CSV", detail.to_csv(index=False).encode("utf-8-sig"), "sales.csv", "text/csv")
    st.dataframe(detail, hide_index=True, width="stretch")
