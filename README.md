# AI Code Reviewer

A Level-1 AI-powered code review application built with FastAPI and vanilla JavaScript.

## 🚀 Features

- **AI-Powered Reviews** - Get instant feedback using OpenAI or Google Gemini
- **Bug Detection** - Identify potential bugs and errors
- **Code Improvements** - Suggestions for better code quality
- **Security Analysis** - Find security vulnerabilities
- **Fixed Code** - Get corrected versions of your code
- **Clean UI** - Modern, responsive interface with Bootstrap 5

## 📁 Project Structure

```
ai-code-reviewer/
├── backend/                 # FastAPI backend server
│   ├── main.py             # FastAPI app with routes
│   ├── reviewer.py         # AI integration logic
│   ├── requirements.txt    # Python dependencies
│   ├── .env.example        # Environment variables template
│   ├── test_api.py         # API testing script
│   └── SETUP.md            # Detailed setup instructions
│
├── frontend/               # HTML/JavaScript frontend
│   ├── index.html          # Main web interface
│   ├── script.js           # Frontend logic and API calls
│   └── README.md           # Frontend documentation
│
└── README.md               # This file
```

## 🛠️ Quick Start

### 1. Setup Backend

```powershell
cd backend

# Install dependencies
pip install -r requirements.txt

# Configure API key (choose OpenAI or Gemini)
copy .env.example .env
# Edit .env and add your API key

# Run the server
python main.py
```

The backend will be available at: http://localhost:8000

### 2. Open Frontend

**Option A: Direct Open**
- Simply open `frontend/index.html` in your browser

**Option B: Python Server**
```powershell
cd frontend
python -m http.server 8080
```
Visit: http://localhost:8080

**Option C: VS Code Live Server**
- Right-click `index.html` → "Open with Live Server"

## 🔑 API Configuration

### Get API Keys

**Google Gemini (Recommended for Free Tier):**
1. Visit: https://makersuite.google.com/app/apikey
2. Create a free API key
3. Add to `.env`: `GEMINI_API_KEY=your-key-here`
4. Set: `AI_PROVIDER=gemini`

**OpenAI:**
1. Visit: https://platform.openai.com/api-keys
2. Create an API key (requires payment)
3. Add to `.env`: `OPENAI_API_KEY=sk-your-key-here`
4. Set: `AI_PROVIDER=openai`

## 📝 Usage

1. **Start the backend** server (port 8000)
2. **Open the frontend** in your browser
3. **Paste Python code** in the textarea
4. **Click "Review Code"** or press Ctrl/Cmd + Enter
5. **View AI feedback** with bugs, improvements, and fixed code

## 🧪 Testing

Test the backend API:

```powershell
cd backend
python test_api.py
```

Or use the interactive API docs:
- http://localhost:8000/docs (Swagger UI)
- http://localhost:8000/redoc (ReDoc)

## 🌐 API Endpoints

- `GET /` - API information
- `GET /health` - Health check
- `POST /review` - Submit code for review
  ```json
  {
    "code": "def example():\n    return True"
  }
  ```

## 🎨 Features

### Backend
- ✅ FastAPI with async support
- ✅ Dual AI provider support (OpenAI/Gemini)
- ✅ CORS enabled for frontend
- ✅ Request validation with Pydantic
- ✅ Comprehensive error handling
- ✅ Logging and monitoring
- ✅ Type hints throughout

### Frontend
- ✅ Responsive Bootstrap 5 design
- ✅ Real-time loading animations
- ✅ Error handling and validation
- ✅ Copy to clipboard functionality
- ✅ Keyboard shortcuts (Ctrl+Enter)
- ✅ Markdown formatting support
- ✅ Mobile-friendly interface

## 🔧 Configuration

### Backend Environment Variables (.env)

```env
AI_PROVIDER=gemini          # or "openai"
GEMINI_API_KEY=your-key
OPENAI_API_KEY=your-key
```

### Frontend Configuration (script.js)

```javascript
const API_BASE_URL = 'http://localhost:8000';
```

## 📦 Dependencies

### Backend
- fastapi - Web framework
- uvicorn - ASGI server
- pydantic - Data validation
- httpx - Async HTTP client
- python-dotenv - Environment variables

### Frontend
- Bootstrap 5 - UI framework
- Bootstrap Icons - Icon library
- Vanilla JavaScript (no frameworks needed)

## 🐛 Troubleshooting

**Backend won't start:**
- Install dependencies: `pip install -r requirements.txt`
- Check port 8000 is not in use

**Frontend can't connect:**
- Verify backend is running on port 8000
- Check CORS settings in `main.py`
- Look for errors in browser console (F12)

**API key errors:**
- Verify `.env` file exists in `backend/` folder
- Check API key format is correct
- Ensure AI_PROVIDER matches your key (openai/gemini)

**No AI review (placeholder response):**
- You need to configure a real API key
- The app works without keys but returns demo text

## 📚 Documentation

- **Backend Setup**: See `backend/SETUP.md`
- **Frontend Guide**: See `frontend/README.md`
- **API Docs**: Visit http://localhost:8000/docs after starting server

## 🎯 Next Steps

1. ✅ Install dependencies and configure API keys
2. ✅ Start the backend server
3. ✅ Open the frontend and test
4. 📈 Customize prompts in `reviewer.py`
5. 🎨 Modify UI styling in `index.html`
6. 🚀 Deploy to production (optional)

## 📄 License

This is a Level-1 educational project for learning FastAPI and AI integration.

## 🤝 Contributing

Feel free to enhance this project:
- Add more AI providers
- Improve prompt engineering
- Enhance UI/UX
- Add code highlighting
- Support more languages

---

**Built with FastAPI, Bootstrap 5, and AI**
