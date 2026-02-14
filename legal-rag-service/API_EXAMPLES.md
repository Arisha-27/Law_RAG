# API Examples Collection

This file contains example API requests for the Legal RAG Service.

## Authentication

### 1. Register New User
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "lawyer@lawfirm.com",
    "username": "lawyer1",
    "password": "SecurePassword123!"
  }'
```

### 2. Login (Get JWT Token)
```bash
curl -X POST http://localhost:8000/api/v1/auth/token \
  -u "lawyer1:SecurePassword123!"
```

### 3. Create API Key
```bash
curl -X POST http://localhost:8000/api/v1/auth/api-keys \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Production API Key"
  }'
```

### 4. List API Keys
```bash
curl -X GET http://localhost:8000/api/v1/auth/api-keys \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 5. Get Current User Info
```bash
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

## Document Management

### 1. Upload PDF Document
```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@/path/to/contract.pdf" \
  -F "title=Employment Contract - John Doe" \
  -F "document_type=contract" \
  -F "jurisdiction=California"
```

### 2. Upload DOCX Document
```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@/path/to/case_brief.docx" \
  -F "title=Smith v. Jones Case Brief" \
  -F "document_type=brief" \
  -F "jurisdiction=Federal"
```

### 3. List All Documents
```bash
curl -X GET "http://localhost:8000/api/v1/documents/?skip=0&limit=50" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 4. Filter Documents by Type
```bash
curl -X GET "http://localhost:8000/api/v1/documents/?document_type=contract" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 5. Get Specific Document
```bash
curl -X GET http://localhost:8000/api/v1/documents/1 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 6. Delete Document
```bash
curl -X DELETE http://localhost:8000/api/v1/documents/1 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Querying (RAG)

### 1. Basic Query
```bash
curl -X POST http://localhost:8000/api/v1/query/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the termination conditions in the employment contract?",
    "top_k": 5,
    "include_sources": true
  }'
```

### 2. Query with Filters
```bash
curl -X POST http://localhost:8000/api/v1/query/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the liability clause?",
    "top_k": 3,
    "filters": {
      "document_type": "contract",
      "jurisdiction": "California"
    },
    "include_sources": true
  }'
```

### 3. Complex Legal Query
```bash
curl -X POST http://localhost:8000/api/v1/query/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Compare the confidentiality clauses across all employment contracts. What are the main differences?",
    "top_k": 10,
    "include_sources": true
  }'
```

### 4. Get Query History
```bash
curl -X GET "http://localhost:8000/api/v1/query/history?skip=0&limit=20" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 5. Submit Feedback
```bash
curl -X POST http://localhost:8000/api/v1/query/1/feedback \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "rating": 5,
    "comment": "Very helpful and accurate response"
  }'
```

## Search (Without Generation)

### 1. Basic Search
```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "indemnification",
    "top_k": 10
  }'
```

### 2. Search with Filters
```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "force majeure",
    "top_k": 15,
    "document_types": ["contract"],
    "jurisdictions": ["California", "New York"]
  }'
```

## Utilities

### 1. Health Check
```bash
curl -X GET http://localhost:8000/api/v1/health
```

### 2. API Root
```bash
curl -X GET http://localhost:8000/
```

## Python Examples

### Using Requests Library

```python
import requests
import json

# Base URL
BASE_URL = "http://localhost:8000/api/v1"

# 1. Register and Login
def get_token(username, password):
    response = requests.post(
        f"{BASE_URL}/auth/token",
        auth=(username, password)
    )
    return response.json()["access_token"]

# 2. Upload Document
def upload_document(token, file_path, title, doc_type="contract"):
    headers = {"Authorization": f"Bearer {token}"}
    
    with open(file_path, 'rb') as f:
        files = {'file': f}
        data = {
            'title': title,
            'document_type': doc_type
        }
        response = requests.post(
            f"{BASE_URL}/documents/upload",
            headers=headers,
            files=files,
            data=data
        )
    
    return response.json()

# 3. Query Documents
def query_documents(token, query_text, top_k=5):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    data = {
        "query": query_text,
        "top_k": top_k,
        "include_sources": True
    }
    
    response = requests.post(
        f"{BASE_URL}/query/",
        headers=headers,
        json=data
    )
    
    return response.json()

# 4. Usage Example
if __name__ == "__main__":
    # Login
    token = get_token("lawyer1", "SecurePassword123!")
    print(f"Token: {token[:20]}...")
    
    # Upload document
    doc = upload_document(
        token,
        "/path/to/contract.pdf",
        "Employment Contract"
    )
    print(f"Uploaded: {doc['title']}")
    
    # Query
    result = query_documents(
        token,
        "What are the payment terms?"
    )
    print(f"Answer: {result['answer']}")
    print(f"Sources: {len(result['sources'])}")
```

### Using aiohttp (Async)

```python
import aiohttp
import asyncio

async def query_async(token, query_text):
    async with aiohttp.ClientSession() as session:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        data = {
            "query": query_text,
            "top_k": 5
        }
        
        async with session.post(
            "http://localhost:8000/api/v1/query/",
            headers=headers,
            json=data
        ) as response:
            return await response.json()

# Usage
token = "your_token_here"
result = asyncio.run(query_async(token, "What is the jurisdiction?"))
print(result)
```

## JavaScript/Node.js Examples

```javascript
const axios = require('axios');
const FormData = require('form-data');
const fs = require('fs');

const BASE_URL = 'http://localhost:8000/api/v1';

// 1. Login
async function login(username, password) {
  const response = await axios.post(
    `${BASE_URL}/auth/token`,
    {},
    {
      auth: {
        username: username,
        password: password
      }
    }
  );
  return response.data.access_token;
}

// 2. Upload Document
async function uploadDocument(token, filePath, title) {
  const form = new FormData();
  form.append('file', fs.createReadStream(filePath));
  form.append('title', title);
  form.append('document_type', 'contract');
  
  const response = await axios.post(
    `${BASE_URL}/documents/upload`,
    form,
    {
      headers: {
        ...form.getHeaders(),
        'Authorization': `Bearer ${token}`
      }
    }
  );
  
  return response.data;
}

// 3. Query
async function query(token, queryText) {
  const response = await axios.post(
    `${BASE_URL}/query/`,
    {
      query: queryText,
      top_k: 5,
      include_sources: true
    },
    {
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      }
    }
  );
  
  return response.data;
}

// Usage
(async () => {
  const token = await login('lawyer1', 'SecurePassword123!');
  console.log('Logged in');
  
  const result = await query(token, 'What are the key terms?');
  console.log('Answer:', result.answer);
})();
```

## Rate Limiting & Best Practices

1. **Respect Rate Limits**: Default is 60 requests/minute
2. **Use API Keys for Production**: More reliable than JWT tokens
3. **Batch Operations**: Upload multiple documents in parallel
4. **Cache Results**: Cache frequently accessed queries
5. **Error Handling**: Always handle 429, 500, 503 status codes
6. **Timeouts**: Set appropriate timeouts for large document uploads
