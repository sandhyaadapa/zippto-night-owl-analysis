import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Zippto Night Owl Dashboard", layout="wide")

st.title("Zippto Night Owl — Executive Analytics Dashboard")
st.caption("India AI Open Round 2 | Data window: 3 Aug – 22 Nov 2026 (Night launch: 28 Sep 2026, 00:00 IST)")

# KPI Row
c1, c2, c3, c4 = st.columns(4)
c1.metric("Delivered Orders (16w)", "316,981", "-3,702 dups | -917 test")
c2.metric("Night Order Share", "16.89%", "29,343 night orders")
c3.metric("Night Contribution Margin", "-₹21.52", "vs ₹97.17 Day", delta_color="inverse")
c4.metric("Night Repeat Rate", "85.72%", "+14.85% Free Delivery Lift")

st.divider()

# Row 1: City Net GMV & Night CM per Order
col1, col2 = st.columns(2)

city_df = pd.DataFrame({
    "City": ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"],
    "Net GMV (₹M)": [32.12, 29.16, 17.02, 16.82],
    "Night CM / Order (₹)": [-1.77, -9.41, -50.65, -52.14],
    "Night Orders": [10070, 8973, 5239, 5061]
})

with col1:
    st.subheader("Net GMV Since Launch by City")
    fig1 = px.bar(city_df, x="City", y="Net GMV (₹M)", color="City", text_auto=".2f")
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("Night Contribution Margin per Order (₹)")
    fig2 = px.bar(city_df.sort_values("Night CM / Order (₹)"),
                  x="City", y="Night CM / Order (₹)",
                  color="Night CM / Order (₹)",
                  color_continuous_scale="RdYlGn",
                  text_auto=".2f")
    fig2.add_hline(y=0, line_dash="dash", line_color="black")
    st.plotly_chart(fig2, use_container_width=True)

# Row 2: Night vs Day Comparison & Experiment Lift
col3, col4 = st.columns(2)

comp_df = pd.DataFrame({
    "Metric": ["On-Time %", "Refund Rate %", "AOV (₹)"],
    "Night": [80.31, 2.72, 475.08],
    "Day": [66.58, 1.81, 575.30]
})

with col3:
    st.subheader("Night vs. Day Performance")
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

with col4:
    st.subheader("Free Delivery Experiment (Night Orders / User)")
    exp_df = pd.DataFrame({
        "Group": ["Control", "Free Delivery"],
        "Night Orders per User": [0.6501, 0.7467]
    })
    fig3 = px.bar(exp_df, x="Group", y="Night Orders per User", color="Group", text_auto=".4f")
    st.plotly_chart(fig3, use_container_width=True)

st.info("**Core Takeaway:** Night operations perform strongly (80.31% on-time, 85.72% repeat rate), but the ₹2,300/store/night fixed cost (₹70.23/order) turns a +₹48.71 pre-store margin into a **-₹21.52/order loss**. Focus optimization on Hyderabad and Gurugram.")