import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import os
from dotenv import load_dotenv

#API="http://localhost:8003"
API = os.getenv("DASHBOARD_API_URL", "http://dashboard_api:8003")

st.set_page_config(layout="wide")
st.title("🛒 DigitalSprint AI Ecommerce Price Intelligence Engine")

# ================= SUMMARY =================
s = requests.get(f"{API}/summary").json()

c1,c2,c3,c4 = st.columns(4)
c1.metric("Total SKU", s["total"])
c2.metric("Overpriced", s["overpriced"])
c3.metric("Cheapest", s["cheapest"])
c4.metric("Same Price", s["same"])

st.divider()

tab1, tab2, tab3,tab4 = st.tabs([
    "📊 Pricing Dashboard",
    "📋 SKU Pricing Intelligence",
    "📈 SKU Trend Explorer",
    "🏢 Executive View"
])

import plotly.express as px

with tab1:

    st.subheader("📈 Pricing Insights Overview")

    resp = requests.get(f"{API}/sku-table")
    json_data = resp.json()

    if isinstance(json_data, list) and len(json_data) > 0:
        df_chart = pd.DataFrame(json_data)
        # fetch table data
        resp = requests.get(f"{API}/sku-table")
        json_data = resp.json()

        if isinstance(json_data, list) and len(json_data) > 0:

            df_chart = pd.DataFrame(json_data)

            # category mapping
            df_chart["category_label"] = df_chart["category_code"].map({
                1: "Same Price",
                2: "Cheapest",
                3: "Higher (1 platform)",
                4: "Higher (multiple)"
            })

            # =========================
            # 1. BAR CHART (COUNT)
            # =========================
            count_df = df_chart["category_label"].value_counts().reset_index()
            count_df.columns = ["Category", "Count"]

            color_map = {
                "Same Price": "#16a34a",
                "Cheapest": "#2563eb",
                "Higher (1 platform)": "#f87171",
                "Higher (multiple)": "#dc2626"
            }

            bar_fig = px.bar(
                count_df,
                x="Category",
                y="Count",
                color="Category",
                color_discrete_map=color_map,
                title="SKU Price Position Count"
            )

            # =========================
            # 2. PIE CHART (same vs cheapest vs overpriced)
            # =========================
            df_chart["simple_cat"] = df_chart["category_code"].map({
                1:"Same",
                2:"Cheapest",
                3:"Overpriced",
                4:"Overpriced"
            })

            pie_df = df_chart["simple_cat"].value_counts().reset_index()
            pie_df.columns = ["Type","Count"]

            pie_fig = px.pie(
                pie_df,
                names="Type",
                values="Count",
                title="% Distribution (Same vs Cheapest vs Overpriced)",
                color="Type",
                color_discrete_map={
                    "Same":"#16a34a",
                    "Cheapest":"#2563eb",
                    "Overpriced":"#dc2626"
                }
            )

            # =========================
            # 3. PIE CHART CATEGORY %
            # =========================
            cat_df = df_chart["category_label"].value_counts().reset_index()
            cat_df.columns = ["Category","Count"]

            pie2_fig = px.pie(
                cat_df,
                names="Category",
                values="Count",
                title="Category Code Distribution %",
                color="Category",
                color_discrete_map=color_map
            )

            # =========================
            # SHOW IN DASHBOARD
            # =========================
            c1, c2 = st.columns(2)

            with c1:
                st.plotly_chart(bar_fig, use_container_width=True)

            with c2:
                st.plotly_chart(pie_fig, use_container_width=True)

            st.plotly_chart(pie2_fig, use_container_width=True)

        else:
            st.info("No data available for charts")

        st.divider()
        st.subheader("📊 Advanced Pricing Insights")

        resp = requests.get(f"{API}/sku-table")
        json_data = resp.json()

        if isinstance(json_data, list) and len(json_data) > 0:

            df = pd.DataFrame(json_data)

            # ------------------------------------
            # A. TOP 10 OVERPRICED SKUs
            # ------------------------------------
            over_df = df[df["category_code"].isin([3,4])].copy()

            if "price_diff" in over_df.columns:
                over_df = over_df.sort_values("price_diff", ascending=False).head(10)

                fig_top10 = px.bar(
                    over_df,
                    x="sku_name",
                    y="price_diff",
                    color="price_diff",
                    title="Top 10 Overpriced SKUs (Loss Risk)",
                    color_continuous_scale="Reds"
                )

                fig_top10.update_layout(xaxis_title="SKU", yaxis_title="Loss Amount")

                st.plotly_chart(fig_top10, use_container_width=True)

            # ------------------------------------
            # B. PRICE DIFF HISTOGRAM
            # ------------------------------------
            if "price_diff" in df.columns:

                fig_hist = px.histogram(
                    df,
                    x="price_diff",
                    nbins=40,
                    title="Price Difference Distribution (Loss/Gain Spread)"
                )

                fig_hist.update_layout(xaxis_title="Price Difference", yaxis_title="SKU Count")

                st.plotly_chart(fig_hist, use_container_width=True)

            # ------------------------------------
            # C. COMPETITOR DOMINANCE
            # ------------------------------------
            if "details" in df.columns:

                platform_count = {}

                for d in df["details"].dropna():
                    d = str(d)
                    for p in ["amazon", "walmart", "target", "ebay", "bestbuy"]:
                        if p in d.lower():
                            platform_count[p] = platform_count.get(p, 0) + 1

                if platform_count:
                    dom_df = pd.DataFrame(
                        list(platform_count.items()),
                        columns=["Platform","Count"]
                    ).sort_values("Count", ascending=False)

                    fig_dom = px.bar(
                        dom_df,
                        x="Platform",
                        y="Count",
                        color="Count",
                        title="Competitor Dominance (Who beats us most)",
                        color_continuous_scale="Blues"
                    )

                    st.plotly_chart(fig_dom, use_container_width=True)

        else:
            st.info("No data for advanced charts")



