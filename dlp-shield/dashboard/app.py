import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import time

st.set_page_config(page_title="DLP Shield Dashboard", layout="wide")

API_URL = "http://localhost:8000"

st.title("🛡️ AI DLP Shield - Real-Time Dashboard")

# Function to fetch data
def fetch_stats():
    try:
        return requests.get(f"{API_URL}/stats").json()
    except:
        return {"total": 0, "blocked": 0, "allowed": 0, "avg_latency": 0.0}

def fetch_incidents():
    try:
        return requests.get(f"{API_URL}/incidents").json()
    except:
        return []

# Sidebar for testing
st.sidebar.header("Test /analyze Endpoint")
test_text = st.sidebar.text_area("Enter text to analyze:")
if st.sidebar.button("Analyze Text"):
    if test_text:
        try:
            res = requests.post(f"{API_URL}/analyze", json={"text": test_text, "user_id": "dashboard", "destination": "internal"})
            if res.status_code == 200:
                data = res.json()
                if data['action'] == 'BLOCKED':
                    st.sidebar.error(f"Action: {data['action']} | Reason: {data['reason']}")
                else:
                    st.sidebar.success(f"Action: {data['action']} | Reason: {data['reason']}")
            else:
                st.sidebar.error(f"Error analyzing text. Code: {res.status_code}")
        except Exception as e:
            st.sidebar.error(f"Failed to connect to API: {e}")

# Fetch metrics
stats = fetch_stats()
incidents = fetch_incidents()

# KPIs
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Requests", stats["total"])
col2.metric("Blocked", stats["blocked"])
col3.metric("Allowed", stats["allowed"])
col4.metric("Avg Latency (ms)", f"{stats['avg_latency']:.2f}")

# Plotly chart
st.subheader("Action Distribution")
if stats["total"] > 0:
    fig = px.pie(names=["Allowed", "Blocked"], values=[stats["allowed"], stats["blocked"]], hole=0.4, color_discrete_sequence=["#2ca02c", "#d62728"])
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No data available for chart.")

# Incidents table
st.subheader("Live Incidents (Last 100)")
if incidents:
    df = pd.DataFrame(incidents)
    # Apply color coding
    def color_action(val):
        if val == "BLOCKED":
            return "🔴 BLOCKED"
        return "🟢 ALLOWED"
    
    if "action" in df.columns:
        df["action"] = df["action"].apply(color_action)
    
    st.dataframe(df, use_container_width=True)
else:
    st.info("No incidents logged yet.")

# Auto-refresh
time.sleep(5)
st.rerun()
