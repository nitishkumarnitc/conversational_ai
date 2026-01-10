#!/bin/bash
# Local development script to run both API and UI

set -e

echo "================================"
echo "Starting RAG Chatbot (Local)"
echo "================================"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "📝 Please edit .env and add your API keys"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

# Check if documents are indexed
if [ ! -f "data/vector_db/faiss_index.index" ]; then
    echo "📚 No index found. Running indexing script..."
    python scripts/init_index.py
fi

echo ""
echo "================================"
echo "Starting services..."
echo "================================"
echo "API will be available at: http://localhost:8000"
echo "UI will be available at: http://localhost:8501"
echo "API Docs at: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services"
echo "================================"
echo ""

# Start API in background
echo "Starting API..."
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!

# Wait a bit for API to start
sleep 3

# Start Streamlit UI
echo "Starting UI..."
streamlit run src/ui/streamlit_app.py --server.port 8501 &
UI_PID=$!

# Wait for both processes
wait $API_PID $UI_PID