# ================= MASTER PRICING TABLE =================
with tab2:

    st.subheader("📋 SKU Pricing Intelligence")

    resp = requests.get(f"{API}/sku-table")
    json_data = resp.json()

    if not isinstance(json_data, list):
        st.warning("Run analytics first")
        st.stop()

    data = pd.DataFrame(json_data)

    if data.empty:
        st.info("No pricing data available")
    else:

        # ---------- CLEAN DATA ----------
        hide_cols = ["id", "run_date"]
        for c in hide_cols:
            if c in data.columns:
                data = data.drop(columns=[c])

        details_map = {}
        if "details" in data.columns:
            details_map = dict(zip(data["sku_id"], data["details"]))
            data = data.drop(columns=["details"])

        data = data.rename(columns={
            "sku_id":"SKU",
            "sku_name":"Product",
            "my_price":"My Price",
            "category_code":"Code",
            "price_diff":"Diff"
        })

        # ---------- FILTER BY CATEGORY ----------
        st.markdown("### 🎯 Filter by Category Code")

        selected_categories = st.multiselect(
            "Select category code",
            options=[1,2,3,4],
            default=[1,2,3,4]
        )

        # apply filter FIRST
        filtered_df = data[data["Code"].isin(selected_categories)]

        if filtered_df.empty:
            st.warning("No data for selected category")
            st.stop()

        # ---------- PAGINATION AFTER FILTER ----------
        rows_per_page = 10
        total_rows = len(filtered_df)
        total_pages = (total_rows // rows_per_page) + (1 if total_rows % rows_per_page else 0)

        if "page" not in st.session_state:
            st.session_state.page = 1

        nav1, nav2, nav3 = st.columns([1,2,1])

        with nav1:
            if st.button("⬅ Prev") and st.session_state.page > 1:
                st.session_state.page -= 1

        with nav3:
            if st.button("Next ➡") and st.session_state.page < total_pages:
                st.session_state.page += 1

        nav2.markdown(
            f"<div style='text-align:center;font-weight:bold'>Page {st.session_state.page} / {max(total_pages,1)}</div>",
            unsafe_allow_html=True
        )

        start = (st.session_state.page - 1) * rows_per_page
        end = start + rows_per_page

        page_df = filtered_df.iloc[start:end]


        # ---------- HEADER ----------
        h1,h2,h3,h4,h5,h6 = st.columns([2,4,2,2,1,2])
        h1.write("SKU")
        h2.write("Product")
        h3.write("My Price")
        h4.write("Diff")
        h5.write("Code")
        h6.write("Action")

        st.divider()

        # ---------- ROWS ----------
        for _,row in page_df.iterrows():

            c1,c2,c3,c4,c5,c6 = st.columns([2,4,2,2,1,2])

            c1.write(row["SKU"])
            c2.write(row["Product"])
            c3.write(row["My Price"])
            #c4.write(row["Diff"])
            c5.write(row["Code"])

            sku = row["SKU"]
            code = int(row["Code"])
            tooltip = details_map.get(sku,"")

            # color logic
            if code == 1:
                color = "#16a34a"   # green
            elif code == 2:
                color = "#2563eb"   # blue
            elif code == 3:
                color = "#f87171"   # light red
            else:
                color = "#dc2626"   # deep red

            diff = row["Diff"]

            if diff > 0:
                c4.markdown(f"<span style='color:red;font-weight:bold'>+{diff}</span>", unsafe_allow_html=True)
            elif diff < 0:
                c4.markdown(f"<span style='color:green;font-weight:bold'>{diff}</span>", unsafe_allow_html=True)
            else:
                c4.write(diff)

            btn_html = f"""
            <style>
            .btn-{sku} {{
                background-color:{color};
                color:white;
                padding:6px 14px;
                border:none;
                border-radius:6px;
                cursor:pointer;
            }}
            </style>
            <button class="btn-{sku}" title="{tooltip}">
                Update Price
            </button>
            """

            c6.markdown(btn_html, unsafe_allow_html=True)

# ================= TREND =================
with tab3:

    st.subheader("📈 SKU Trend Explorer")
    sku = st.text_input("Enter SKU ID to view trend")
    if sku:
        try:
            related = requests.get(f"{API}/related-sku/{sku}").json()
            st.subheader("🔗 Related SKUs")
            if related:
                st.success("Related SKU group found")

                st.write(
                    " | ".join(related)
                )

            else:
                st.info("No related SKUs found")
       
            res = requests.get(f"{API}/trend/{sku}")
            data = res.json()

            my = pd.DataFrame(data.get("my", []))

            if not my.empty:
                import plotly.express as px

                fig = px.line(
                    my,
                    x="recorded_at",
                    y="price",
                    title="My Price Trend"
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No price history for this SKU")

        except Exception as e:
            st.error("Trend service error")

#----------------- EXECUTIVE SUMMARY ----------------
with tab4:

    st.title("🏢 Executive Pricing Dashboard")

    res = requests.get(f"{API}/executive-summary").json()

    if not res:
        st.info("No data available")
        st.stop()

    # ================= KPI ROW =================
    c1,c2,c3,c4,c5 = st.columns(5)

    c1.metric("Total SKUs", res["total_sku"])
    c2.metric("Overpriced SKUs", res["overpriced_count"])
    c3.metric("Cheapest SKUs", res["cheapest_count"])
    c4.metric("Potential Revenue Risk ₹", res["potential_loss"])
    c5.metric("Avg Price Diff", res["avg_price_diff"])

    st.divider()

    # ================= REVENUE RISK CHART =================
    st.subheader("💰 Revenue Risk Distribution")

    df = pd.DataFrame(requests.get(f"{API}/sku-table").json())

    if not df.empty:
        risk_df = df[df["price_diff"] > 0]

        import plotly.express as px

        fig = px.histogram(
            risk_df,
            x="price_diff",
            nbins=30,
            title="Revenue Loss Risk Distribution"
        )

        st.plotly_chart(fig, use_container_width=True)

    # ================= OPPORTUNITY =================
    st.subheader("🚀 Pricing Opportunity (We are cheapest)")

    opp_df = df[df["category_code"]==2].sort_values("price_diff").head(10)

    st.dataframe(
        opp_df[["sku_name","my_price","price_diff"]],
        use_container_width=True
    )

    # ================= REVENUE RISK BY COMPETITOR =================
    st.subheader("🏆 Revenue Risk by Competitor")

    risk_data = requests.get(f"{API}/revenue-risk-competitor").json()

    if risk_data:
        df_risk = pd.DataFrame(risk_data)

        import plotly.express as px
        fig = px.bar(
            df_risk,
            x="competitor",
            y="loss",
            color="loss",
            title="Revenue Risk by Competitor",
            text_auto=True
        )

        st.plotly_chart(fig, use_container_width=True)

# ================= DAILY PRICE WAR TRACKER =================
    st.subheader("⚔️ Daily Price War Tracker")

    war = requests.get(f"{API}/daily-price-war").json()

    if war:
        df = pd.DataFrame(war)

        st.dataframe(
            df[[
                "product_name",
                "platform",
                "price_yest",
                "price_today",
                "drop"
            ]],
            use_container_width=True
        )

        import plotly.express as px
        fig = px.bar(
            df.head(15),
            x="product_name",
            y="drop",
            color="platform",
            title="Top Price Drops Today"
        )

        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No competitor price drop today")

