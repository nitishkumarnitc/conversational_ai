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
echo "🚀 Starting FastAPI server on http://localhost:$API_PORT"
echo "🎨 Starting Streamlit UI on http://localhost:$STREAMLIT_PORT"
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

# Load configuration from .env
source .env 2>/dev/null || true
API_HOST=${API_HOST:-0.0.0.0}
API_PORT=${API_PORT:-8000}
STREAMLIT_PORT=${STREAMLIT_PORT:-8501}

# Start API server in background
uvicorn src.api.main:app --host $API_HOST --port $API_PORT &
API_PID=$!

# Wait a bit for API to start
sleep 3

# Start Streamlit UI in background
streamlit run src/ui/streamlit_app.py --server.port $STREAMLIT_PORT --server.address 0.0.0.0 &
UI_PID=$!

echo "=================================================="
echo "  Services Running!"
echo "=================================================="
echo ""
echo "📡 API:          http://localhost:$API_PORT"
echo "📖 API Docs:     http://localhost:$API_PORT/docs"
echo "🎨 Streamlit UI: http://localhost:$STREAMLIT_PORT"
echo ""
echo "=================================================="

# Wait for both processes
wait
