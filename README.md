# AI Code Reviewer

An intelligent Python code review system that combines Retrieval-Augmented Generation (RAG) with static analysis tools to provide comprehensive, context-aware code quality feedback.

## 🌟 Key Features

- **RAG-Enhanced AI Reviews** - FAISS vector store with 96 best practice chunks for context-aware analysis
- **Multi-Tool Static Analysis** - Integrates 5 industry-standard tools (Pylint, Flake8, Bandit, Radon CC, Radon MI)
- **Custom Scoring Algorithm** - 100-point scoring system across 7 dimensions with letter grades (A-F)
- **Historical Tracking** - JSON-based persistence with improvement insights and trend analysis
- **Smart Input Validation** - Detects and rejects non-Python code, plain text, and validates up to 50k characters
- **Google Gemini Integration** - Powered by Gemini 2.5 Flash for real-time code reviews
- **Professional UI** - Bootstrap-based interface with score visualization, breakdowns, and copy functionality

## 🏗️ Architecture

### RAG Pipeline
- **Knowledge Base**: 6 curated best practice documents (PEP 8, Clean Code, Security Guidelines, etc.)
- **Vector Store**: FAISS index with 96 semantic chunks using sentence-transformers (all-MiniLM-L6-v2)
- **Retrieval**: Context-aware best practice retrieval for each code review

### Scoring System
7-component weighted algorithm:
- **Pylint** (15 points) - Code quality and PEP 8 compliance
- **Flake8** (10 points) - Style guide enforcement
- **Bandit** (10 points) - Security vulnerability detection
- **Complexity** (10 points) - Cyclomatic complexity analysis
- **Maintainability** (5 points) - Maintainability index
- **AI Quality** (30 points) - AI-assessed code quality
- **RAG Enhancement** (20 points) - Best practices adherence

### Historical Tracking
- Persistent JSON storage of all reviews
- Statistical analysis (average, best, worst scores)
- Improvement trend detection
- Achievement tracking (A-grade count, 90+ scores)
- Personalized insights generation

## 📁 Project Structure

```
ai-code-reviewer/
├── backend/
│   ├── main.py                  # FastAPI application with validation
│   ├── reviewer.py              # AI review logic with Gemini API
│   ├── static_analyzer.py       # 5 static analysis tools integration
│   ├── embeddings.py            # FAISS vector store management
│   ├── rag_retriever.py         # RAG retrieval with quality filtering
│   ├── scoring.py               # Custom 100-point scoring algorithm
│   ├── history.py               # Historical tracking and insights
│   ├── requirements.txt         # Python dependencies
│   ├── .env.example            # Environment variables template
│   ├── faiss_index.bin         # Pre-built FAISS vector store
│   └── chunk_metadata.pkl      # Vector store metadata
│
├── frontend/
│   ├── index.html              # Professional UI with score visualization
│   └── script.js               # Frontend logic with enhanced error handling
│
├── knowledge_base/             # Best practices for RAG
│   ├── pep8_style_guide.txt
│   ├── clean_code_python.txt
│   ├── google_python_style_guide.txt
│   ├── python_best_practices.txt
│   ├── python_security_guidelines.txt
│   └── README.txt
│
├── .gitignore                  # Protects sensitive files
└── README.md                   # This file
```

## � Quick Start

### Prerequisites
- Python 3.11+
- Google Gemini API key (free tier available)

### 1. Clone Repository

```bash
git clone https://github.com/Khushbu0405/ai-code-reviewer.git
cd ai-code-reviewer
```

### 2. Setup Backend

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure API key
copy .env.example .env  # On Windows
# cp .env.example .env  # On Linux/Mac

