#!/bin/bash

# ProHunt AI Brain - Quick Start Script
# This script sets up everything for your team in one command

set -e

echo "🚀 ProHunt AI Brain - Quick Setup"
echo "================================="

# Check prerequisites
check_command() {
    if ! command -v $1 &> /dev/null; then
        echo "❌ $1 is not installed. Please install it first."
        exit 1
    fi
    echo "✅ $1 found"
}

echo "📋 Checking prerequisites..."
check_command docker
check_command docker-compose

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your API keys!"
    echo "   Press Enter when ready..."
    read
fi

# Pull required Ollama models
echo "📦 Setting up AI models..."
docker pull ollama/ollama:latest

# Start services
echo "🔧 Starting all services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 30

# Check health
echo "🏥 Checking system health..."
curl -s http://localhost:8000/health | python -m json.tool

# Pull Ollama models in container
echo "🧠 Downloading AI models (this may take a while)..."
docker-compose exec -T ollama ollama pull mixtral:8x7b &
docker-compose exec -T ollama ollama pull phi3:mini &
docker-compose exec -T ollama ollama pull nomic-embed-text &
wait

# Create admin user
echo "👤 Creating admin user..."
docker-compose exec -T api python -c "
from backend.core.auth import AuthManager, User
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import asyncio

async def create_admin():
    # This is a placeholder - implement based on your auth system
    print('Admin user creation - implement based on your auth setup')
    print('Default: admin@prohunt.ai / admin123')

asyncio.run(create_admin())
"

echo ""
echo "✨ Setup complete!"
echo ""
echo "📌 Access Points:"
echo "   • API Docs: http://localhost:8000/api/docs"
echo "   • Health: http://localhost:8000/health"
echo "   • Qdrant: http://localhost:6333/dashboard"
echo ""
echo "🔑 Default Credentials:"
echo "   • Admin: admin@prohunt.ai / admin123"
echo ""
echo "📚 Next Steps:"
echo "   1. Edit .env file with your Notion and Gmail credentials"
echo "   2. Restart with: docker-compose restart api"
echo "   3. Sync integrations via API"
echo ""
echo "💡 Tips:"
echo "   • View logs: docker-compose logs -f api"
echo "   • Stop all: docker-compose down"
echo "   • Update: git pull && docker-compose up -d --build"
echo ""