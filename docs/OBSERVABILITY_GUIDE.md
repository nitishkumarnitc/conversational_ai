# 📊 Observability Guide

Complete guide to monitoring and observing your RAG application.

---

## 🎯 Quick Access

### Local Development (Current Setup)

**Prometheus Metrics:**
- URL: `http://localhost:8000/metrics`
- Format: Plain text (Prometheus format)
- Updates: Real-time

**Streamlit UI:**
- URL: `http://localhost:8501`
- Shows: Response times, confidence, cache hits
- Features: Real-time performance indicators

---

## 📈 Prometheus Metrics

### Accessing Metrics

**Direct Access (Raw Metrics):**
```bash
curl http://localhost:8000/metrics
```

**Using Prometheus Server:**
1. Start Prometheus with Docker Compose:
   ```bash
   docker-compose up prometheus -d
   ```

2. Access Prometheus UI:
   - URL: `http://localhost:9090`
   - Graph Tab: Create visualizations
   - Query: Use PromQL to analyze metrics

### Available Metrics

**1. Query Metrics**
```promql
# Total queries
rag_queries_total

# Queries per second
rate(rag_queries_total[5m])

# Success rate
rate(rag_queries_total{status="success"}[5m]) / rate(rag_queries_total[5m])
```

**2. Latency Metrics**
```promql
# 95th percentile latency
histogram_quantile(0.95, rate(rag_query_duration_seconds_bucket[5m]))

# Average latency
rate(rag_query_duration_seconds_sum[5m]) / rate(rag_query_duration_seconds_count[5m])

# Latency by operation
histogram_quantile(0.95, rate(rag_query_duration_seconds_bucket{operation="retrieval"}[5m]))
```

**3. Cache Performance**
```promql
# Cache hit rate
sum(rate(rag_cache_operations_total{result="hit"}[5m])) / sum(rate(rag_cache_operations_total[5m])) * 100

# Cache entries
rag_cache_entries
```

**4. Retrieval Quality**
```promql
# Average documents retrieved
rate(rag_retrieval_documents_sum[5m]) / rate(rag_retrieval_documents_count[5m])

# Average similarity score
rate(rag_retrieval_similarity_score_sum[5m]) / rate(rag_retrieval_similarity_score_count[5m])
```

**5. LLM Performance**
```promql
# Tokens per second
rate(rag_llm_tokens_total[1m]) * 60

# LLM latency by model
histogram_quantile(0.95, rate(rag_llm_duration_seconds_bucket{model="gpt-4o-mini"}[5m]))
```

**6. Error Tracking**
```promql
# Error rate
rate(rag_errors_total[5m])

# Errors by type
sum(rate(rag_errors_total[5m])) by (error_type)

# Errors by component
sum(rate(rag_errors_total[5m])) by (component)
```

---

## 🔍 LangFuse Tracing

### Setup

1. **Get LangFuse Account:**
   - Go to: https://cloud.langfuse.com
   - Sign up for free account
   - Create new project

2. **Get API Keys:**
   - Navigate to Settings → API Keys
   - Copy Public Key and Secret Key

3. **Configure Application:**
   ```bash
   # Edit .env file
   ENABLE_OBSERVABILITY=true
   LANGFUSE_PUBLIC_KEY=pk-lf-your-key-here
   LANGFUSE_SECRET_KEY=sk-lf-your-secret-here
   LANGFUSE_HOST=https://cloud.langfuse.com
   ```

4. **Restart API:**
   ```bash
   # Stop current API
   lsof -ti:8000 | xargs kill -9

   # Start with observability enabled
   source .venv/bin/activate
   python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
   ```

### What LangFuse Tracks

**End-to-End Traces:**
- Complete query execution flow
- Nested operations (retrieval → generation)
- Timing for each step

**LLM Calls:**
- Model used
- Prompt and response
- Token counts
- Generation time
- Cost calculation

**Retrieval Operations:**
- Query text
- Number of results
- Similarity scores
- Retrieval time

**Cache Lookups:**
- Cache hits/misses
- Similarity matching scores
- Cache lookup time

### Using LangFuse Dashboard

1. **Access Dashboard:**
   - Go to: https://cloud.langfuse.com
   - Select your project

2. **View Traces:**
   - Navigate to "Traces" tab
   - See all query executions
   - Click trace for detailed breakdown

3. **Analyze Performance:**
   - "Dashboard" tab: Overview metrics
   - "Sessions" tab: User sessions
   - "Analytics" tab: Token usage, costs

4. **Key Features:**
   - **Trace Timeline:** Visual execution flow
   - **Token Analysis:** Track usage and costs
   - **Error Tracking:** Failed operations
   - **Latency Breakdown:** Where time is spent

---

## 📊 Streamlit UI Metrics

### Real-Time Performance Indicators

**Response Time:**
- Displayed after each query
- Shows: `⏱️ Response time: 2.45s`
- Indicates cache hits: `(cached)`

**Cache Indicators:**
- Green flash: `⚡ Cache hit - faster response!`
- Appears when serving from cache

**Confidence Levels:**
- **HIGH** (green): ≥0.55 similarity, ≥3 sources
- **MEDIUM** (yellow): ≥0.45 similarity, ≥2 sources
- **LOW** (red): Below thresholds

**Source Tracking:**
- View sources with similarity scores
- See which documents were used
- Track chunk IDs for debugging

