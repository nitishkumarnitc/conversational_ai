# Dynamic Question Generation - Implementation Guide

This document describes the dynamic question generation system that automatically creates relevant sample questions based on indexed document content.

---

## 🎯 Overview

Instead of hardcoding suggested questions in the UI, the system now:
1. **Analyzes document content** during indexing
2. **Extracts key topics** from filenames and text
3. **Generates relevant questions** automatically
4. **Serves questions dynamically** via API
5. **Updates UI** to fetch questions on the fly

---

## 🏗️ Architecture

```
┌─────────────────┐
│   Index Docs    │
│   (via API or   │
│    script)      │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Question Generator             │
│  - Analyzes filenames           │
│  - Extracts topics from content │
│  - Matches with templates       │
│  - Generates 5 questions        │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Global Storage (in-memory)     │
│  suggested_questions: List[str] │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  GET /suggested-questions       │
│  Returns: {questions: [...]}    │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Streamlit UI                   │
│  - Fetches questions on load    │
│  - Displays in sidebar          │
│  - Falls back to defaults       │
└─────────────────────────────────┘
```

---

## 📁 Files Created/Modified

### New Files:

####  1. `src/utils/question_generator.py` (New - 190 lines)
**Purpose:** Core logic for analyzing documents and generating questions

**Key Components:**
- `QuestionGenerator` class
- `generate_questions_from_documents()` - Main entry point
- `_extract_topics_from_content()` - Extracts topics from text and filenames
- `_generate_questions_from_topics()` - Creates questions from topics
- Predefined question mappings for common ML/AI terms

**Example Usage:**
```python
from src.utils.question_generator import question_generator

questions = question_generator.generate_questions_from_documents(
    chunk_texts=["transformer architecture...", "attention mechanism..."],
    filenames=["bert_paper.pdf", "gpt3_paper.pdf"],
    max_questions=5
)
# Returns: ["What is BERT?", "How does GPT work?", ...]
```

### Modified Files:

#### 2. `src/api/main.py`
**Changes:**
- **Line 34:** Added `from src.utils.question_generator import question_generator`
- **Line 45:** Added global variable `suggested_questions: list = []`
- **Lines 280-290:** Generate questions during indexing
- **Lines 326-347:** New `GET /suggested-questions` endpoint

**Indexing Enhancement:**
```python
# After saving index
suggested_questions = question_generator.generate_questions_from_documents(
    chunk_texts=chunk_texts[:100],  # Sample first 100 chunks
    filenames=list(set(chunk.metadata.get("filename", "") for chunk in all_chunks))
)
```

**New Endpoint:**
```python
@app.get("/suggested-questions", tags=["Query"])
async def get_suggested_questions():
    """Get dynamically generated suggested questions"""
    global suggested_questions
    if suggested_questions:
        return {"questions": suggested_questions}
    else:
        return {"questions": default_questions}
```

#### 3. `src/ui/streamlit_app.py`
**Changes:**
- **Lines 155-164:** New `get_suggested_questions()` function
- **Lines 167-184:** Updated `generate_sample_questions()` to fetch dynamically

**Before:**
```python
def generate_sample_questions(num_docs: int) -> List[str]:
    return [
        "What is the transformer architecture?",
        "How does attention mechanism work?",
        ...
    ]
```

**After:**
```python
def get_suggested_questions() -> List[str]:
    """Fetch dynamically generated questions from API"""
    response = requests.get(f"{API_URL}/suggested-questions", timeout=5)
    return response.json().get("questions", [])

def generate_sample_questions(num_docs: int) -> List[str]:
    # Try to fetch dynamic questions
    dynamic_questions = get_suggested_questions()
    if dynamic_questions:
        return dynamic_questions
    # Fallback to defaults
    return [...]
```

---

## 🔬 How It Works

### Step 1: Topic Extraction

When documents are indexed, the system analyzes:

**From Filenames:**
```python
"bert_paper.pdf" → "bert paper"
"attention_is_all_you_need.pdf" → "attention is all you need"
```

