"""
Metrics Dashboard - Real-time monitoring of RAG system performance
"""
import streamlit as st
import requests
import time
import os
from datetime import datetime
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List, Any
import json

# Configuration - use environment variable for Docker compatibility
API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="RAG Metrics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
    }
    .metric-value {
        font-size: 2em;
        font-weight: bold;
        color: #1f77b4;
    }
    .metric-label {
        font-size: 1em;
        color: #666;
    }
    .status-healthy {
        color: #28a745;
        font-weight: bold;
    }
    .status-unhealthy {
        color: #dc3545;
        font-weight: bold;
    }
    .metric-description {
        font-size: 0.9em;
        color: #888;
        margin-top: 5px;
    }
</style>
""", unsafe_allow_html=True)


def fetch_prometheus_metrics() -> str:
    """Fetch raw Prometheus metrics from API"""
    try:
        response = requests.get(f"{API_URL}/metrics", timeout=5)
        if response.status_code == 200:
            return response.text
        return None
    except:
        return None


def parse_prometheus_metrics(metrics_text: str) -> Dict[str, float]:
    """Parse Prometheus format metrics into a dictionary"""
    metrics = {}

    if not metrics_text:
        return metrics

    for line in metrics_text.split('\n'):
        if line.startswith('#') or not line.strip():
            continue

        try:
            # Parse metric line: metric_name{labels} value
            if '{' in line:
                # Has labels
                metric_name = line.split('{')[0]
                rest = line.split('}')[1].strip()
                labels_part = line.split('{')[1].split('}')[0]
                value = float(rest.split()[0])

                # Create key with labels
                key = f"{metric_name}{{{labels_part}}}"
                metrics[key] = value
            else:
                # No labels
                parts = line.split()
                if len(parts) >= 2:
                    metrics[parts[0]] = float(parts[1])
        except:
            continue

    return metrics


def get_metric_value(metrics: Dict[str, float], metric_name: str, labels: str = "") -> float:
    """Get a specific metric value"""
    if labels:
        key = f"{metric_name}{{{labels}}}"
    else:
        key = metric_name

    # Try exact match
    if key in metrics:
        return metrics[key]

    # Try prefix match for counters/histograms
    for k, v in metrics.items():
        if k.startswith(metric_name):
            return v

    return 0.0


def fetch_health_status() -> Dict[str, Any]:
    """Fetch system health status"""
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        if response.status_code == 200:
            return response.json()
        return {}
    except:
        return {}


def calculate_cache_hit_rate(metrics: Dict[str, float]) -> float:
    """Calculate cache hit rate percentage"""
    hits = get_metric_value(metrics, "rag_cache_operations_total", 'result="hit"')
    misses = get_metric_value(metrics, "rag_cache_operations_total", 'result="miss"')
    total = hits + misses

    if total == 0:
        return 0.0

    return (hits / total) * 100


def calculate_error_rate(metrics: Dict[str, float]) -> float:
    """Calculate error rate percentage"""
    total_queries = get_metric_value(metrics, "rag_queries_total")
    total_errors = get_metric_value(metrics, "rag_errors_total")

    if total_queries == 0:
        return 0.0

    return (total_errors / total_queries) * 100


# Header
st.title("📊 RAG System Metrics Dashboard")
st.markdown("Real-time monitoring and performance analytics")

# Sidebar controls
st.sidebar.header("⚙️ Controls")
auto_refresh = st.sidebar.checkbox("Auto-refresh", value=False)
refresh_interval = st.sidebar.slider("Refresh interval (seconds)", 5, 60, 10)

if st.sidebar.button("🔄 Refresh Now"):
    st.rerun()

# Fetch data
metrics_text = fetch_prometheus_metrics()
health_status = fetch_health_status()

if not metrics_text:
    st.error("❌ Cannot connect to API metrics endpoint. Make sure the API is running at " + API_URL)
    st.stop()

metrics = parse_prometheus_metrics(metrics_text)

# System Health
st.header("🏥 System Health")
col1, col2, col3, col4 = st.columns(4)

with col1:
    status = health_status.get("status", "unknown")
    status_class = "status-healthy" if status == "healthy" else "status-unhealthy"
    st.markdown(f'<div class="metric-card">'
                f'<div class="metric-label">API Status</div>'
                f'<div class="{status_class}">{status.upper()}</div>'
                f'</div>', unsafe_allow_html=True)

with col2:
    vector_size = health_status.get("vector_store_size", 0)
    st.metric("📚 Indexed Chunks", f"{vector_size:,}")

with col3:
    cache_enabled = health_status.get("cache_enabled", False)
    cache_status = "✅ Enabled" if cache_enabled else "❌ Disabled"
    st.metric("💾 Cache", cache_status)

with col4:
    llm_provider = health_status.get("llm_provider", "unknown")
    st.metric("🤖 LLM Provider", llm_provider.upper())

st.divider()

# Key Metrics
st.header("📈 Key Performance Indicators")

col1, col2, col3, col4 = st.columns(4)

with col1:
    total_queries = int(get_metric_value(metrics, "rag_queries_total"))
    st.metric("🔍 Total Queries", f"{total_queries:,}")
    st.caption("All-time query count")

with col2:
    cache_hit_rate = calculate_cache_hit_rate(metrics)
    st.metric("⚡ Cache Hit Rate", f"{cache_hit_rate:.1f}%")
    st.caption("Percentage of queries served from cache")

with col3:
    error_rate = calculate_error_rate(metrics)
    delta_color = "inverse" if error_rate > 5 else "normal"
    st.metric("❌ Error Rate", f"{error_rate:.2f}%", delta_color=delta_color)
    st.caption("Percentage of failed queries")

with col4:
    avg_latency = get_metric_value(metrics, "rag_query_duration_seconds_sum") / max(total_queries, 1)
    st.metric("⏱️ Avg Latency", f"{avg_latency:.2f}s")
    st.caption("Average query processing time")

st.divider()

# Cache Performance
st.header("💾 Cache Performance")
col1, col2 = st.columns(2)

with col1:
    cache_hits = int(get_metric_value(metrics, "rag_cache_operations_total", 'result="hit"'))
    cache_misses = int(get_metric_value(metrics, "rag_cache_operations_total", 'result="miss"'))

    cache_df = pd.DataFrame({
        'Type': ['Hits', 'Misses'],
        'Count': [cache_hits, cache_misses]
    })

    fig = px.pie(cache_df, values='Count', names='Type',
                 title='Cache Hit vs Miss Distribution',
                 color_discrete_sequence=['#28a745', '#dc3545'])
    fig.update_traces(textposition='inside', textinfo='percent+label+value')
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Cache Statistics")
    st.metric("✅ Cache Hits", f"{cache_hits:,}")
    st.metric("❌ Cache Misses", f"{cache_misses:,}")
    st.metric("📊 Hit Rate", f"{cache_hit_rate:.1f}%")

    # Cache effectiveness indicator
    if cache_hit_rate > 50:
        st.success("🎯 Excellent cache performance!")
    elif cache_hit_rate > 20:
        st.info("👍 Good cache performance")
    else:
        st.warning("💡 Consider reviewing cache settings")

st.divider()

# LLM Metrics
st.header("🤖 LLM Performance")
col1, col2, col3 = st.columns(3)

with col1:
    input_tokens = int(get_metric_value(metrics, "rag_llm_tokens_total", 'token_type="input"'))
    st.metric("📥 Input Tokens", f"{input_tokens:,}")

with col2:
    output_tokens = int(get_metric_value(metrics, "rag_llm_tokens_total", 'token_type="output"'))
    st.metric("📤 Output Tokens", f"{output_tokens:,}")

with col3:
    total_tokens = input_tokens + output_tokens
    st.metric("📊 Total Tokens", f"{total_tokens:,}")

# Token distribution
if total_tokens > 0:
    token_df = pd.DataFrame({
        'Type': ['Input', 'Output'],
        'Tokens': [input_tokens, output_tokens]
    })

    fig = go.Figure(data=[
        go.Bar(name='Tokens', x=token_df['Type'], y=token_df['Tokens'],
               marker_color=['#1f77b4', '#ff7f0e'])
    ])
    fig.update_layout(title='Token Distribution', yaxis_title='Token Count')
    st.plotly_chart(fig, use_container_width=True)

# Cost estimation (Claude 3.5 Sonnet pricing)
if llm_provider == "anthropic":
    input_cost = (input_tokens / 1_000_000) * 3.00  # $3 per 1M tokens
    output_cost = (output_tokens / 1_000_000) * 15.00  # $15 per 1M tokens
    total_cost = input_cost + output_cost

    st.info(f"💰 **Estimated Cost (Claude 3.5 Sonnet)**: ${total_cost:.4f} "
            f"(Input: ${input_cost:.4f} + Output: ${output_cost:.4f})")

st.divider()

# Retrieval Quality
st.header("🎯 Retrieval Quality")
col1, col2 = st.columns(2)

with col1:
    high_conf = int(get_metric_value(metrics, "rag_query_confidence_total", 'level="high"'))
    medium_conf = int(get_metric_value(metrics, "rag_query_confidence_total", 'level="medium"'))
    low_conf = int(get_metric_value(metrics, "rag_query_confidence_total", 'level="low"'))

    conf_df = pd.DataFrame({
        'Confidence': ['High', 'Medium', 'Low'],
        'Count': [high_conf, medium_conf, low_conf]
    })

    fig = px.bar(conf_df, x='Confidence', y='Count',
                 title='Query Confidence Distribution',
                 color='Confidence',
                 color_discrete_map={'High': '#28a745', 'Medium': '#ffc107', 'Low': '#dc3545'})
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Confidence Breakdown")
    total_conf = high_conf + medium_conf + low_conf

    if total_conf > 0:
        st.metric("✅ High Confidence", f"{high_conf:,}",
                 f"{(high_conf/total_conf*100):.1f}%")
        st.metric("⚠️ Medium Confidence", f"{medium_conf:,}",
                 f"{(medium_conf/total_conf*100):.1f}%")
        st.metric("❌ Low Confidence", f"{low_conf:,}",
                 f"{(low_conf/total_conf*100):.1f}%")

        if high_conf / total_conf > 0.7:
            st.success("🌟 Excellent retrieval quality!")
        elif high_conf / total_conf > 0.5:
            st.info("👍 Good retrieval quality")
        else:
            st.warning("💡 Consider improving document coverage")
    else:
        st.info("No queries processed yet")

st.divider()

# Raw Metrics Explorer
with st.expander("🔍 Raw Metrics Explorer"):
    st.subheader("All Prometheus Metrics")

    # Create searchable dataframe
    metrics_list = [{"Metric": k, "Value": v} for k, v in sorted(metrics.items())]
    df = pd.DataFrame(metrics_list)

    # Search filter
    search = st.text_input("🔎 Search metrics", "")
    if search:
        df = df[df['Metric'].str.contains(search, case=False)]

    st.dataframe(df, use_container_width=True, height=400)

    # Download button
    csv = df.to_csv(index=False)
    st.download_button(
        label="📥 Download Metrics CSV",
        data=csv,
        file_name=f"metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv"
    )

# Footer with last updated time
st.divider()
st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if auto_refresh:
    st.caption(f"Auto-refreshing every {refresh_interval} seconds...")
    time.sleep(refresh_interval)
    st.rerun()
