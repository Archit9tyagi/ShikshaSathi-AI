#!/bin/bash

# ShikshaSathi-AI Setup Script
# This script sets up the complete project environment

echo "🎓 ShikshaSathi-AI Setup"
echo "========================"
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version

if [ $? -ne 0 ]; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✓ Python found"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi
echo ""

# Activate virtual environment and install dependencies
echo "Installing dependencies..."
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    exit 1
fi

echo "✓ Dependencies installed"
echo ""

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "✓ .env file created"
    echo "⚠️  Please edit .env file and add your ANTHROPIC_API_KEY"
else
    echo "✓ .env file already exists"
fi
echo ""

# Create necessary directories
echo "Creating data directories..."
mkdir -p data/raw_sources
mkdir -p embeddings/vector_store
echo "✓ Directories created"
echo ""

# Initialize vector database
echo "Initializing vector database..."
./venv/bin/python -c "
import sys
sys.path.insert(0, 'backend')
try:
    from rag_engine import RAGEngine
    engine = RAGEngine()
    print('✓ Vector database initialized')
except Exception as e:
    print(f'⚠️  Vector database will be created on first run: {e}')
"
echo ""

echo "========================"
echo "✅ Setup Complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your ANTHROPIC_API_KEY (optional but recommended)"
echo "2. Start the backend: cd backend && ../venv/bin/python app.py"
echo "3. Open frontend/index.html in your browser"
echo ""
echo "For detailed instructions, see README.md"
