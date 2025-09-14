# 🧠 ProHunt AI Brain

An intelligent knowledge management system that syncs with Notion to create a powerful AI assistant for your business. Built with FastAPI, React, and cutting-edge NLP technologies.

## ✨ Features

- **🔄 Live Notion Sync**: Pulls ALL data from your Notion workspace in real-time
- **🤖 Intelligent Responses**: ChatGPT-style Markdown formatting with contextual understanding
- **🔍 Smart Search**: Fuzzy matching and semantic search across all documents
- **👥 Team Support**: Multi-user system with personalized responses
- **⚡ Real-time Updates**: 5-minute auto-refresh for always-fresh data
- **🌐 Internet Fallback**: Searches the web when Notion doesn't have the answer

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Node.js 14+
- Notion API Key

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/Anik2901/prohunt-ai-brain.git
cd prohunt-ai-brain
```

2. **Install Python dependencies**
```bash
pip install -r requirements.txt
```

3. **Install Frontend dependencies**
```bash
cd frontend
npm install
cd ..
```

4. **Set up your Environment Variables**

Copy the example environment file and add your API keys:
```bash
cp .env.example .env
```

Then edit `.env` and add your Notion API key:
```
NOTION_API_KEY=your-notion-api-key-here
# OPENAI_API_KEY=your-openai-key-here  # Optional
```

### Running the Application

1. **Start the Backend API**
```bash
python local_startup.py api
```
The API will be available at http://localhost:8000

2. **Start the Frontend (in a new terminal)**
```bash
cd frontend
npm run dev
```
The frontend will be available at http://localhost:5175

## 📁 Project Structure

```
prohunt-ai-brain/
├── backend/
│   ├── local_startup.py           # Main local API server
│   ├── intelligent_notion_agent.py # Notion data fetcher
│   ├── production_engine.py       # Production API with ChromaDB
│   └── notion_integration.py      # Advanced Notion integration
├── frontend/
│   ├── src/
│   │   ├── App.tsx               # Main React application
│   │   └── index.css             # Tailwind CSS styles
│   ├── package.json              # Node dependencies
│   └── tailwind.config.js       # Tailwind configuration
├── docs/
│   └── CODE_DOCUMENTATION.md    # Complete code documentation
├── requirements.txt              # Python dependencies
├── .gitignore                   # Git ignore file
└── README.md                    # This file
```

## 🎯 Usage

### Web Interface

1. Open http://localhost:5175
2. Enter your email (e.g., `anike@prohunt.ai`)
3. Start chatting with your Notion data!

### Example Queries

- **"What's in my notion?"** - Get an overview of all your content
- **"Read the business plan"** - View full document content
- **"Show me the product pitch"** - Access specific documents
- **"Search for MVP"** - Search across all documents

### API Endpoints

```bash
# Get service info
GET http://localhost:8000/

# Chat with the AI
POST http://localhost:8000/chat
{
  "identifier": "your-email@example.com",
  "message": "Your question here"
}

# Get team activity
GET http://localhost:8000/team/activity
```

## 🛠️ Configuration

### Team Members

Edit `local_startup.py` to configure team members:

```python
team_members = {
    "email@example.com": {
        "name": "Team Member",
        "role": "role_name",
        "api_key": "unique_key",
        "color": "🔵"
    }
}
```

### Notion Integration

The system automatically syncs with your Notion workspace every 5 minutes. It fetches:
- All pages with their content
- All databases with entries
- All block types (text, code, images, etc.)

## 🔧 Advanced Features

### Vector Search (Production)

The production engine uses ChromaDB for semantic search:

```bash
python production_engine.py
```

Features:
- Embeddings with Sentence Transformers
- Semantic similarity search
- Persistent vector storage

### Fuzzy Matching

The system handles typos intelligently:
- Searches for similar document names
- Shows confidence scores
- Suggests alternatives

## 📚 Documentation

For detailed code documentation, see [CODE_DOCUMENTATION.md](docs/CODE_DOCUMENTATION.md)

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is proprietary software for ProHunt AI.

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Frontend powered by [React](https://reactjs.org/) and [Tailwind CSS](https://tailwindcss.com/)
- Notion integration via [notion-client](https://github.com/ramnes/notion-sdk-py)
- Search powered by [RapidFuzz](https://github.com/maxbachmann/RapidFuzz) and [DuckDuckGo](https://duckduckgo.com/)

## 📞 Support

For support, email anike@prohunt.ai

---

**Built with ❤️ by ProHunt AI Team**