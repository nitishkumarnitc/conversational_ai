# Vector Store Configuration Guide

This RAG system supports multiple vector databases to suit different deployment scenarios and scale requirements.

## Supported Vector Stores

| Vector Store | Type | Best For | Scalability | Cost |
|-------------|------|----------|-------------|------|
| **FAISS** | Local | Development, small datasets | Low | Free |
| **Qdrant** | Local/Cloud | Advanced filtering, hybrid deployments | Medium-High | Free (local), Paid (cloud) |
| **Pinecone** | Cloud | Serverless, managed production | High | Paid |
| **Milvus** | Self-hosted | Large-scale (billions of vectors), GPU | Very High | Free (self-hosted) |

---

## Quick Start

### Using FAISS (Default - Local)

**No configuration needed!** FAISS is the default and works out of the box.

```bash
# .env file
VECTOR_STORE_PROVIDER=faiss
```

**Pros:**
- No setup required
- Fast for small-medium datasets (< 1M vectors)
- Good for development

**Cons:**
- Not distributed
- Limited to single machine memory
- No advanced filtering

---

## Qdrant Setup

### Option 1: Local Docker (Recommended for Development)

1. **Uncomment Qdrant in docker-compose.yml:**

```yaml
qdrant:
  image: qdrant/qdrant:latest
  container_name: rag-qdrant
  ports:
    - "6333:6333"
    - "6334:6334"
  volumes:
    - qdrant_data:/qdrant/storage
  networks:
    - rag-network
```

Also uncomment the volume:
```yaml
volumes:
  qdrant_data:
```

2. **Configure .env:**

```bash
VECTOR_STORE_PROVIDER=qdrant
QDRANT_HOST=qdrant  # Docker service name
QDRANT_PORT=6333
```

3. **Start services:**

```bash
docker-compose up -d qdrant
docker-compose restart api
```

### Option 2: Qdrant Cloud

1. **Sign up at https://cloud.qdrant.io**

2. **Configure .env:**

```bash
VECTOR_STORE_PROVIDER=qdrant
QDRANT_URL=https://your-cluster.qdrant.io
QDRANT_API_KEY=your-api-key-here
```

3. **Restart API:**

```bash
docker-compose restart api
```

**Qdrant Pros:**
- Advanced filtering capabilities
- Supports hybrid search (dense + sparse vectors)
- Easy to scale
- Good documentation
- Free tier available

**Qdrant Cons:**
- Cloud tier is paid for production use
- Slightly more complex than FAISS

---

## Pinecone Setup

### Cloud-Only (Serverless)

1. **Sign up at https://www.pinecone.io**

2. **Create an index** (or let the code auto-create it)

3. **Configure .env:**

```bash
VECTOR_STORE_PROVIDER=pinecone
PINECONE_API_KEY=your-api-key-here
PINECONE_ENVIRONMENT=us-east-1  # Your region
PINECONE_INDEX=rag-documents
PINECONE_CLOUD=aws  # or gcp, azure
```

4. **Restart API:**

```bash
docker-compose restart api
```

**Pinecone Pros:**
- Fully managed (no infrastructure)
- Serverless scaling
- Good performance
- Built-in monitoring

**Pinecone Cons:**
- Cloud-only (no self-hosted option)
- Pricing based on usage
- Vendor lock-in

---

## Milvus Setup (Highly Scalable)

### Local Docker (Requires etcd + MinIO)

1. **Uncomment all Milvus services in docker-compose.yml:**

```yaml
etcd:
  image: quay.io/coreos/etcd:latest
  container_name: rag-etcd
  # ... (see docker-compose.yml)

minio:
  image: minio/minio:latest
  container_name: rag-minio
  # ... (see docker-compose.yml)

milvus:
  image: milvusdb/milvus:latest
  container_name: rag-milvus
  depends_on:
    - etcd
    - minio
  # ... (see docker-compose.yml)
```

Also uncomment volumes:
```yaml
volumes:
  milvus_data:
  etcd_data:
  minio_data:
```

2. **Configure .env:**

```bash
VECTOR_STORE_PROVIDER=milvus
MILVUS_HOST=milvus  # Docker service name
MILVUS_PORT=19530
```

3. **Start services:**

```bash
docker-compose up -d etcd minio milvus
# Wait for services to be ready (~30 seconds)
docker-compose restart api
```

**Milvus Pros:**
- Handles billions of vectors
- Supports GPU acceleration
- Horizontal scaling
- Open source
- Multiple index types (IVF, HNSW, etc.)