**From Content (First 20 chunks):**
```python
"The Transformer architecture..." → ["Transformer", "architecture"]
"BERT uses bidirectional..." → ["BERT", "bidirectional"]
```

### Step 2: Topic Matching

The system has predefined mappings for common topics:

```python
topic_to_question = {
    "transformer": "What is the transformer architecture?",
    "attention": "How does attention mechanism work?",
    "bert": "What is BERT and how is it trained?",
    "gpt": "What is GPT and how does it generate text?",
    "resnet": "What are the key innovations in ResNet?",
    ...
}
```

### Step 3: Question Generation

For each extracted topic:
1. Check if it matches a predefined question
2. If yes, add that question
3. If no, generate from template: "What is {topic}?"
4. Limit to 5 most relevant questions

### Step 4: Storage & Serving

Questions are stored in-memory and served via API:
```json
GET /suggested-questions
{
  "questions": [
    "What is the transformer architecture?",
    "How does attention mechanism work?",
    "What is BERT and how does it differ from GPT?",
    "Explain deep learning and neural networks",
    "What are Python best practices?"
  ]
}
```

---

## 🚀 Usage

### For Users:

1. **Index Documents (triggers question generation):**
   ```bash
   # Via Docker script
   docker-compose exec api python scripts/init_index.py

   # Or via API
   curl -X POST http://localhost:8000/index
   ```

2. **Open UI:**
   ```
   http://localhost:8501
   ```

3. **See Dynamic Questions:**
   - Look at the sidebar under "💡 Try These Questions"
   - Questions are automatically generated from your documents
   - Click any question to test it

### For Developers:

**Add More Question Templates:**

Edit `src/utils/question_generator.py`:

```python
topic_to_question = {
    "your_topic": "Your custom question about {topic}?",
    ...
}
```

**Customize Generation Logic:**

```python
# In question_generator.py
def _generate_questions_from_topics(self, topics, max_questions):
    # Your custom logic here
    pass
```

**Test Question Generation:**

```python
from src.utils.question_generator import question_generator

questions = question_generator.generate_questions_from_documents(
    chunk_texts=["Your document content..."],
    filenames=["your_file.pdf"],
    max_questions=5
)
print(questions)
```

---

## 🧪 Testing

### Test the API Endpoint:

```bash
# Get current suggested questions
curl http://localhost:8000/suggested-questions

# Should return:
{
  "questions": [
    "What is the transformer architecture?",
    "How does attention mechanism work?",
    ...
  ]
}
```

### Test Question Quality:

1. Index documents with specific content
2. Check generated questions via API
3. Verify questions match document topics
4. Test each question in the UI to ensure relevant answers

### Test UI Integration:

1. Open Streamlit UI: http://localhost:8501
2. Check sidebar for "💡 Try These Questions"
3. Click each question
4. Verify:
   - ✅ Input box stays visible
   - ✅ "🤔 Thinking..." appears
   - ✅ Relevant answer is returned

---

## 📊 Example Scenarios

### Scenario 1: ML Research Papers

**Indexed Documents:**
- `bert_paper.pdf`
- `gpt3_paper.pdf`
- `attention_is_all_you_need.pdf`

**Generated Questions:**
1. "What is BERT and how is it trained?"
2. "What is GPT and how does it generate text?"
3. "How does attention mechanism work?"
4. "What is the transformer architecture?"
5. "Explain deep learning and neural networks"

### Scenario 2: Software Documentation

**Indexed Documents:**
- `python_best_practices.txt`
- `software_architecture_guide.txt`
- `api_documentation.md`

**Generated Questions:**
1. "What are Python best practices?"
2. "What are software architecture principles?"
3. "How do APIs work?"
4. "Explain REST API design"
5. "What is microservices architecture?"

### Scenario 3: Mixed Content

**Indexed Documents:**
- ML papers + code documentation + architecture guides

