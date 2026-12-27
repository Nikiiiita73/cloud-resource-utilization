import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(page_title="Cloud Resource Utilization", page_icon="☁️", layout="wide")

# ---------- Styling ----------
st.markdown("""
<style>
    .main {background-color: #f5f7fb;}
    [data-testid="stMetric"] {
        background: white;
        padding: 16px 18px;
        border-radius: 12px;
        border: 1px solid #e8edf5;
        box-shadow: 0 2px 8px rgba(20,40,80,.04);
    }
    [data-testid="stMetric"] label,
    [data-testid="stMetric"] div[data-testid="stMetricValue"],
    [data-testid="stMetric"] p {
        color: #17233c !important;
    }
    .block-container {padding-top: 1.5rem;}
    h1, h2, h3 {color: #17233c;}
    div[data-testid="stSidebar"] {background: #111c32;}
    div[data-testid="stSidebar"] * {color: #f3f6fc;}
</style>
""", unsafe_allow_html=True)

# ---------- Sample data ----------
@st.cache_data
def make_data():
    rng = np.random.default_rng(42)
    rows = []
    servers = [f"VM-{i:03d}" for i in range(1, 31)]
    providers = ["AWS", "Azure", "Google Cloud"]
    regions = ["Mumbai", "Singapore", "US-East", "Europe-West"]
    types = ["Small", "Medium", "Large", "Compute Optimized"]
    start = datetime.now() - timedelta(days=29)

    for day in range(30):
        for server in servers:
            provider = providers[(int(server[-3:]) - 1) % len(providers)]
            region = regions[(int(server[-3:]) - 1) % len(regions)]
            instance_type = types[(int(server[-3:]) - 1) % len(types)]
            cpu = float(np.clip(rng.normal(48, 19), 5, 99))
            memory = float(np.clip(rng.normal(59, 17), 8, 99))
            storage = float(np.clip(rng.normal(54, 20), 5, 99))
            incoming = float(np.clip(rng.normal(120, 42), 10, 300))
            outgoing = float(np.clip(rng.normal(95, 35), 5, 250))
            response = float(np.clip(rng.normal(180 + cpu * 1.4, 45), 50, 650))
            cost = {"Small": 0.08, "Medium": 0.15, "Large": 0.28, "Compute Optimized": 0.34}[instance_type]
            cost = round(cost * 24 + cpu * 0.0015 + memory * 0.0008, 2)
            status = "Critical" if cpu > 85 or memory > 90 or storage > 90 else (
                "Warning" if cpu > 75 or memory > 80 or storage > 80 else "Healthy")
            rows.append({
                "Date": start + timedelta(days=day), "Server": server,
                "Provider": provider, "Region": region, "Instance Type": instance_type,
                "CPU Usage (%)": round(cpu, 1), "Memory Usage (%)": round(memory, 1),
                "Storage Usage (%)": round(storage, 1), "Network In (MB)": round(incoming, 1),
                "Network Out (MB)": round(outgoing, 1), "Response Time (ms)": round(response, 1),
                "Estimated Cost ($/day)": cost, "Status": status
            })
    return pd.DataFrame(rows)

data = make_data()

# ---------- Sidebar ----------
st.sidebar.title("☁️ Cloud Analytics")
st.sidebar.caption("Resource Utilization Monitoring")
st.sidebar.divider()

uploaded = st.sidebar.file_uploader("Upload your CSV dataset", type=["csv"])
if uploaded is not None:
    try:
        data = pd.read_csv(uploaded)
        if "Date" in data.columns:
            data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
    except Exception as e:
        st.sidebar.error(f"Could not read CSV: {e}")
        data = make_data()

required = ["Date", "Server", "Provider", "Region", "Instance Type", "CPU Usage (%)",
            "Memory Usage (%)", "Storage Usage (%)", "Network In (MB)", "Network Out (MB)",
            "Response Time (ms)", "Estimated Cost ($/day)", "Status"]
missing = [c for c in required if c not in data.columns]
if missing:
    st.error("Your CSV is missing required columns: " + ", ".join(missing))
    st.stop()

data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
data = data.dropna(subset=["Date"])
if data.empty:
    st.error("No valid date records were found in the dataset.")
    st.stop()

st.sidebar.subheader("Filters")
providers = st.sidebar.multiselect("Cloud Provider", sorted(data["Provider"].dropna().unique()), default=sorted(data["Provider"].dropna().unique()))
regions = st.sidebar.multiselect("Region", sorted(data["Region"].dropna().unique()), default=sorted(data["Region"].dropna().unique()))
servers = st.sidebar.multiselect("Server", sorted(data["Server"].dropna().unique()), default=sorted(data["Server"].dropna().unique()))
min_date, max_date = data["Date"].min().date(), data["Date"].max().date()
date_range = st.sidebar.date_input("Date Range", value=(min_date, max_date), min_value=min_date, max_value=max_date)

