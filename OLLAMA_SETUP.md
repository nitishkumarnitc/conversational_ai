# Ollama Setup Guide for RAG System

This guide will help you set up Ollama to use local open-source LLMs with the RAG system.

## Why Ollama?

- ✅ **Free**: No API costs
- ✅ **Privacy**: Runs completely locally
- ✅ **No Internet Required**: Works offline after model download
- ✅ **Fast**: Optimized for local inference
- ✅ **Multiple Models**: Support for Llama, Phi, Mistral, Qwen, and more

## Installation

### macOS / Linux

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Or on macOS with Homebrew
brew install ollama
```

### Verify Installation

```bash
ollama --version
```

## Quick Start

### 1. Start Ollama Server

```bash
# Start Ollama in the background (runs on http://localhost:11434)
ollama serve
```

**Note**: Keep this terminal open, or run it in the background.

### 2. Pull a Model

Choose one of these recommended models:

```bash
# Llama 3.2 (3B) - Fast, good quality, recommended for testing
ollama pull llama3.2

# Phi-3 (3.8B) - Fast, excellent for QA tasks
ollama pull phi3

# Mistral (7B) - Larger, better quality
ollama pull mistral

# Qwen 2.5 (7B) - Great for technical content
ollama pull qwen2.5
```

**Recommendation**: Start with `llama3.2` - it's fast and works well for RAG tasks.

### 3. Test the Model

```bash
# Test that the model works
ollama run llama3.2 "What is machine learning?"
```

You should see a response. Press `Ctrl+D` or type `/bye` to exit.

### 4. Configure the RAG System

Edit your `.env` file:

```bash
# Change these lines:
LLM_PROVIDER=ollama
LLM_MODEL=llama3.2
```

### 5. Run the RAG System

```bash
# Activate virtual environment
source .venv/bin/activate

# Run the quick test
python test_rag_quick.py
```

## Available Models

| Model | Size | Speed | Quality | Use Case |
|-------|------|-------|---------|----------|
| `llama3.2` | 3B | ⚡⚡⚡ | ⭐⭐⭐ | Testing, development |
| `phi3` | 3.8B | ⚡⚡⚡ | ⭐⭐⭐⭐ | QA tasks, RAG |
| `mistral` | 7B | ⚡⚡ | ⭐⭐⭐⭐ | Production, better quality |
| `qwen2.5` | 7B | ⚡⚡ | ⭐⭐⭐⭐ | Technical content |
| `llama3.1` | 8B | ⚡⚡ | ⭐⭐⭐⭐⭐ | Best quality, slower |

## Switching Between Models

You can easily switch models by changing the `.env` file:

```bash
# Use Ollama with llama3.2
LLM_PROVIDER=ollama
LLM_MODEL=llama3.2

# Use Ollama with phi3
LLM_PROVIDER=ollama
LLM_MODEL=phi3

# Switch back to Claude (if you have credits)
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-5-sonnet-20241022

# Or use OpenAI
LLM_PROVIDER=openai
LLM_MODEL=gpt-4
```

No code changes needed - just restart your application!

## Troubleshooting

### Issue: "Connection refused" error

**Solution**: Make sure Ollama server is running:
```bash
ollama serve
```

### Issue: Model not found

**Solution**: Pull the model first:
```bash
ollama pull llama3.2
```

### Issue: Slow responses

**Solutions**:
1. Use a smaller model like `llama3.2` or `phi3`
2. Reduce `MAX_TOKENS` in `.env` (try 512 or 1024)
3. Close other applications to free up RAM

### Issue: Out of memory

**Solutions**:
1. Use a smaller model (3B instead of 7B)
2. Close other applications
3. Increase your system's swap space

## Performance Tips

1. **First query is slow**: Ollama loads the model into memory on first use. Subsequent queries are faster.

2. **Keep Ollama running**: Don't restart `ollama serve` - it keeps models in memory.

3. **Optimize tokens**: Lower `MAX_TOKENS` in `.env` for faster responses:
   ```bash
   MAX_TOKENS=512  # Faster, shorter responses
   ```

4. **Use appropriate model**:
   - Development/Testing: `llama3.2` or `phi3`
   - Production: `mistral` or `qwen2.5`

## Docker Setup (Optional)

If you want to run Ollama in Docker:

```bash
# Pull Ollama image
docker pull ollama/ollama

# Run Ollama
docker run -d -v ollama:/root/.ollama -p 11434:11434 --name ollama ollama/ollama

# Pull a model
docker exec ollama ollama pull llama3.2
```

Then set in `.env`:
```bash
LLM_BASE_URL=http://localhost:11434/v1
```

## Resources

- Ollama Website: https://ollama.com
- Ollama GitHub: https://github.com/ollama/ollama
- Model Library: https://ollama.com/library

## Next Steps

Once Ollama is set up:

1. Run the test script: `python test_rag_quick.py`
2. Start the API: `uvicorn src.api.main:app --reload`
3. Launch the UI: `streamlit run src/ui/streamlit_app.py`
4. Or use Docker: `docker-compose up`

Enjoy your free, local, open-source RAG system! 🎉
