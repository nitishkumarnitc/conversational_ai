#!/bin/bash
set -e

echo "╔══════════════════════════════════════════════════════════════════╗"
echo "║           RAG Chatbot - Quick Start Script                      ║"
echo "╚══════════════════════════════════════════════════════════════════╝"
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if .env exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠️  .env file not found. Creating from template...${NC}"
    cp .env.example .env
    echo -e "${RED}❌ Please edit .env and add your ANTHROPIC_API_KEY${NC}"
    echo ""
    echo "Get your API key from: https://console.anthropic.com/"
    echo ""
    echo "Then run this script again."
    exit 1
fi

# Check if API key is set
if ! grep -q "ANTHROPIC_API_KEY=sk-ant-" .env; then
    echo -e "${RED}❌ ANTHROPIC_API_KEY not set in .env file${NC}"
    echo ""
    echo "Please edit .env and add your API key:"
    echo "  ANTHROPIC_API_KEY=sk-ant-your-key-here"
    echo ""
    echo "Get your API key from: https://console.anthropic.com/"
    exit 1
fi

echo -e "${GREEN}✅ .env file found with API key${NC}"
echo ""

# Ask user which mode they want
echo "How would you like to run the application?"
echo ""
echo "1. Docker (recommended - no local setup needed)"
echo "2. Local (requires Python 3.11+)"
echo ""
read -p "Enter choice [1 or 2]: " choice

if [ "$choice" == "1" ]; then
    echo ""
    echo "🐳 Starting with Docker..."
    echo ""

    # Check if Docker is running
    if ! docker info > /dev/null 2>&1; then
        echo -e "${RED}❌ Docker is not running. Please start Docker Desktop.${NC}"
        exit 1
    fi

    echo -e "${GREEN}✅ Docker is running${NC}"
    echo ""

    # Build and start
    echo "Building Docker images (this may take a few minutes)..."
    docker-compose build --no-cache

    echo ""
    echo "Starting containers..."
    docker-compose up -d

    echo ""
    echo -e "${GREEN}✅ Services started successfully!${NC}"
    echo ""
    echo "📊 Access the application:"
    echo "  • Web UI:  http://localhost:8501"
    echo "  • API:     http://localhost:8000"
    echo "  • Docs:    http://localhost:8000/docs"
    echo ""
    echo "📝 View logs:"
    echo "  docker-compose logs -f"
    echo ""
    echo "🛑 Stop services:"
    echo "  docker-compose down"

elif [ "$choice" == "2" ]; then
    echo ""
    echo "💻 Starting locally..."
    echo ""

    # Check Python version
    python_version=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
    if (( $(echo "$python_version < 3.11" | bc -l) )); then
        echo -e "${RED}❌ Python 3.11+ required (found: $python_version)${NC}"
        exit 1
    fi

    echo -e "${GREEN}✅ Python $python_version${NC}"
    echo ""

    # Create virtual environment if it doesn't exist
    if [ ! -d ".venv" ]; then
        echo "Creating virtual environment..."
        python3 -m venv .venv
    fi

    echo "Activating virtual environment..."
    source .venv/bin/activate

    echo "Installing dependencies..."
    pip install -q --upgrade pip
    pip install -q -r requirements.txt

    echo ""
    echo -e "${GREEN}✅ Dependencies installed${NC}"
    echo ""

    # Check if vector DB exists
    if [ ! -f "data/vector_db/faiss_index.index" ]; then
        echo "📚 No vector database found. Indexing documents..."
        echo ""
        python scripts/init_index.py
        echo ""
    else
        echo -e "${GREEN}✅ Vector database found${NC}"
        echo ""
    fi

    # Start services
    echo "🚀 Starting services..."
    echo ""
    echo "Starting API server..."
    uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload > logs/api.log 2>&1 &
    API_PID=$!

    echo "Waiting for API to start..."
    sleep 3

    echo "Starting Streamlit UI..."
    streamlit run src/ui/streamlit_app.py --server.port 8501 > logs/ui.log 2>&1 &
    UI_PID=$!

    echo ""
    echo -e "${GREEN}✅ Services started successfully!${NC}"
    echo ""
    echo "📊 Access the application:"
    echo "  • Web UI:  http://localhost:8501"
    echo "  • API:     http://localhost:8000"
    echo "  • Docs:    http://localhost:8000/docs"
    echo ""
    echo "📝 View logs:"
    echo "  • API:  tail -f logs/api.log"
    echo "  • UI:   tail -f logs/ui.log"
    echo ""
    echo "🛑 Stop services:"
    echo "  kill $API_PID $UI_PID"
    echo ""
    echo "Process IDs saved:"
    echo "  API: $API_PID"
    echo "  UI:  $UI_PID"

else
    echo -e "${RED}Invalid choice. Please enter 1 or 2.${NC}"
    exit 1
fi

echo ""
echo "════════════════════════════════════════════════════════════════════"
echo ""
