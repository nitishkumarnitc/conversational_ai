#!/bin/bash

# Script to run both API and Streamlit UI
# This makes it easy to start the entire application

echo "=================================================="
echo "  Starting RAG Chatbot Application"
echo "=================================================="

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Creating virtual environment..."
    python3 -m venv .venv
    source .venv/bin/activate
    echo "Installing dependencies..."
    pip install -r requirements.txt
else
    source .venv/bin/activate
fi

echo ""
echo "✅ Virtual environment activated"
echo ""

# Check if documents are indexed
if [ ! -f "data/vector_db/faiss_index.index" ]; then
    echo "⚠️  No vector database found. Indexing documents..."
    python scripts/init_index.py
    echo ""
fi

echo "=================================================="
echo "  Starting Services"
echo "=================================================="
echo ""
echo "🚀 Starting FastAPI server on http://localhost:8000"
echo "🎨 Starting Streamlit UI on http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop both services"
echo ""

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "Shutting down services..."
    kill $API_PID $UI_PID 2>/dev/null
    exit 0
}

trap cleanup INT TERM

# Start API server in background
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 &
API_PID=$!

# Wait a bit for API to start
sleep 3

# Start Streamlit UI in background
streamlit run src/ui/streamlit_app.py --server.port 8501 --server.address 0.0.0.0 &
UI_PID=$!

echo "=================================================="
echo "  Services Running!"
echo "=================================================="
echo ""
echo "📡 API:          http://localhost:8000"
echo "📖 API Docs:     http://localhost:8000/docs"
echo "🎨 Streamlit UI: http://localhost:8501"
echo ""
echo "=================================================="

# Wait for both processes
wait
