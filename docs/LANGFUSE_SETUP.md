# Langfuse Setup Guide (Docker)

This guide shows you how to set up Langfuse for LLM observability using the included Docker container.

## What is Langfuse?

Langfuse is an open-source LLM observability platform that provides:
- **LLM Tracing**: Track every LLM call end-to-end
- **Token Usage**: Monitor and analyze token consumption
- **Cost Tracking**: Calculate costs across different providers
- **Latency Monitoring**: Identify slow queries and bottlenecks
- **Quality Analytics**: Analyze response patterns and quality

## Quick Start

### 1. Start Langfuse Container

Langfuse is already configured in `docker-compose.yml` and will start automatically:

```bash
docker-compose up -d
```

This starts:
- **PostgreSQL** (database for Langfuse)
- **Langfuse** (UI and API at http://localhost:3000)
- **API, UI, Redis, Prometheus** (your RAG application)

### 2. Access Langfuse UI

Open your browser to:
```
http://localhost:3000
```

### 3. Create Account and Project

**First time setup:**

1. Click **"Sign up"** on the Langfuse UI
2. Create an account (this is local, no cloud signup needed)
3. Verify your email won't work locally, so click the verification link in the logs:
   ```bash
   docker-compose logs langfuse | grep "verify"
   ```
4. Log in to Langfuse
5. Click **"New Project"**
6. Give it a name (e.g., "RAG System")

### 4. Get API Keys

1. In Langfuse, go to **Settings** → **API Keys**
2. Click **"Create new API key"**
3. Copy the **Public Key** (starts with `pk-lf-...`)
4. Copy the **Secret Key** (starts with `sk-lf-...`)

### 5. Configure Environment

Add the keys to your `.env` file:

```bash
# Enable observability
ENABLE_OBSERVABILITY=true

# Paste your keys from Langfuse
LANGFUSE_PUBLIC_KEY=pk-lf-xxxxxxxxxxxxxxxxxx
LANGFUSE_SECRET_KEY=sk-lf-xxxxxxxxxxxxxxxxxx
```

**Note:** `LANGFUSE_HOST` is automatically set to `http://langfuse:3000` in docker-compose.yml

### 6. Restart API Service

```bash
docker-compose restart api
```

### 7. Test the Integration

Make a query through your UI at http://localhost:8501

Then check Langfuse at http://localhost:3000 - you should see:
- A new trace for your query
- Retrieval span showing documents retrieved
- LLM generation span with token usage
- Cache lookup span (if applicable)

---

## What Gets Traced?

### Query Flow
Every query creates a **trace** with these **spans**:

1. **`cache_lookup`** - Redis cache check
   - Input: Query text
   - Output: Cache hit/miss
   - Metadata: Similarity score

2. **`retrieval`** - Vector search
   - Input: Query embedding
   - Output: Retrieved documents
   - Metadata: Number of results, similarity scores, retrieval time

3. **`llm_generation`** - LLM response
   - Input: Prompt with context
   - Output: Generated answer
   - Metadata: Model name, token count, generation time

### Example Trace Structure
```
rag_query (trace)
├── cache_lookup (span) - 5ms
├── retrieval (span) - 45ms
│   ├── num_results: 5
│   ├── top_similarity: 0.82
│   └── avg_similarity: 0.71
└── llm_generation (span) - 1200ms
    ├── model: claude-3-5-sonnet-20241022
    ├── input_tokens: 1523
    ├── output_tokens: 287
    └── total_tokens: 1810
```

---

## Using Langfuse UI

### Dashboard
- **Total requests**: Number of queries
- **Token usage**: Input/output tokens over time
- **Latency**: P50, P95, P99 percentiles
- **Error rate**: Failed requests

### Traces
- View all requests chronologically
- Filter by status, user, tags
- Click any trace to see detailed spans
- See exact prompts and responses

### Sessions
- Group related queries
- Track conversation flows
- Analyze user journeys

### Prompts
- Version your prompts
- Compare performance across versions
- A/B test different prompt strategies

### Playground
- Test prompts interactively
- Compare model outputs
- Iterate on prompt engineering

---

## Advanced Configuration

### Custom Metadata

Add metadata to traces in your code:

```python
from src.observability.langfuse_tracer import tracer

with tracer.trace_query(
    query="What is RAG?",
    metadata={
        "user_id": "user123",
        "session_id": "session456",
        "source": "web_ui"
    }
) as trace:
    # Your query processing
    pass
```

### Production Deployment

For production, use these Docker Compose settings:

```yaml
langfuse:
  environment:
    # Generate secure random strings (32+ chars)
    NEXTAUTH_SECRET: your-secure-random-secret-here
    SALT: your-secure-random-salt-here

    # Use your domain
    NEXTAUTH_URL: https://langfuse.yourdomain.com

    # Optional: External Postgres
    DATABASE_URL: postgresql://user:pass@your-postgres:5432/langfuse

postgres:
  environment:
    # Strong password
    POSTGRES_PASSWORD: your-strong-password
  volumes:
    # Persistent storage
    - /path/to/backup:/var/lib/postgresql/data
```

### Backup Langfuse Data

```bash
# Backup PostgreSQL database
docker-compose exec postgres pg_dump -U postgres langfuse > langfuse_backup.sql

# Restore backup
docker-compose exec -T postgres psql -U postgres langfuse < langfuse_backup.sql
```

---

## Monitoring Metrics

### Key Metrics to Track

**Token Usage:**
```
Total tokens per query = input_tokens + output_tokens
Cost = (input_tokens × input_price) + (output_tokens × output_price)
```

**Latency Breakdown:**
- Cache lookup: < 10ms (good)
- Retrieval: 20-100ms (good)
- LLM generation: 500-3000ms (depends on model)

**Quality Indicators:**
- Retrieval similarity > 0.7 (high quality)
- 3+ sources retrieved (good coverage)
- No errors in trace (reliability)

---

## Troubleshooting

### Langfuse Not Starting

**Check logs:**
```bash
docker-compose logs langfuse
docker-compose logs postgres
```

**Common issues:**
- PostgreSQL not ready: Wait 10s and check again
- Port 3000 in use: Change port in docker-compose.yml
- Database connection failed: Check DATABASE_URL

### Traces Not Appearing

**Checklist:**
1. ✅ `ENABLE_OBSERVABILITY=true` in `.env`
2. ✅ API keys are correct in `.env`
3. ✅ Restarted API after setting keys: `docker-compose restart api`
4. ✅ No errors in API logs: `docker-compose logs api`

**Verify connection:**
```bash
# Check API can reach Langfuse
docker-compose exec api curl http://langfuse:3000
```

### Performance Impact

Langfuse tracing adds ~5-15ms latency per request:
- Async tracking: Minimal blocking
- Batched uploads: Network efficient
- Local network: Fast within Docker

To disable temporarily:
```bash
# In .env
ENABLE_OBSERVABILITY=false

# Restart
docker-compose restart api
```

---

## Cost Analysis Example

### Claude 3.5 Sonnet Pricing (Jan 2025)
- Input: $3 / 1M tokens
- Output: $15 / 1M tokens

### Typical RAG Query
- Input tokens: ~1,500 (system prompt + 5 documents + query)
- Output tokens: ~300 (answer)
- Cost per query: $0.0045 (0.45 cents)

### Monthly Projections
```
1,000 queries/month  = $4.50
10,000 queries/month = $45.00
100,000 queries/month = $450.00
```

Langfuse shows these costs in real-time!

---

## Next Steps

1. **Set up alerts**: Get notified of high latency or errors
2. **Analyze patterns**: Find common queries for caching
3. **Optimize costs**: Identify expensive queries
4. **Improve quality**: Track confidence scores
5. **A/B test prompts**: Compare different prompt versions

For more features, see the [Langfuse Documentation](https://langfuse.com/docs)

---

## Architecture

```
┌─────────────────┐
│  Your Browser   │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌─────────┐ ┌──────────┐
│   UI    │ │ Langfuse │
│  :8501  │ │  :3000   │
└────┬────┘ └────┬─────┘
     │           │
     ▼           │
┌─────────┐      │
│   API   │──────┘
│  :8000  │  (traces)
└────┬────┘
     │
     ▼
┌──────────┐
│PostgreSQL│
│  :5432   │
└──────────┘
```

All services run in the same Docker network for fast communication.