# Edit .env and add your Gemini API key
```

**.env Configuration:**
```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-api-key-here
```

### 3. Start Backend Server

```bash
python main.py
```

Server will run on: http://localhost:8000

### 4. Start Frontend

**Option A: Simple HTTP Server**
```bash
cd frontend
python -m http.server 8080
```

**Option B: Direct Open**
- Open `frontend/index.html` in your browser

Visit: http://localhost:8080/index.html

## 🔑 Get API Key

### Google Gemini (Recommended - Free Tier)
1. Visit: https://makersuite.google.com/app/apikey
2. Create a free API key
3. Add to `.env`: `GEMINI_API_KEY=your-key-here`

### OpenAI (Alternative)
1. Visit: https://platform.openai.com/api-keys
2. Create an API key (requires payment)
3. Add to `.env`: `OPENAI_API_KEY=sk-your-key-here`
4. Set: `AI_PROVIDER=openai`

## � Usage

1. **Start both servers** (backend on 8000, frontend on 8080)
2. **Paste Python code** in the textarea (up to 50k characters)
3. **Click "Review Code"**
4. **View comprehensive results:**
   - AI-generated review with RAG-enhanced context
   - Static analysis from 5 tools
   - Overall score (0-100) with letter grade
   - Score breakdown by component
   - Historical statistics and improvement insights
5. **Copy results** to clipboard with one click

## 🎯 Features Deep Dive

### Input Validation
- Minimum 3 characters, maximum 50,000 characters
- Detects and rejects plain text
- Identifies non-Python languages (JavaScript, Java, C++, etc.)
- Filters string/number literals
- Validates Python syntax

### Static Analysis Suite
- **Pylint**: Code quality, PEP 8 compliance, error detection
- **Flake8**: Style guide enforcement, complexity warnings
- **Bandit**: Security vulnerability scanning
- **Radon CC**: Cyclomatic complexity measurement
- **Radon MI**: Maintainability index calculation

### AI Review with RAG
- Retrieves top 5 relevant best practices per review
- Context-aware analysis using vector similarity search
- Filters low-quality chunks (incomplete sentences, READMEs)
- Provides source attribution for each best practice

### Score Visualization
- Large circular grade badge (A-F)
- Color-coded alerts (success, info, warning, danger)
- Horizontal progress bars for each component
- Encouraging messages based on score range

### Historical Insights
- Tracks last 100 reviews
- Calculates improvement trends
- Identifies most improved areas
- Detects achievements (90+ scores, A-grades)
- Shows score distribution

## 🌐 API Endpoints

### Main Endpoints
- `GET /` - API information and feature list
- `GET /health` - Health check
- `POST /review` - Submit code for comprehensive review
- `GET /history` - Retrieve review history (last 100)
- `GET /stats` - Get statistical analysis and insights

### Request Format
```json
{
  "code": "def greet(name):\n    print(f'Hello {name}')"
}
```

### Response Format
```json
{
  "review": "AI-generated review with RAG context...",
  "analysis": {
    "Pylint": "Rating: 8.5/10\n...",
    "Flake8": "No issues found",
    "Bandit": "No security issues",
    "Complexity": "Average: 1",
    "Maintainability": "Score: 100.0"
  },
  "rules": ["RULE 1: ...", "RULE 2: ..."],
  "score": 87,
  "grade": "B",
  "score_breakdown": {
    "pylint": 12,
    "flake8": 9,
    "bandit": 10,
    "complexity": 10,
    "maintainability": 5,
    "ai_quality": 26,
    "rag_enhancement": 15
  },
  "score_message": "Good job! Minor improvements can make it great.",
  "history_stats": {
    "total_reviews": 5,
    "average_score": 82.3,
    "best_score": 93,
    "improvement_trend": 8.5
  }
}
```

## 📦 Dependencies

### Backend
```
fastapi==0.104.1          # Modern web framework
uvicorn==0.24.0           # ASGI server
httpx==0.25.1             # Async HTTP client
pydantic==2.5.0           # Data validation
python-dotenv==1.0.0      # Environment variables
pylint==3.0.2             # Code quality analyzer
flake8==6.1.0             # Style guide enforcement
bandit==1.7.5             # Security scanner
radon==6.0.1              # Complexity analyzer
sentence-transformers     # Embedding models
faiss-cpu==1.7.4          # Vector similarity search
```

### Frontend
- Bootstrap 5.3.0 - UI framework
- Bootstrap Icons - Icon library
- Vanilla JavaScript - No framework dependencies

## 🧪 API Testing

### Interactive Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Manual Testing
```bash
curl -X POST http://localhost:8000/review \
  -H "Content-Type: application/json" \
  -d '{"code": "def test():\n    return True"}'
```

## 🎨 Customization

### Adjust Scoring Weights
Edit `backend/scoring.py`:
```python
def calculate_code_score(...):
    # Modify point allocations
    scores['pylint'] = _score_pylint(analysis.get('Pylint', ''), max_points=15)
    scores['flake8'] = _score_flake8(analysis.get('Flake8', ''), max_points=10)
    # ...
```

### Add New Best Practices
1. Add `.txt` file to `knowledge_base/`
2. Rebuild vector store:
```bash
cd backend
python embeddings.py
```

### Customize UI Theme
Edit `frontend/index.html` - Bootstrap classes or add custom CSS

## 🐛 Troubleshooting

**Backend Issues:**
- Port 8000 in use: Change port in `main.py` (uvicorn.run)
- Import errors: Reinstall dependencies (`pip install -r requirements.txt`)
- API key errors: Verify `.env` file and key format

**Frontend Issues:**
- Can't connect to backend: Check backend is running on port 8000
- CORS errors: Verify CORS middleware in `main.py`
- Validation errors: Check code length (3-50k characters)

**FAISS Issues:**
- Missing vector store: Run `python embeddings.py` to rebuild
- Import errors: Install `faiss-cpu` (`pip install faiss-cpu`)

## 📈 Project Stats

- **Total Lines**: 4,964+
- **Backend Files**: 7 Python modules
- **Frontend Files**: 2 files (HTML + JS)
- **Knowledge Base**: 6 documents
- **Vector Store**: 96 semantic chunks
- **Scoring Components**: 7 weighted dimensions
- **Static Analysis Tools**: 5 integrated

## 🎓 Educational Value

This project demonstrates:
- **RAG Architecture**: Vector stores, embeddings, semantic search
- **FastAPI**: Modern Python web framework with async support
- **Static Analysis**: Integration of multiple code quality tools
- **Algorithm Design**: Custom weighted scoring system
- **Data Persistence**: JSON-based historical tracking
- **Input Validation**: Language detection and syntax checking
- **UI/UX Design**: Score visualization and user feedback
- **API Design**: RESTful endpoints with proper error handling

## 🚀 Future Enhancements

- [ ] Support for multiple programming languages (JavaScript, Java)
- [ ] Docker containerization for easy deployment
- [ ] CI/CD pipeline with automated testing
- [ ] Experiments comparing RAG vs non-RAG accuracy
- [ ] Real-time collaboration features
- [ ] Integration with GitHub/GitLab
- [ ] VS Code extension

## 📄 License

Educational project for learning RAG architecture and AI integration.

## 🤝 Contributing

Contributions welcome! Areas for improvement:
- Add more AI providers (Claude, etc.)
- Enhance RAG retrieval quality
- Improve scoring algorithm
- Add unit tests
- Support more languages
- Optimize performance

## 👤 Author

**Khushbu**
- GitHub: [@Khushbu0405](https://github.com/Khushbu0405)
- Project: [ai-code-reviewer](https://github.com/Khushbu0405/ai-code-reviewer)

---

**Built with FastAPI, FAISS, Google Gemini, and Bootstrap 5**
