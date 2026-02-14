# Deployment Guide

Complete guide for deploying Legal RAG Service to production.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Local Deployment](#local-deployment)
3. [Docker Deployment](#docker-deployment)
4. [Cloud Deployment](#cloud-deployment)
5. [Security Hardening](#security-hardening)
6. [Monitoring](#monitoring)
7. [Scaling](#scaling)

---

## Prerequisites

### Required
- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- 4GB+ RAM
- 20GB+ storage

### API Keys
- Anthropic API Key (or OpenAI API Key)

### Optional
- Docker & Docker Compose
- Kubernetes (for container orchestration)
- Nginx (reverse proxy)

---

## Local Deployment

### Step 1: Setup Environment

```bash
# Clone repository
git clone https://github.com/yourusername/legal-rag-service.git
cd legal-rag-service

# Run setup script
chmod +x scripts/setup.sh
./scripts/setup.sh

# Activate virtual environment
source venv/bin/activate
```

### Step 2: Configure Environment

```bash
# Copy and edit .env file
cp .env.example .env
nano .env
```

Update these critical settings:
```env
# Security
SECRET_KEY=generate-a-strong-random-key-here

# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/legal_rag

# API Keys
ANTHROPIC_API_KEY=your-anthropic-api-key
```

### Step 3: Start Database

```bash
# Option 1: Docker
docker-compose up -d postgres redis

# Option 2: System services
sudo systemctl start postgresql
sudo systemctl start redis
```

### Step 4: Run Application

```bash
# Development mode
python main.py

# Production mode with Gunicorn
pip install gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

---

## Docker Deployment

### Step 1: Build and Run

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f app

# Check status
docker-compose ps
```

### Step 2: Initialize Database

```bash
# Database is auto-initialized on first run
# To manually reset:
docker-compose exec app python -c "from app.db.session import init_db; init_db()"
```

### Step 3: Verify Deployment

```bash
# Health check
curl http://localhost:8000/api/v1/health

# View API docs
open http://localhost:8000/api/v1/docs
```

---

## Cloud Deployment

### AWS Deployment

#### Option 1: ECS (Elastic Container Service)

1. **Push Docker Image to ECR**
```bash
# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com

# Build and tag
docker build -t legal-rag-service .
docker tag legal-rag-service:latest YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/legal-rag-service:latest

# Push
docker push YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/legal-rag-service:latest
```

2. **Create ECS Task Definition**
```json
{
  "family": "legal-rag-service",
  "containerDefinitions": [
    {
      "name": "app",
      "image": "YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/legal-rag-service:latest",
      "memory": 2048,
      "cpu": 1024,
      "essential": true,
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "DATABASE_URL", "value": "postgresql://..."},
        {"name": "REDIS_URL", "value": "redis://..."}
      ],
      "secrets": [
        {
          "name": "ANTHROPIC_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:..."
        }
      ]
    }
  ]
}
```

3. **Setup RDS and ElastiCache**
```bash
# Create RDS PostgreSQL instance
aws rds create-db-instance \
  --db-instance-identifier legal-rag-db \
  --db-instance-class db.t3.medium \
  --engine postgres \
  --master-username postgres \
  --master-user-password YOUR_PASSWORD \
  --allocated-storage 100

# Create ElastiCache Redis cluster
aws elasticache create-cache-cluster \
  --cache-cluster-id legal-rag-redis \
  --cache-node-type cache.t3.micro \
  --engine redis \
  --num-cache-nodes 1
```

#### Option 2: EC2

```bash
# Launch EC2 instance (Ubuntu 22.04)
# SSH into instance
ssh -i your-key.pem ubuntu@ec2-instance-ip

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# Clone and deploy
git clone https://github.com/yourusername/legal-rag-service.git
cd legal-rag-service
docker-compose up -d

# Setup Nginx reverse proxy
sudo apt install nginx
```

Nginx config (`/etc/nginx/sites-available/legal-rag`):
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Google Cloud Platform

```bash
# Build and push to GCR
gcloud builds submit --tag gcr.io/PROJECT_ID/legal-rag-service

# Deploy to Cloud Run
gcloud run deploy legal-rag-service \
  --image gcr.io/PROJECT_ID/legal-rag-service \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars DATABASE_URL=postgresql://... \
  --set-secrets ANTHROPIC_API_KEY=anthropic-key:latest
```

### Azure

```bash
# Create container registry
az acr create --resource-group myResourceGroup --name legalragregistry --sku Basic

# Build and push
az acr build --registry legalragregistry --image legal-rag-service:latest .

# Deploy to Container Instances
az container create \
  --resource-group myResourceGroup \
  --name legal-rag-service \
  --image legalragregistry.azurecr.io/legal-rag-service:latest \
  --dns-name-label legal-rag-unique \
  --ports 8000
```

---

## Security Hardening

### 1. Environment Variables

**Never commit secrets!**

```bash
# Use environment-specific .env files
.env.production
.env.staging
.env.development

# Add to .gitignore
echo ".env*" >> .gitignore
```

### 2. Generate Strong Secret Key

```python
import secrets
print(secrets.token_urlsafe(32))
```

### 3. Database Security

```sql
-- Create dedicated database user
CREATE USER legal_rag_app WITH PASSWORD 'strong_password';
GRANT CONNECT ON DATABASE legal_rag TO legal_rag_app;
GRANT USAGE ON SCHEMA public TO legal_rag_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO legal_rag_app;

-- Enable SSL
ALTER SYSTEM SET ssl = on;
```

### 4. HTTPS/TLS

```bash
# Using Let's Encrypt with Certbot
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

### 5. Rate Limiting

Add to `main.py`:
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/api/v1/query/")
@limiter.limit("10/minute")
async def query_documents(...):
    ...
```

### 6. CORS Configuration

Update in `main.py`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://your-frontend.com",
        "https://app.your-domain.com"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)
```

---

## Monitoring

### 1. Application Logs

```bash
# View logs
tail -f logs/app.log

# With Docker
docker-compose logs -f app

# Structured logging
# Already implemented with structlog
```

### 2. Health Checks

```bash
# Setup monitoring script
cat > /usr/local/bin/check-health.sh << 'EOF'
#!/bin/bash
response=$(curl -s http://localhost:8000/api/v1/health)
status=$(echo $response | jq -r '.status')

if [ "$status" != "healthy" ]; then
    echo "Service unhealthy: $response"
    # Send alert
    # Restart service if needed
fi
EOF

chmod +x /usr/local/bin/check-health.sh

# Add to crontab
*/5 * * * * /usr/local/bin/check-health.sh
```

### 3. Prometheus Metrics

Add to `requirements.txt`:
```
prometheus-fastapi-instrumentator==6.1.0
```

Update `main.py`:
```python
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app)
```

### 4. Error Tracking (Sentry)

```bash
pip install sentry-sdk[fastapi]
```

```python
import sentry_sdk

sentry_sdk.init(
    dsn="your-sentry-dsn",
    traces_sample_rate=1.0,
)
```

---

## Scaling

### Horizontal Scaling

#### Load Balancer Configuration (Nginx)

```nginx
upstream legal_rag_backend {
    least_conn;
    server 127.0.0.1:8001;
    server 127.0.0.1:8002;
    server 127.0.0.1:8003;
    server 127.0.0.1:8004;
}

server {
    listen 80;
    
    location / {
        proxy_pass http://legal_rag_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

#### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: legal-rag-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: legal-rag
  template:
    metadata:
      labels:
        app: legal-rag
    spec:
      containers:
      - name: app
        image: legal-rag-service:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: legal-rag-secrets
              key: database-url
        resources:
          requests:
            memory: "2Gi"
            cpu: "1"
          limits:
            memory: "4Gi"
            cpu: "2"
---
apiVersion: v1
kind: Service
metadata:
  name: legal-rag-service
spec:
  selector:
    app: legal-rag
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

### Database Scaling

1. **Read Replicas**
```python
# Configure in SQLAlchemy
from sqlalchemy.orm import sessionmaker

read_engine = create_engine(READ_REPLICA_URL)
ReadSession = sessionmaker(bind=read_engine)
```

2. **Connection Pooling**
```python
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=40,
    pool_pre_ping=True
)
```

### Vector Database Scaling

For production scale, consider:
- **Pinecone**: Managed vector database
- **Weaviate**: Self-hosted or cloud
- **Qdrant**: High-performance vector search

---

## Backup and Recovery

### Database Backup

```bash
# Automated backup script
cat > /usr/local/bin/backup-db.sh << 'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/postgres"
mkdir -p $BACKUP_DIR

pg_dump -U postgres legal_rag | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Keep last 30 days
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +30 -delete
EOF

chmod +x /usr/local/bin/backup-db.sh

# Daily backup
0 2 * * * /usr/local/bin/backup-db.sh
```

### Vector Database Backup

```python
# Backup ChromaDB
import shutil
shutil.make_archive('chroma_backup', 'zip', settings.CHROMA_PERSIST_DIRECTORY)
```

---

## Troubleshooting

### High Memory Usage
- Reduce batch sizes for embeddings
- Implement pagination for document listing
- Add memory limits in Docker

### Slow Queries
- Add database indexes
- Optimize chunk sizes
- Implement caching with Redis

### API Timeouts
- Increase timeout limits
- Implement async processing for large documents
- Use Celery for background tasks

---

## Support

For issues and questions:
- GitHub Issues: https://github.com/yourusername/legal-rag-service/issues
- Documentation: https://docs.your-domain.com
- Email: support@your-domain.com
