# Running the Streamlit UI

This guide shows you how to run and test the Streamlit web interface.

## Quick Start

### Step 1: Start the API Server

The Streamlit UI communicates with the FastAPI backend, so you need to start it first.

```bash
# Terminal 1: Start the API
cd /Users/nitishkumar/Documents/conversestional_ai
source .venv/bin/activate
uvicorn src.api.main:app --reload
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
```

### Step 2: Start Streamlit

```bash
# Terminal 2: Start Streamlit UI
cd /Users/nitishkumar/Documents/conversestional_ai
source .venv/bin/activate
streamlit run src/ui/streamlit_app.py
```

You should see:
```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

### Step 3: Open in Browser

Streamlit will automatically open your browser to:
```
http://localhost:8501
```

If it doesn't open automatically, just click the link or paste it into your browser.

---

## 🧪 **Testing the UI**

### Test 1: Check Connection

1. Look at the sidebar - you should see:
   - ✅ API Connected (green)
   - System Info showing provider, model, embedding model, and document count

If you see ❌ API Not Available:
- Make sure the API is running on http://localhost:8000
- Check Terminal 1 for any errors

### Test 2: Try Sample Questions

1. In the sidebar, under "💡 Try These Questions", click any question:
   - ❓ "What is the Transformer architecture?"
   - ❓ "Explain attention mechanism"
   - ❓ "What is BERT and how does it work?"
   - ❓ "How does self-attention differ from traditional attention?"

2. The question will automatically be sent to the chatbot

3. Watch for:
   - User message appears
   - "Thinking..." spinner shows
   - Answer appears with confidence level (HIGH/MEDIUM/LOW)
   - Sources are shown in an expandable section

### Test 3: Manual Questions

1. Type your own question in the chat input at the bottom
2. Press Enter
3. View the response

### Test 4: Adjust Settings

In the sidebar under "🎛️ Query Settings":
1. Move the "Number of results" slider (1-10)
2. This controls how many document chunks are retrieved
3. Try asking the same question with different values

### Test 5: View Sources

1. After getting an answer, expand "📄 View Sources"
2. You'll see:
   - Source filename
   - Chunk ID
   - Similarity score (0.0-1.0)

### Test 6: Export Chat

1. Ask a few questions to build up conversation history
2. Click "💾 Export Chat" button at the bottom
3. Click "Download as Text"
4. Check your Downloads folder for `chat_history.txt`

### Test 7: Clear Chat

1. Click "🗑️ Clear Chat" button
2. Conversation history is cleared
3. Start fresh

### Test 8: Re-index Documents

If you add new documents to `data/documents/`:

1. In sidebar under "📚 Document Management"
2. Click "🔄 Re-index Documents"
3. Wait for indexing to complete (shows progress)
4. New document count will appear

---

## 📋 **UI Features Checklist**

- [ ] ✅ API connection indicator
- [ ] 📊 System info (provider, model, embedding, docs)
- [ ] 🎛️ Adjustable query settings (top_k)
- [ ] 💡 4 clickable sample questions
- [ ] 💬 Chat interface with history
- [ ] 📄 Source citations with similarity scores
- [ ] 🎯 Confidence levels (high/medium/low)
- [ ] 💾 Export chat as text file
- [ ] 🗑️ Clear chat history
- [ ] 🔄 Re-index documents
- [ ] 📈 Metrics for indexed chunks

---

## 🐛 **Troubleshooting**

### Issue: "API Not Available"

**Solution:**
```bash
# Check if API is running
curl http://localhost:8000/health

# If not, start it:
uvicorn src.api.main:app --reload
```

### Issue: "No documents indexed"

**Solution:**
```bash
# Index the documents first
python scripts/init_index.py

# Or use the UI button "🔄 Re-index Documents"
```

### Issue: Streamlit won't start

**Solution:**
```bash
# Make sure you're in the right directory
cd /Users/nitishkumar/Documents/conversestional_ai

# Activate virtual environment
source .venv/bin/activate

# Check if streamlit is installed
pip list | grep streamlit

# If not installed:
pip install streamlit
```

### Issue: Connection refused

**Solution:**
- Make sure both terminals are running (API + Streamlit)
- Check ports 8000 and 8501 are not blocked
- Try restarting both services

---

## 🔧 **Configuration**

### Change API URL

Edit `src/ui/streamlit_app.py` line 11:
```python
API_URL = "http://localhost:8000"  # Change if API is on different host/port
```

### Change Streamlit Port

```bash
streamlit run src/ui/streamlit_app.py --server.port 8502
```

---

## 📊 **What You Should See**

### Sidebar (Left)
```
⚙️ Settings
  ✅ API Connected
  System Info ▼
    Provider: ollama / llama3.2
    Model: llama3.2
    Embedding: sentence-transformers/all-MiniLM-L6-v2
    Documents: 400 chunks

  🎛️ Query Settings
    Number of results: 5 [slider]
    ☑ Include sources

  💡 Try These Questions
    ❓ What is the Transformer...
    ❓ Explain attention mecha...
    ❓ What is BERT and how do...
    ❓ How does self-attention...

  📚 Document Management
    Indexed Chunks: 400
    Embedding Dimension: 384
    🔄 Re-index Documents
```

### Main Area (Right)
```
🤖 Document Q&A Chatbot
Ask questions about your documents and get AI-powered answers!

💬 Ask a Question

[Chat messages appear here]

User: What is the Transformer architecture?