**Milvus Cons:**
- More complex setup (requires etcd + MinIO)
- Higher resource requirements
- Steeper learning curve

---

## Configuration Reference

### Environment Variables

```bash
# Vector Store Selection
VECTOR_STORE_PROVIDER=faiss  # Options: faiss, qdrant, pinecone, milvus

# Qdrant Settings
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_URL=  # For Qdrant Cloud (optional)
QDRANT_API_KEY=  # For Qdrant Cloud (optional)

# Pinecone Settings
PINECONE_API_KEY=your-api-key
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX=rag-documents
PINECONE_CLOUD=aws

# Milvus Settings
MILVUS_HOST=localhost
MILVUS_PORT=19530
MILVUS_USER=  # Optional auth
MILVUS_PASSWORD=  # Optional auth
```

---

## Migration Between Vector Stores

To switch vector stores, you'll need to **re-index your documents**:

1. **Update .env with new vector store settings**

2. **Restart API:**
   ```bash
   docker-compose restart api
   ```

3. **Re-index documents:**
   ```bash
   python scripts/init_index.py
   ```

**Note:** Each vector store maintains its own index. Data is not automatically migrated.

---

## Performance Comparison

### Small Dataset (< 10K vectors)
- **FAISS**: Excellent (milliseconds)
- **Qdrant**: Excellent (milliseconds)
- **Pinecone**: Good (10-50ms latency to cloud)
- **Milvus**: Good (local network overhead)

### Medium Dataset (10K - 1M vectors)
- **FAISS**: Good (seconds for indexing)
- **Qdrant**: Excellent (optimized for this scale)
- **Pinecone**: Excellent (managed scaling)
- **Milvus**: Excellent (distributed indexing)

### Large Dataset (> 1M vectors)
- **FAISS**: Limited (memory constraints)
- **Qdrant**: Very Good (with clustering)
- **Pinecone**: Excellent (auto-scaling)
- **Milvus**: Excellent (billions of vectors supported)

---

## Cost Estimation

### Development/Testing
- **FAISS**: $0 (local)
- **Qdrant**: $0 (local Docker)
- **Pinecone**: ~$70/month (starter tier)
- **Milvus**: $0 (local Docker)

### Production (1M vectors, ~1K QPS)
- **FAISS**: Requires dedicated server (~$50-200/month)
- **Qdrant**: ~$100-300/month (cloud) or self-host
- **Pinecone**: ~$300-500/month (serverless)
- **Milvus**: ~$200-500/month (self-hosted cluster)

---

## Troubleshooting

### Qdrant Connection Errors
```bash
# Check if Qdrant is running
curl http://localhost:6333/health

# View logs
docker logs rag-qdrant
```

### Pinecone API Key Issues
```bash
# Test API key
curl https://api.pinecone.io/indexes \
  -H "Api-Key: YOUR_API_KEY"
```

### Milvus Not Starting
```bash
# Check dependencies
docker logs rag-etcd
docker logs rag-minio

# Verify network connectivity
docker exec -it rag-milvus curl http://etcd:2379/health
```

---

## Recommendations

### For Development:
✅ Use **FAISS** (simplest, no setup)

### For Small Production (<100K vectors):
✅ Use **Qdrant** (local Docker or cloud)

### For Medium Production (100K-10M vectors):
✅ Use **Qdrant Cloud** or **Pinecone** (managed)

### For Large Scale (>10M vectors):
✅ Use **Milvus** (self-hosted cluster) or **Pinecone** (if budget allows)

### For High-Compliance/On-Premise:
✅ Use **Qdrant** or **Milvus** (self-hosted)

---

## Advanced Features

### Qdrant Payload Filtering
```python
# Example: Filter by metadata during search
results = vector_store.search(
    query_embedding,
    filter={
        "must": [
            {"key": "filename", "match": {"value": "specific_doc.pdf"}}
        ]
    }
)
```

### Milvus GPU Acceleration
```bash
# Use GPU-enabled Milvus image
milvus:
  image: milvusdb/milvus:latest-gpu
  runtime: nvidia
```

### Pinecone Namespaces
```python
# Separate indexes by namespace (multi-tenancy)
vector_store = create_pinecone_store(
    namespace="tenant_1"
)
```

---

## Support & Resources

- **FAISS**: https://github.com/facebookresearch/faiss
- **Qdrant**: https://qdrant.tech/documentation/
- **Pinecone**: https://docs.pinecone.io/
- **Milvus**: https://milvus.io/docs

For issues specific to this implementation, see the main project README.
