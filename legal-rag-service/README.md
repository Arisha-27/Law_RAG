# Legal RAG Service

A production-ready RAG (Retrieval-Augmented Generation) as a Service platform for legal documents. Upload legal documents (contracts, case law, regulations) and query them using natural language.

## Features

- 📄 **Document Processing**: Upload PDF, DOCX, TXT files
- 🔍 **Semantic Search**: Find relevant information using natural language
- 🤖 **AI-Powered Answers**: Get comprehensive answers with source citations
- 🔐 **Secure**: JWT authentication and API key support
- 📊 **Analytics**: Query history and performance metrics
- 🚀 **Scalable**: Built with FastAPI and ChromaDB
- 🐳 **Dockerized**: Easy deployment with Docker Compose

## Tech Stack

- **Backend**: FastAPI (Python 3.11)
- **Database**: PostgreSQL
- **Vector Store**: ChromaDB
- **Embeddings**: Sentence Transformers
- **LLM**: Anthropic Claude / OpenAI GPT
- **Cache**: Redis
- **Task Queue**: Celery

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- Anthropic API Key (or OpenAI API Key)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/legal-rag-service.git
cd legal-rag-service
```

2. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env and add your API keys
```

3. **Start with Docker Compose**
```bash
docker-compose up -d
```

4. **Access the API**
- API: http://localhost:8000
- Docs: http://localhost:8000/api/v1/docs
- Health: http://localhost:8000/api/v1/health

## Local Development Setup

### 1. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Set Up Database
```bash
# Start PostgreSQL and Redis
docker-compose up -d postgres redis

# Database will be auto-created on first run
```

### 4. Run the Application
```bash
python main.py
# Or with uvicorn:
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Usage

### 1. Register a User
```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "testuser",
    "password": "securepassword"
  }'
```

### 2. Get Access Token
```bash
curl -X POST "http://localhost:8000/api/v1/auth/token" \
  -u "testuser:securepassword"
```

Response:
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### 3. Create API Key (Alternative to JWT)
```bash
curl -X POST "http://localhost:8000/api/v1/auth/api-keys" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "My API Key"}'
```

### 4. Upload a Document
```bash
curl -X POST "http://localhost:8000/api/v1/documents/upload" \
  -H "Authorization: Bearer YOUR_TOKEN_OR_API_KEY" \
  -F "file=@contract.pdf" \
  -F "title=Employment Contract" \
  -F "document_type=contract" \
  -F "jurisdiction=California"
```

### 5. Query Documents
```bash
curl -X POST "http://localhost:8000/api/v1/query" \
  -H "Authorization: Bearer YOUR_TOKEN_OR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the termination clauses in my employment contract?",
    "top_k": 5,
    "include_sources": true
  }'
```

Response:
```json
{
  "query": "What are the termination clauses...",
  "answer": "Based on the employment contract...",
  "sources": [
    {
      "document_id": 1,
      "document_title": "Employment Contract",
      "chunk_text": "Termination: Either party may...",
      "similarity_score": 0.89,
      "page_number": 5,
      "section_title": "Section IV - Termination"
    }
  ],
  "retrieval_time_ms": 45.2,
  "generation_time_ms": 1234.5,
  "total_time_ms": 1279.7
}
```

### 6. Search Without Generation
```bash
curl -X POST "http://localhost:8000/api/v1/search" \
  -H "Authorization: Bearer YOUR_TOKEN_OR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "confidentiality agreement",
    "top_k": 10,
    "document_types": ["contract"]
  }'
```

### 7. List Documents
```bash
curl -X GET "http://localhost:8000/api/v1/documents?skip=0&limit=50" \
  -H "Authorization: Bearer YOUR_TOKEN_OR_API_KEY"
```

### 8. Delete Document
```bash
curl -X DELETE "http://localhost:8000/api/v1/documents/1" \
  -H "Authorization: Bearer YOUR_TOKEN_OR_API_KEY"
```

## Configuration

Key settings in `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Anthropic API key for Claude | Required |
| `EMBEDDING_MODEL` | Sentence Transformer model | all-MiniLM-L6-v2 |
| `CHUNK_SIZE` | Text chunk size in characters | 800 |
| `CHUNK_OVERLAP` | Overlap between chunks | 200 |
| `TOP_K_RESULTS` | Number of chunks to retrieve | 5 |
| `SIMILARITY_THRESHOLD` | Minimum similarity score | 0.7 |
| `MAX_FILE_SIZE` | Max upload size in bytes | 52428800 (50MB) |

## Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│         FastAPI Application         │
│  ┌───────────┐    ┌──────────────┐ │
│  │ Auth API  │    │ Document API │ │
│  └───────────┘    └──────────────┘ │
│  ┌───────────┐    ┌──────────────┐ │
│  │ Query API │    │ Search API   │ │
│  └───────────┘    └──────────────┘ │
└─────────────┬───────────────────────┘
              │
        ┌─────┴─────┐
        ▼           ▼
┌──────────────┐  ┌────────────────┐
│  PostgreSQL  │  │   ChromaDB     │
│  (Metadata)  │  │  (Embeddings)  │
└──────────────┘  └────────────────┘
        │
        ▼
┌──────────────┐
│    Redis     │
│   (Cache)    │
└──────────────┘
        │
        ▼
┌──────────────┐
│    Celery    │
│  (Workers)   │
└──────────────┘
```

## Project Structure

```
legal-rag-service/
├── app/
│   ├── api/
│   │   └── endpoints/
│   │       ├── auth.py         # Authentication
│   │       ├── documents.py    # Document management
│   │       ├── query.py        # RAG queries
│   │       └── utils.py        # Utilities
│   ├── core/
│   │   ├── config.py          # Configuration
│   │   └── security.py        # Auth utilities
│   ├── db/
│   │   └── session.py         # Database session
│   ├── models/
│   │   ├── database.py        # SQLAlchemy models
│   │   └── schemas.py         # Pydantic schemas
│   ├── services/
│   │   ├── chunker.py         # Text chunking
│   │   ├── document_processor.py  # Document parsing
│   │   ├── embeddings.py      # Embedding generation
│   │   ├── llm.py            # LLM integration
│   │   ├── rag.py            # RAG orchestration
│   │   └── vector_db.py      # Vector database
│   └── utils/
├── data/                      # Data storage
├── logs/                      # Application logs
├── tests/                     # Test files
├── main.py                    # Application entry point
├── requirements.txt           # Python dependencies
├── Dockerfile                 # Docker configuration
├── docker-compose.yml         # Docker Compose setup
└── README.md                  # This file
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/unit/test_chunker.py
```

## Performance Optimization

1. **Caching**: Frequently accessed chunks are cached in Redis
2. **Batch Processing**: Multiple embeddings generated in batches
3. **Connection Pooling**: Database connection pooling enabled
4. **Async Processing**: Long-running tasks handled by Celery

## Production Deployment

### Environment Variables
Set these in production:
- Use strong `SECRET_KEY`
- Set `DEBUG=False`
- Configure proper CORS origins
- Use production database credentials

### Scaling
- Run multiple app instances behind a load balancer
- Scale Celery workers based on load
- Use managed PostgreSQL (AWS RDS, Google Cloud SQL)
- Consider Pinecone or Weaviate for vector storage at scale

### Monitoring
- Health endpoint: `/api/v1/health`
- Prometheus metrics (if enabled)
- Application logs in `/logs`

## Security Best Practices

- ✅ JWT token authentication
- ✅ API key support
- ✅ Password hashing with bcrypt
- ✅ Input validation with Pydantic
- ✅ SQL injection prevention (SQLAlchemy)
- ✅ File upload restrictions
- ✅ Rate limiting (configure as needed)

## Troubleshooting

### Database Connection Issues
```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# View logs
docker-compose logs postgres
```

### Embedding Model Download
First run will download the embedding model (~90MB). This is normal.

### Memory Issues
Adjust Docker memory limits in `docker-compose.yml` if processing large documents.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

- Documentation: [Read the Docs](#)
- Issues: [GitHub Issues](#)
- Email: support@example.com

## Roadmap

- [ ] Multi-document comparison
- [ ] Advanced legal entity extraction
- [ ] Citation graph visualization
- [ ] Custom fine-tuned embeddings
- [ ] Multi-language support
- [ ] Document version control
- [ ] Collaborative features
- [ ] Export to various formats

---

Built with ❤️ using FastAPI, ChromaDB, and Claude AI