### Cache Statistics

Located in sidebar under "💾 Cache Stats":
- **Cached Entries:** Number of cached queries
- Updates in real-time
- Helps understand cache effectiveness

---

## 🐳 Docker Compose Setup

### Starting All Services

```bash
# Start everything
docker-compose up -d

# Or start specific services
docker-compose up prometheus redis -d
```

### Service URLs

| Service | URL | Purpose |
|---------|-----|---------|
| API | http://localhost:8000 | Main application |
| Metrics | http://localhost:8000/metrics | Prometheus metrics |
| Streamlit | http://localhost:8501 | Web UI |
| Redis | localhost:6379 | Cache backend |
| Prometheus | http://localhost:9090 | Metrics visualization |

### Health Checks

```bash
# Check API health
curl http://localhost:8000/health

# Check cache stats
curl http://localhost:8000/cache/stats

# Check Prometheus targets
# Visit: http://localhost:9090/targets
```

---

## 📈 Creating Dashboards

### Grafana Integration (Optional)

1. **Add Grafana to docker-compose.yml:**
   ```yaml
   grafana:
     image: grafana/grafana:latest
     container_name: rag-grafana
     ports:
       - "3000:3000"
     environment:
       - GF_SECURITY_ADMIN_PASSWORD=admin
     volumes:
       - grafana_data:/var/lib/grafana
     networks:
       - rag-network
   ```

2. **Configure Prometheus Data Source:**
   - URL: http://localhost:3000
   - Add Data Source → Prometheus
   - URL: http://prometheus:9090

3. **Import Dashboard:**
   - Use provided dashboard JSON
   - Or create custom panels

### Key Dashboard Panels

**Query Performance:**
- Query rate (queries/sec)
- P95/P99 latency
- Error rate

**Cache Effectiveness:**
- Hit rate percentage
- Cache size over time
- Average response time comparison

**Resource Usage:**
- LLM token consumption
- Vector store size
- Memory usage

**Quality Metrics:**
- Average confidence levels
- Similarity score distribution
- Sources per query

---

## 🔔 Alerting

### Prometheus Alert Rules

Create `monitoring/alerts.yml`:

```yaml
groups:
  - name: rag_alerts
    interval: 30s
    rules:
      # High error rate
      - alert: HighErrorRate
        expr: rate(rag_errors_total[5m]) > 0.05
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors/sec"

      # High latency
      - alert: HighLatency
        expr: histogram_quantile(0.95, rate(rag_query_duration_seconds_bucket[5m])) > 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High query latency"
          description: "P95 latency is {{ $value }}s"

      # Low cache hit rate
      - alert: LowCacheHitRate
        expr: (sum(rate(rag_cache_operations_total{result="hit"}[10m])) / sum(rate(rag_cache_operations_total[10m])) * 100) < 20
        for: 10m
        labels:
          severity: info
        annotations:
          summary: "Low cache hit rate"
          description: "Cache hit rate is {{ $value }}%"

      # Vector store size anomaly
      - alert: VectorStoreSizeChanged
        expr: abs(delta(rag_vector_store_documents[1h])) > 100
        labels:
          severity: info
        annotations:
          summary: "Vector store size changed significantly"
```

---

## 📝 Best Practices

### Monitoring Strategy

1. **Always Monitor:**
   - Query latency (P95, P99)
   - Error rate
   - Cache hit rate

2. **Regularly Review:**
   - LangFuse traces for slow queries
   - Token usage and costs
   - Retrieval quality metrics

3. **Set Baselines:**
   - Measure normal performance
   - Set alerts above baseline
   - Track trends over time

### Performance Optimization

**Based on Metrics:**
- Low cache hit rate → Adjust similarity threshold
- High latency → Check LLM provider, optimize retrieval
- Low confidence → Review chunking strategy
- High errors → Check logs and traces

### Cost Management

**Using LangFuse:**
- Track token usage per query
- Identify expensive queries
- Optimize prompts to reduce tokens
- Monitor daily/monthly costs

---

## 🚀 Quick Commands

```bash
# View real-time metrics
watch -n 1 'curl -s http://localhost:8000/metrics | grep rag_queries_total'

# Check cache stats
curl -s http://localhost:8000/cache/stats | jq

# Test query with timing
time curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question":"What is RAG?","include_sources":false}'

# View Prometheus targets
curl -s http://localhost:9090/api/v1/targets | jq

# Clear cache
curl -X POST http://localhost:8000/cache/clear
```

---

## 📚 Additional Resources

- **Prometheus Documentation:** https://prometheus.io/docs/
- **LangFuse Documentation:** https://langfuse.com/docs
- **Grafana Dashboards:** https://grafana.com/grafana/dashboards
- **PromQL Tutorial:** https://prometheus.io/docs/prometheus/latest/querying/basics/

---

## 🎯 Summary

Your RAG application has comprehensive observability:

✅ **Prometheus Metrics** - http://localhost:8000/metrics
✅ **LangFuse Tracing** - Setup required (see above)
✅ **Streamlit UI** - http://localhost:8501 (response times visible)
✅ **Docker Compose** - All services integrated
✅ **Cache Stats** - Real-time tracking

**Start monitoring now:**
```bash
# Open Prometheus
docker-compose up prometheus -d
# Visit http://localhost:9090

# Or view metrics directly
curl http://localhost:8000/metrics
```
