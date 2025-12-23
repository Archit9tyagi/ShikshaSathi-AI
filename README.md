# ShikshaSathi-AI 🎓

**Your Intelligent Education Support Companion**

ShikshaSathi-AI is an AI-powered platform designed to help Indian students access scholarships and educational opportunities while identifying and addressing dropout risks. The system uses advanced AI reasoning, life-stage analysis, and retrieval-augmented generation (RAG) to provide personalized guidance.

## 🌟 Features

- **Life Stage Analysis**: Automatically identifies student's current educational stage and context
- **Dropout Risk Assessment**: Evaluates multiple risk factors including financial, academic, social, and geographical challenges
- **Intelligent Scholarship Matching**: Uses vector embeddings to find the most relevant scholarships
- **AI-Powered Guidance**: Leverages Claude AI to provide empathetic, personalized advice
- **Comprehensive Database**: Includes 30+ major Indian scholarships covering central and state schemes
- **Multi-platform Ready**: Foundation for WhatsApp integration and other messaging platforms

## 📁 Project Structure

```
ShikshaSathi-AI/
├── backend/
│   ├── app.py                    # Main API server
│   ├── life_stage_analyzer.py    # Student analysis & risk assessment
│   ├── rag_engine.py             # RAG system for scholarship retrieval
│   ├── schemas.py                # Data validation schemas
│   └── config.py                 # Configuration management
├── frontend/
│   └── index.html                # User interface
├── data/
│   ├── scholarships.csv          # Scholarship database
│   └── raw_sources/              # Original data sources
├── embeddings/
│   └── vector_store/             # Vector database (auto-generated)
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment template
├── .gitignore                    # Git ignore rules
└── README.md                     # This file
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Anthropic API key (optional, for AI guidance)

### Installation

1. **Clone or navigate to the project directory**
   ```bash
   cd ShikshaSathi-AI
   ```

2. **Create and activate virtual environment**
   ```bash
   # Create virtual environment
   python3 -m venv venv
   
   # Activate on Linux/Mac
   source venv/bin/activate
   
   # Activate on Windows
   venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   # Copy the example file
   cp .env.example .env
   
   # Edit .env and add your Anthropic API key (optional but recommended)
   nano .env  # or use any text editor
   ```

5. **Initialize the vector database**
   ```bash
   cd backend
   python3 -c "from rag_engine import RAGEngine; RAGEngine().rebuild_embeddings()"
   cd ..
   ```

### Running the Application

1. **Start the backend server**
   ```bash
   cd backend
   python3 app.py
   ```
   
   The backend will start on `http://localhost:5000`

2. **Open the frontend**
   
   Open `frontend/index.html` in your web browser, or serve it using a simple HTTP server:
   
   ```bash
   cd frontend
   python3 -m http.server 8000
   ```
   
   Then visit `http://localhost:8000` in your browser

## 🔑 Configuration

### Environment Variables

Edit `.env` file to configure:

- **ANTHROPIC_API_KEY**: Your Anthropic API key for AI-powered guidance
- **PORT**: Backend server port (default: 5000)
- **DEBUG**: Enable debug mode (True/False)
- **TOP_K_SCHOLARSHIPS**: Number of scholarships to retrieve (default: 5)

See `.env.example` for all available options.

## 📊 API Endpoints

### Health Check
```http
GET /health
```
Returns server status

### Analyze Student
```http
POST /api/analyze
Content-Type: application/json

{
  "name": "Priya Sharma",
  "age": 16,
  "gender": "Female",
  "education_level": "Class 10",
  "location": "Rural Uttar Pradesh",
  "family_income": "Below Poverty Line",
  "caste": "SC",
  "disability_status": "No",
  "academic_performance": "Average"
}
```

### Search Scholarships
```http
POST /api/scholarships/search
Content-Type: application/json

{
  "query": "undergraduate engineering scholarships",
  "filters": {
    "education_level": "Undergraduate"
  }
}
```

### Rebuild Embeddings (Admin)
```http
POST /api/embeddings/rebuild
```

## 🎯 How It Works

1. **Student Input**: User provides their educational and socioeconomic profile
2. **Life Stage Analysis**: System identifies current life stage and assesses dropout risk
3. **Scholarship Retrieval**: RAG engine finds matching scholarships using vector similarity
4. **AI Guidance**: Claude generates personalized, empathetic advice
5. **Actionable Output**: Student receives scholarships, next steps, and support resources

## 🛠️ Technology Stack

- **Backend**: Flask, Python
- **AI & NLP**: Anthropic Claude, LangChain
- **Vector Database**: ChromaDB
- **Embeddings**: Sentence Transformers (HuggingFace)
- **Data Processing**: Pandas, NumPy
- **Validation**: Pydantic
- **Frontend**: HTML, CSS, JavaScript

## 📈 Future Enhancements

- [ ] WhatsApp bot integration
- [ ] Multi-language support (Hindi, regional languages)
- [ ] Document upload and verification
- [ ] Deadline notifications and reminders
- [ ] Application tracking dashboard
- [ ] Mobile app development
- [ ] Integration with NSP (National Scholarship Portal)
- [ ] Community forum for peer support

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 Adding New Scholarships

To add new scholarships to the database:

1. Edit `data/scholarships.csv`
2. Add a new row with all required fields
3. Rebuild the vector database:
   ```bash
   curl -X POST http://localhost:5000/api/embeddings/rebuild
   ```

## 🐛 Troubleshooting

### Vector Store Not Found
```bash
# Rebuild the vector database
cd backend
python3 -c "from rag_engine import RAGEngine; RAGEngine().rebuild_embeddings()"
```

### API Key Issues
- Ensure your `.env` file has the correct `ANTHROPIC_API_KEY`
- The system will work without it but with limited AI guidance

### Port Already in Use
```bash
# Change PORT in .env file
PORT=8000
```

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Anthropic for Claude AI
- Indian Government scholarship schemes
- HuggingFace for embedding models
- Open source community

## 📧 Contact

For questions, suggestions, or support, please open an issue on GitHub.

---

**Built with ❤️ to empower every student's education journey**