filtered = data[
    data["Provider"].isin(providers) &
    data["Region"].isin(regions) &
    data["Server"].isin(servers)
].copy()
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    filtered = filtered[(filtered["Date"].dt.date >= date_range[0]) & (filtered["Date"].dt.date <= date_range[1])]

if filtered.empty:
    st.warning("No records match the selected filters. Change the filters in the sidebar.")
    st.stop()

# ---------- Header ----------
st.title("☁️ Cloud Computing Resource Utilization Analysis")
st.markdown("Monitor infrastructure performance, identify resource bottlenecks, and understand cloud usage costs.")
st.caption(f"Showing {len(filtered):,} records · {filtered['Server'].nunique()} servers · {filtered['Provider'].nunique()} cloud providers")
st.divider()

# ---------- KPI cards ----------
avg_cpu = filtered["CPU Usage (%)"].mean()
avg_mem = filtered["Memory Usage (%)"].mean()
avg_storage = filtered["Storage Usage (%)"].mean()
total_cost = filtered.groupby("Server")["Estimated Cost ($/day)"].mean().sum()
critical = filtered.loc[filtered["Status"].eq("Critical"), "Server"].nunique()
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Monitored Servers", f"{filtered['Server'].nunique():,}")
k2.metric("Avg. CPU Usage", f"{avg_cpu:.1f}%")
k3.metric("Avg. Memory Usage", f"{avg_mem:.1f}%")
k4.metric("Avg. Storage Usage", f"{avg_storage:.1f}%")
k5.metric("Est. Daily Cost", f"${total_cost:,.2f}")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Overview", "⚙️ Compute & Memory", "💾 Storage & Network", "💰 Cost Analysis", "🚦 Optimization"
])

with tab1:
    left, right = st.columns([1.5, 1])
    with left:
        st.subheader("Resource utilization over time")
        daily = filtered.groupby(filtered["Date"].dt.date)[["CPU Usage (%)", "Memory Usage (%)", "Storage Usage (%)"]].mean().reset_index()
        daily = daily.rename(columns={"Date": "Day"})
        long = daily.melt(id_vars="Day", var_name="Resource", value_name="Utilization (%)")
        fig = px.line(long, x="Day", y="Utilization (%)", color="Resource", markers=True,
                      color_discrete_sequence=["#4776e6", "#13a88a", "#f4a340"])
        fig.update_layout(height=360, margin=dict(l=10,r=10,t=20,b=10), legend_title="")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.subheader("Server health distribution")
        health = filtered.groupby("Server")["Status"].agg(lambda x: x.value_counts().index[0]).value_counts().reset_index()
        health.columns = ["Status", "Servers"]
        fig = px.pie(health, names="Status", values="Servers", hole=0.58,
                     color="Status", color_discrete_map={"Healthy":"#16a085","Warning":"#f0ad4e","Critical":"#e45b5b"})
        fig.update_layout(height=360, margin=dict(l=10,r=10,t=20,b=10), legend_title="")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Resource usage by cloud provider")
    provider_avg = filtered.groupby("Provider")[["CPU Usage (%)", "Memory Usage (%)", "Storage Usage (%)"]].mean().reset_index()
    provider_long = provider_avg.melt(id_vars="Provider", var_name="Resource", value_name="Usage (%)")
    fig = px.bar(provider_long, x="Provider", y="Usage (%)", color="Resource", barmode="group",
                 color_discrete_sequence=["#4776e6", "#13a88a", "#f4a340"])
    fig.update_layout(height=330, margin=dict(l=10,r=10,t=20,b=10), legend_title="")
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("CPU utilization by server")
        cpu_server = filtered.groupby("Server", as_index=False)["CPU Usage (%)"].mean().sort_values("CPU Usage (%)", ascending=False)
        fig = px.bar(cpu_server.head(15), x="CPU Usage (%)", y="Server", orientation="h",
                     color="CPU Usage (%)", color_continuous_scale="Blues")
        fig.update_layout(height=430, yaxis={"categoryorder":"total ascending"}, coloraxis_showscale=False,
                          margin=dict(l=5,r=5,t=20,b=5))
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.subheader("Memory utilization distribution")
        fig = px.histogram(filtered, x="Memory Usage (%)", nbins=20, color_discrete_sequence=["#13a88a"])
        fig.update_layout(height=430, margin=dict(l=5,r=5,t=20,b=5), yaxis_title="Record count")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("CPU vs memory relationship")
    fig = px.scatter(filtered, x="CPU Usage (%)", y="Memory Usage (%)", color="Provider",
                     size="Response Time (ms)", hover_data=["Server", "Region", "Status"], opacity=0.7)
    fig.update_layout(height=400, margin=dict(l=5,r=5,t=20,b=5))
    st.plotly_chart(fig, use_container_width=True)