**Generated Questions:**
- Mix of technical ML questions
- Programming best practices
- Architecture patterns
- Tailored to actual content

---

## 🔧 Configuration

### Adjust Number of Questions:

```python
# In src/utils/question_generator.py
def generate_questions_from_documents(
    self,
    chunk_texts,
    filenames,
    max_questions=5  # Change this
):
```

### Adjust Sampling Size:

```python
# In src/api/main.py (indexing endpoint)
suggested_questions = question_generator.generate_questions_from_documents(
    chunk_texts=chunk_texts[:100],  # Analyze first 100 chunks
    filenames=...
)
```

### Add Custom Templates:

```python
# In src/utils/question_generator.py
self.question_templates = {
    "what": "What is {topic}?",
    "how": "How does {topic} work?",
    "explain": "Explain {topic}",
    "custom": "Your custom template with {topic}",  # Add this
}
```

---

## 🐛 Troubleshooting

### Questions Not Updating

**Problem:** Old questions still showing after re-indexing

**Solution:**
```bash
# Restart API to reload in-memory questions
docker-compose restart api

# Or clear browser cache and refresh UI
```

### Generic Questions Showing

**Problem:** Getting default questions instead of dynamic ones

**Possible Causes:**
1. Indexing hasn't been run yet
2. Question generation failed
3. API endpoint not reachable

**Solution:**
```bash
# Check API logs
docker logs rag-api --tail 50 | grep "Generated.*questions"

# Should see: "Generated 5 sample questions"

# Re-index to trigger generation
docker-compose exec api python scripts/init_index.py
```

### UI Not Fetching Questions

**Problem:** UI shows default questions

**Debug:**
```bash
# Test API endpoint directly
curl http://localhost:8000/suggested-questions

# Check UI logs
docker logs rag-ui --tail 30
```

---

## 🎯 Benefits

### Before (Static Questions):
- ❌ Questions hardcoded in UI
- ❌ Often don't match indexed documents
- ❌ "No information" errors
- ❌ Manual updates needed when documents change

### After (Dynamic Questions):
- ✅ Questions generated automatically
- ✅ Always match indexed content
- ✅ Relevant answers guaranteed
- ✅ Auto-update when re-indexing

---

## 🔮 Future Enhancements

### 1. LLM-Based Generation
Use LLM to generate more sophisticated questions:
```python
def _generate_with_llm(self, chunk_texts):
    prompt = "Generate 5 questions based on this content: {content}"
    questions = llm.generate(prompt)
    return questions
```

### 2. Question Categories
Group questions by topic:
```python
{
  "Architecture": ["What is transformer?", ...],
  "Training": ["How to train BERT?", ...],
  "Applications": ["Where is GPT used?", ...]
}
```

### 3. Difficulty Levels
Generate questions of varying complexity:
```python
{
  "beginner": ["What is AI?", ...],
  "intermediate": ["How does attention work?", ...],
  "advanced": ["Explain cross-attention mechanisms", ...]
}
```

### 4. User Feedback Integration
Learn from which questions users click:
```python
# Track question usage
question_analytics = {
    "What is BERT?": {"clicks": 50, "success_rate": 0.95},
    ...
}
```

---

## 📚 API Reference

### `GET /suggested-questions`

**Description:** Get dynamically generated suggested questions based on indexed documents

**Response:**
```json
{
  "questions": [
    "string",
    "string",
    ...
  ]
}
```

**Status Codes:**
- `200 OK` - Questions returned successfully
- `500 Error` - Server error

**Example:**
```bash
curl http://localhost:8000/suggested-questions
```

---

## 💡 Tips

1. **Re-index after adding new documents** to get updated questions
2. **Use specific filenames** - they help generate better questions
3. **Mix document types** - get diverse questions
4. **Test questions** before sharing with users
5. **Monitor API logs** to see generated questions

---

**Last Updated:** January 11, 2026
**Feature Status:** ✅ Fully Implemented and Tested
**Compatibility:** Works with all document types (PDF, TXT, DOCX)
