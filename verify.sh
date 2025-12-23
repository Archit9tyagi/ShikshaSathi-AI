#!/bin/bash

# ShikshaSathi-AI Verification Script
# Tests the basic functionality of the system

echo "🧪 ShikshaSathi-AI Verification"
echo "==============================="
echo ""

# Check virtual environment
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Run ./setup.sh first"
    exit 1
fi
echo "✓ Virtual environment exists"

# Check .env file
if [ ! -f ".env" ]; then
    echo "❌ .env file not found"
    exit 1
fi
echo "✓ .env file exists"

# Check scholarship data
if [ ! -f "data/scholarships.csv" ]; then
    echo "❌ Scholarship data not found"
    exit 1
fi
echo "✓ Scholarship data exists"

# Count scholarships
SCHOLARSHIP_COUNT=$(wc -l < data/scholarships.csv)
echo "✓ Found $((SCHOLARSHIP_COUNT - 1)) scholarships in database"

# Check Python modules
echo ""
echo "Checking Python modules..."
./venv/bin/python -c "
import sys
sys.path.insert(0, 'backend')

modules = [
    'flask',
    'flask_cors',
    'anthropic',
    'langchain',
    'chromadb',
    'sentence_transformers',
    'pandas',
    'pydantic',
    'dotenv'
]

failed = []
for module in modules:
    try:
        __import__(module.replace('_', '-'))
        print(f'✓ {module}')
    except ImportError:
        print(f'❌ {module} - not installed')
        failed.append(module)

if failed:
    print(f'\n❌ Missing modules: {failed}')
    print('Run: ./venv/bin/pip install -r requirements.txt')
    sys.exit(1)
else:
    print('\n✅ All required modules installed')
"

if [ $? -ne 0 ]; then
    exit 1
fi

# Check backend files
echo ""
echo "Checking backend files..."
BACKEND_FILES=("app.py" "life_stage_analyzer.py" "rag_engine.py" "schemas.py" "config.py")
for file in "${BACKEND_FILES[@]}"; do
    if [ -f "backend/$file" ]; then
        echo "✓ backend/$file"
    else
        echo "❌ backend/$file not found"
        exit 1
    fi
done

# Check frontend
if [ -f "frontend/index.html" ]; then
    echo "✓ frontend/index.html"
else
    echo "❌ frontend/index.html not found"
    exit 1
fi

# Test imports
echo ""
echo "Testing module imports..."
./venv/bin/python -c "
import sys
sys.path.insert(0, 'backend')

try:
    from life_stage_analyzer import LifeStageAnalyzer
    from rag_engine import RAGEngine
    from schemas import StudentInput, GuidanceResponse
    from config import Config
    print('✓ All backend modules import successfully')
except Exception as e:
    print(f'❌ Import error: {e}')
    sys.exit(1)
"

if [ $? -ne 0 ]; then
    exit 1
fi

# Test basic functionality
echo ""
echo "Testing basic functionality..."
./venv/bin/python -c "
import sys
sys.path.insert(0, 'backend')

from life_stage_analyzer import LifeStageAnalyzer
from schemas import StudentInput

# Create test student
test_student = StudentInput(
    name='Test Student',
    age=16,
    gender='Female',
    education_level='Class 10',
    location='Test Location',
    family_income='Low',
    caste='General',
    disability_status='No',
    academic_performance='Good'
)

# Test life stage analyzer
analyzer = LifeStageAnalyzer()
result = analyzer.analyze(test_student)

print(f'✓ Life stage identified: {result[\"stage\"]}')
print(f'✓ Dropout risk assessed: {result[\"dropout_risk\"]}')
print(f'✓ Found {len(result[\"risk_factors\"])} risk factors')
print(f'✓ Generated {len(result[\"next_steps\"])} next steps')
"

if [ $? -ne 0 ]; then
    echo "❌ Functionality test failed"
    exit 1
fi

echo ""
echo "==============================="
echo "✅ All Verifications Passed!"
echo ""
echo "System is ready to use. To start:"
echo "1. Start backend: cd backend && ../venv/bin/python app.py"
echo "2. Open frontend/index.html in your browser"
echo ""
echo "For API testing, backend will run on: http://localhost:5000"
