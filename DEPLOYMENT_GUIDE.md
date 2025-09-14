# 🚀 ProHunt AI Brain - Deployment & Usage Guide

## Table of Contents
1. [Quick Start for Team](#quick-start-for-team)
2. [Deployment Options](#deployment-options)
3. [Setup Instructions](#setup-instructions)
4. [Team Usage Guide](#team-usage-guide)
5. [Production Deployment](#production-deployment)
6. [Monitoring & Maintenance](#monitoring--maintenance)

---

## 🎯 Quick Start for Team

### Option 1: Local Development (Fastest for Testing)
```bash
# 1. Clone the repository
git clone https://github.com/prohunt/ai-brain.git
cd prohunt-brain

# 2. Copy environment file
cp .env.example .env
# Edit .env with your credentials

# 3. Start with Docker Compose
docker-compose up -d

# 4. Access the system
# API: http://localhost:8000/api/docs
# Health: http://localhost:8000/health
```

### Option 2: Shared Team Server (Recommended)
Deploy on a shared server that all team members can access:

```bash
# On your team server (e.g., AWS EC2, DigitalOcean)
ssh team@your-server.com

# Deploy with Docker Compose
docker-compose -f docker-compose.yml up -d

# Your team can now access:
# https://ai.prohunt.internal/api/docs
```

---

## 📦 Deployment Options

### **1. Docker Compose (Best for Small Teams)**
✅ **Pros:**
- Simple setup (5 minutes)
- All services in one command
- Perfect for 3-10 users
- Easy to maintain

❌ **Cons:**
- Single server limitation
- Manual scaling

**When to use:** Starting out, POC, small team (3-10 people)

### **2. Kubernetes (Best for Scale)**
✅ **Pros:**
- Auto-scaling
- High availability
- Production-grade
- Multi-region support

❌ **Cons:**
- Complex setup
- Requires DevOps knowledge
- Higher cost

**When to use:** Production, 50+ users, enterprise

### **3. Managed Cloud (Fastest to Production)**
Deploy on managed services:
- **API**: AWS ECS Fargate / Google Cloud Run
- **Database**: AWS RDS / Google Cloud SQL
- **Cache**: AWS ElastiCache / Redis Cloud
- **Vector DB**: Qdrant Cloud

---

## 🛠 Setup Instructions

### Prerequisites
1. **Install Docker & Docker Compose**
   ```bash
   # Ubuntu/Debian
   curl -fsSL https://get.docker.com | sh
   sudo usermod -aG docker $USER

   # Mac
   brew install docker docker-compose

   # Windows
   # Download Docker Desktop from docker.com
   ```

2. **Install Ollama (for local LLMs)**
   ```bash
   # Linux/Mac
   curl -fsSL https://ollama.ai/install.sh | sh

   # Start Ollama
   ollama serve

   # Pull required models
   ollama pull mixtral:8x7b
   ollama pull phi3:mini
   ollama pull nomic-embed-text
   ```

3. **Get API Keys**
   - **Notion**: Settings → Integrations → New Integration
   - **Gmail**: Google Cloud Console → Create OAuth 2.0 credentials
   - **Qdrant**: Sign up at cloud.qdrant.io (optional)

### Docker Compose Deployment

```bash
# 1. Clone repository
git clone https://github.com/prohunt/ai-brain.git
cd prohunt-brain

# 2. Configure environment
cp .env.example .env
nano .env  # Add your API keys

# 3. Start services
docker-compose up -d

# 4. Check status
docker-compose ps
docker-compose logs -f api

# 5. Initialize database
docker-compose exec api python -m alembic upgrade head

# 6. Create first user
docker-compose exec api python scripts/create_user.py \
  --email admin@prohunt.ai \
  --password your-password \
  --admin
```

### Kubernetes Deployment

```bash
# 1. Create namespace
kubectl apply -f kubernetes/namespace.yaml

# 2. Configure secrets
cp kubernetes/secrets.yaml kubernetes/secrets-prod.yaml
# Edit secrets-prod.yaml with your values
kubectl apply -f kubernetes/secrets-prod.yaml

# 3. Deploy services
kubectl apply -f kubernetes/

# 4. Check deployment
kubectl get pods -n prohunt-ai
kubectl get svc -n prohunt-ai

# 5. Get external IP
kubectl get svc prohunt-api-service -n prohunt-ai
```

---

## 👥 Team Usage Guide

### For Developers

**1. API Access**
```python
import httpx

# Get API key from admin
API_KEY = "pk_your_api_key_here"
API_URL = "https://ai.prohunt.internal"

# Chat with the AI
response = httpx.post(
    f"{API_URL}/api/v2/chat",
    headers={"Authorization": f"Bearer {API_KEY}"},
    json={
        "message": "What's our current MRR?",
        "include_web_search": False
    }
)

print(response.json()["response"])
```

**2. WebSocket for Real-time**
```javascript
const ws = new WebSocket('wss://ai.prohunt.internal/ws/v2/chat');

ws.onopen = () => {
    ws.send(JSON.stringify({
        api_key: 'pk_your_api_key',
        message: 'Tell me about our product roadmap',
        stream: true
    }));
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('AI:', data.message);
};
```

### For Non-Technical Team

**1. Slack Integration**
```bash
# Add to Slack
/invite @prohunt-ai

# Ask questions
@prohunt-ai What were the key points from the last investor meeting?
@prohunt-ai Summarize this week's customer feedback
```

**2. Web Interface**
Access the chat interface at: `https://ai.prohunt.internal`
- Login with your email
- Start chatting with the AI
- View source attributions
- Give feedback with 👍/👎

### For Admins

**1. Add Team Members**
```bash
# SSH to server
ssh admin@ai.prohunt.internal

# Create user
docker-compose exec api python scripts/manage_users.py \
  --action create \
  --email teammate@prohunt.ai \
  --role developer
```

**2. Sync Integrations**
```bash
# Sync Notion workspace
curl -X POST https://ai.prohunt.internal/api/v2/sync \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -d '{"integration": "notion", "config": {"database_ids": ["db_123"]}}'

# Sync Gmail
curl -X POST https://ai.prohunt.internal/api/v2/sync \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -d '{"integration": "gmail", "config": {"query": "from:investor"}}'
```

---

## 🏭 Production Deployment

### AWS Deployment

```bash
# 1. Use AWS CDK (infrastructure as code)
cd deployment/aws
npm install
cdk deploy ProHuntAIStack

# 2. Or use our CloudFormation template
aws cloudformation create-stack \
  --stack-name prohunt-ai \
  --template-body file://aws-template.yaml \
  --parameters file://parameters.json
```

### Google Cloud Deployment

```bash
# 1. Create GKE cluster
gcloud container clusters create prohunt-ai \
  --num-nodes=3 \
  --machine-type=n1-standard-2 \
  --region=us-central1

# 2. Deploy application
kubectl apply -f kubernetes/

# 3. Setup Cloud SQL
gcloud sql instances create prohunt-postgres \
  --database-version=POSTGRES_15 \
  --tier=db-g1-small \
  --region=us-central1
```

### Security Hardening

1. **Enable HTTPS**
   ```yaml
   # nginx/nginx.conf
   server {
       listen 443 ssl;
       ssl_certificate /etc/nginx/ssl/cert.pem;
       ssl_certificate_key /etc/nginx/ssl/key.pem;
   }
   ```

2. **Configure Firewall**
   ```bash
   # Only allow specific IPs
   ufw allow from 10.0.0.0/8 to any port 8000
   ufw allow 22/tcp
   ufw allow 443/tcp
   ufw enable
   ```

3. **Enable Audit Logging**
   ```python
   # In .env
   AUDIT_LOG_ENABLED=true
   AUDIT_LOG_PATH=/var/log/prohunt-ai/audit.log
   ```

---

## 📊 Monitoring & Maintenance

### Health Checks

```bash
# Check system health
curl https://ai.prohunt.internal/health

# Check specific components
curl https://ai.prohunt.internal/health/database
curl https://ai.prohunt.internal/health/redis
curl https://ai.prohunt.internal/health/vector-db
```

### Monitoring with Grafana

```bash
# Enable monitoring stack
docker-compose --profile monitoring up -d

# Access dashboards
# Grafana: http://localhost:3000 (admin/admin)
# Prometheus: http://localhost:9090
```

### Backup & Restore

```bash
# Backup database
docker-compose exec postgres pg_dump -U prohunt prohunt > backup.sql

# Backup vector database
docker-compose exec qdrant curl -X POST http://localhost:6333/collections/backup

# Restore database
docker-compose exec -T postgres psql -U prohunt prohunt < backup.sql
```

### Log Management

```bash
# View logs
docker-compose logs -f api
docker-compose logs --tail=100 postgres

# Export logs
docker-compose logs > logs-$(date +%Y%m%d).txt

# Setup log rotation
cat > /etc/logrotate.d/prohunt-ai << EOF
/var/log/prohunt-ai/*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 prohunt prohunt
}
EOF
```

---

## 🔧 Troubleshooting

### Common Issues

**1. Ollama models not loading**
```bash
# Check Ollama status
ollama list

# Pull models manually
docker-compose exec ollama ollama pull mixtral:8x7b
```

**2. Database connection issues**
```bash
# Check PostgreSQL
docker-compose exec postgres pg_isready

# Reset database
docker-compose down -v
docker-compose up -d
```

**3. High memory usage**
```bash
# Adjust Docker memory limits
docker update --memory="4g" prohunt-api

# Or in docker-compose.yml
services:
  api:
    deploy:
      resources:
        limits:
          memory: 4G
```

---

## 🎯 Next Steps

### For Your Team:
1. **Start with Docker Compose** on a shared server
2. **Create accounts** for all 3 team members
3. **Connect Notion and Gmail** for knowledge sync
4. **Test with real questions** about ProHunt
5. **Monitor usage** and gather feedback

### Scaling Path:
1. **Weeks 1-2**: Docker Compose on single server
2. **Month 1-3**: Add monitoring, backups
3. **Month 3-6**: Consider Kubernetes if usage grows
4. **Month 6+**: Cloud-native deployment for scale

### Support:
- Documentation: `/docs`
- API Reference: `/api/docs`
- Logs: `docker-compose logs`
- Health: `/health`

---

## 📝 Quick Commands Cheatsheet

```bash
# Start system
docker-compose up -d

# Stop system
docker-compose down

# View logs
docker-compose logs -f api

# Restart service
docker-compose restart api

# Update code
git pull
docker-compose build api
docker-compose up -d api

# Create user
docker-compose exec api python scripts/create_user.py

# Sync Notion
docker-compose exec api python scripts/sync_notion.py

# Backup
docker-compose exec postgres pg_dump -U prohunt prohunt > backup.sql

# Monitor
docker stats
docker-compose ps
```

---

**Ready to deploy?** Start with Docker Compose, it's the fastest way to get your team using the AI Brain today! 🚀