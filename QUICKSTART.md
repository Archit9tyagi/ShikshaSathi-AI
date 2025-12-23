# 🚀 Quick Start Guide - ShikshaSathi-AI

## Get Started in 5 Minutes

### Step 1: Setup Environment
```bash
# Navigate to project directory
cd ShikshaSathi-AI

# Run setup script
chmod +x setup.sh
./setup.sh
```

### Step 2: Configure API Key (Optional but Recommended)
```bash
# Edit .env file
nano .env  # or use any text editor

# Add your Anthropic API key
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
```

> **Note**: Get your API key from https://console.anthropic.com/
> The system will work without it but with limited AI guidance features.

### Step 3: Start the Backend
```bash
cd backend
../venv/bin/python app.py
```

You should see:
```
INFO:werkzeug:WARNING: This is a development server.
 * Running on http://0.0.0.0:5000
```

### Step 4: Open the Frontend

**Option A - Simple (Double-click)**
- Open `frontend/index.html` directly in your browser

**Option B - HTTP Server (Recommended)**
```bash
# In a new terminal
cd frontend
python3 -m http.server 8000
```
Then visit: http://localhost:8000

## 🧪 Test the System

### Quick Verification
```bash
./verify.sh
```

### Manual API Test
```bash
# Check if backend is running
curl http://localhost:5000/health

# Test analysis (example)
curl -X POST http://localhost:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Student",
    "age": 16,
    "gender": "Female",
    "education_level": "Class 10",
    "location": "Mumbai",
    "family_income": "Low"
  }'
```

## 📱 Using the Interface

1. **Fill Student Details**
   - Provide basic information (name, age, education level)
   - Add socioeconomic details (income, location, caste)
   - Optional: Add specific challenges or needs

2. **Submit for Analysis**
   - Click "Find My Scholarships"
   - Wait for AI analysis (10-15 seconds)

3. **Review Results**
   - See dropout risk assessment
   - Browse matched scholarships
   - Read personalized guidance
   - Follow next steps

## 🔧 Troubleshooting

### Backend won't start
```bash
# Check if port 5000 is available
lsof -i :5000

# Use different port
export PORT=8080
cd backend && ../venv/bin/python app.py
```

### Frontend can't connect
- Ensure backend is running on port 5000
- Check CORS settings in .env
- Try using HTTP server instead of file:// protocol

### Vector database error
```bash
# Rebuild embeddings
cd backend
../venv/bin/python -c "from rag_engine import RAGEngine; RAGEngine().rebuild_embeddings()"
```

### Missing dependencies
```bash
# Reinstall all packages
./venv/bin/pip install -r requirements.txt --force-reinstall
```

## 💡 Tips

- **First Time**: System will create vector database on first run (takes 30-60 seconds)
- **API Key**: System works without Anthropic API key but with basic guidance
- **Data**: Edit `data/scholarships.csv` to add more scholarships
- **Logs**: Check terminal for detailed error messages

## 📚 Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Explore the API endpoints
- Customize the scholarship database
- Check out the code for understanding the AI logic

## 🆘 Need Help?

- Check logs in terminal where backend is running
- Run verification: `./verify.sh`
- Review [README.md](README.md) for detailed docs
- Open an issue on GitHub

---

**You're all set! Start helping students find scholarships! 🎓**
