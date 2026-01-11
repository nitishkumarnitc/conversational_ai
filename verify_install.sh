#!/bin/bash

echo "=== Python Environment Verification ==="
echo

# Check Python version
source .venv/bin/activate
PYTHON_VERSION=$(python --version 2>&1)
echo "✓ Python Version: $PYTHON_VERSION"

# Check if it's 3.11
if [[ $PYTHON_VERSION == *"3.11"* ]]; then
    echo "✓ Correct Python version (3.11)"
else
    echo "⚠ Warning: Not using Python 3.11"
fi

echo
echo "=== Testing Imports ==="

python -c "
import sys
test_imports = [
    ('fastapi', 'FastAPI'),
    ('streamlit', 'Streamlit'),
    ('langchain', 'LangChain'),
    ('langchain_ollama', 'LangChain Ollama'),
    ('sentence_transformers', 'Sentence Transformers'),
    ('faiss', 'FAISS'),
]

failed = 0
for module, name in test_imports:
    try:
        __import__(module)
        print(f'✓ {name}')
    except ImportError as e:
        print(f'✗ {name}: {e}')
        failed += 1

if failed == 0:
    print()
    print('✅ All critical packages imported successfully')
    sys.exit(0)
else:
    print()
    print(f'❌ {failed} imports failed')
    sys.exit(1)
" 2>&1 | grep -v "^2026"

IMPORT_RESULT=$?

if [ $IMPORT_RESULT -ne 0 ]; then
    echo
    echo "❌ Import verification failed"
    echo "Please run: ./setup_python311.sh"
    exit 1
fi

echo
echo "=== Running Tests ==="
pytest tests/ -q --tb=short

if [ $? -eq 0 ]; then
    echo
    echo "==================================="
    echo "✅ ALL VERIFICATION CHECKS PASSED"
    echo "==================================="
    echo
    echo "Your environment is ready!"
    echo "Start the application with: ./scripts/run_local.sh"
else
    echo
    echo "❌ Tests failed - please check the errors above"
    exit 1
fi