with tab3:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Storage usage by server")
        storage_server = filtered.groupby("Server", as_index=False)["Storage Usage (%)"].mean().sort_values("Storage Usage (%)", ascending=False)
        fig = px.bar(storage_server.head(15), x="Server", y="Storage Usage (%)",
                     color="Storage Usage (%)", color_continuous_scale="Oranges")
        fig.update_layout(height=380, coloraxis_showscale=False, margin=dict(l=5,r=5,t=20,b=5))
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.subheader("Network traffic")
        network = filtered.groupby(filtered["Date"].dt.date)[["Network In (MB)", "Network Out (MB)"]].mean().reset_index()
        network = network.rename(columns={"Date":"Day"})
        network_long = network.melt(id_vars="Day", var_name="Traffic", value_name="MB")
        fig = px.area(network_long, x="Day", y="MB", color="Traffic",
                      color_discrete_sequence=["#4776e6", "#9b72cf"])
        fig.update_layout(height=380, margin=dict(l=5,r=5,t=20,b=5), legend_title="")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Network in vs. network out")
    fig = px.scatter(filtered, x="Network In (MB)", y="Network Out (MB)", color="Provider",
                     hover_data=["Server", "Date"])
    fig.update_layout(height=350, margin=dict(l=5,r=5,t=20,b=5))
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.subheader("Estimated cloud cost")
    cost_daily = filtered.groupby(filtered["Date"].dt.date)["Estimated Cost ($/day)"].sum().reset_index()
    cost_daily = cost_daily.rename(columns={"Date":"Day"})
    fig = px.area(cost_daily, x="Day", y="Estimated Cost ($/day)", color_discrete_sequence=["#4776e6"])
    fig.update_layout(height=330, margin=dict(l=5,r=5,t=20,b=5))
    st.plotly_chart(fig, use_container_width=True)

    cost_provider = filtered.groupby("Provider", as_index=False)["Estimated Cost ($/day)"].mean()
    cost_provider["Estimated Cost ($/day)"] *= filtered["Server"].nunique() / max(1, cost_provider.shape[0])
    fig = px.bar(cost_provider, x="Provider", y="Estimated Cost ($/day)", color="Provider",
                 color_discrete_sequence=["#4776e6", "#13a88a", "#f4a340"])
    fig.update_layout(height=300, showlegend=False, margin=dict(l=5,r=5,t=20,b=5))
    st.plotly_chart(fig, use_container_width=True)
    st.info("Cost values are illustrative estimates generated for this academic dashboard. Replace them with actual billing/export data for real cost reporting.")

with tab5:
    st.subheader("Resource optimization insights")
    server_summary = filtered.groupby("Server").agg({
        "CPU Usage (%)":"mean", "Memory Usage (%)":"mean", "Storage Usage (%)":"mean",
        "Response Time (ms)":"mean", "Estimated Cost ($/day)":"mean", "Status":"last"
    }).reset_index()

    def recommendation(row):
        if row["CPU Usage (%)"] >= 85 or row["Memory Usage (%)"] >= 90:
            return "Scale up / investigate workload"
        if row["CPU Usage (%)"] < 20 and row["Memory Usage (%)"] < 35:
            return "Consider downsizing"
        if row["Storage Usage (%)"] >= 85:
            return "Expand storage / clean old data"
        if row["Response Time (ms)"] >= 350:
            return "Investigate latency"
        return "Operating normally"

    server_summary["Recommendation"] = server_summary.apply(recommendation, axis=1)
    st.metric("Servers requiring attention", int((server_summary["Recommendation"] != "Operating normally").sum()))
    st.dataframe(server_summary.sort_values("CPU Usage (%)", ascending=False), use_container_width=True, hide_index=True)

    st.subheader("Metric correlation heatmap")
    corr_cols = ["CPU Usage (%)", "Memory Usage (%)", "Storage Usage (%)",
                 "Network In (MB)", "Network Out (MB)", "Response Time (ms)", "Estimated Cost ($/day)"]
    corr = filtered[corr_cols].corr(numeric_only=True)
    fig = px.imshow(corr, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r",
                    zmin=-1, zmax=1)
    fig.update_layout(height=470, margin=dict(l=5,r=5,t=20,b=5))
    st.plotly_chart(fig, use_container_width=True)

# ---------- Data table and downloads ----------
st.divider()
st.subheader("Filtered resource data")
st.dataframe(filtered.sort_values("Date", ascending=False), use_container_width=True, hide_index=True)
csv = filtered.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download filtered data (CSV)", csv, "cloud_resource_utilization_filtered.csv", "text/csv")

st.caption("Academic project demo · Sample data is synthetic and does not represent live AWS, Azure, or Google Cloud infrastructure.")
