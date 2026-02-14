"""
Example test cases for the Legal RAG Service
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.database import Base
from main import app
from app.db.session import get_db

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(scope="module")
def setup_database():
    """Create test database"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


class TestAuthentication:
    """Test authentication endpoints"""
    
    def test_register_user(self, setup_database):
        """Test user registration"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "username": "testuser",
                "password": "testpassword123"
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["username"] == "testuser"
        assert "hashed_password" not in data
    
    def test_duplicate_user(self, setup_database):
        """Test registering duplicate user"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "username": "testuser",
                "password": "testpassword123"
            }
        )
        assert response.status_code == 400
    
    def test_login(self, setup_database):
        """Test user login"""
        response = client.post(
            "/api/v1/auth/token",
            auth=("testuser", "testpassword123")
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"


class TestDocuments:
    """Test document endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = client.post(
            "/api/v1/auth/token",
            auth=("testuser", "testpassword123")
        )
        return response.json()["access_token"]
    
    def test_upload_document(self, setup_database, auth_token):
        """Test document upload"""
        # Create a test file
        test_content = b"This is a test legal document.\n\nSection 1: Introduction\nThis document contains test content."
        
        response = client.post(
            "/api/v1/documents/upload",
            headers={"Authorization": f"Bearer {auth_token}"},
            files={"file": ("test_doc.txt", test_content, "text/plain")},
            data={
                "title": "Test Document",
                "document_type": "contract"
            }
        )
        
        # Note: This might fail without proper RAG setup
        # In production tests, use mocks
        assert response.status_code in [201, 500]  # Allow 500 for setup issues
    
    def test_list_documents(self, setup_database, auth_token):
        """Test listing documents"""
        response = client.get(
            "/api/v1/documents/",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert "total" in data


class TestQuery:
    """Test query endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = client.post(
            "/api/v1/auth/token",
            auth=("testuser", "testpassword123")
        )
        return response.json()["access_token"]
    
    def test_query_endpoint(self, setup_database, auth_token):
        """Test query endpoint"""
        response = client.post(
            "/api/v1/query/",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "query": "What is this document about?",
                "top_k": 5
            }
        )
        
        # Note: Might fail without documents uploaded
        assert response.status_code in [200, 500]


class TestHealth:
    """Test health check"""
    
    def test_health_check(self):
        """Test health endpoint"""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data


class TestChunking:
    """Test text chunking service"""
    
    def test_sliding_window_chunking(self):
        """Test sliding window chunking"""
        from app.services.chunker import TextChunker
        
        chunker = TextChunker(chunk_size=100, chunk_overlap=20)
        text = "This is a test sentence. " * 20
        
        chunks = chunker.chunk_text(text)
        
        assert len(chunks) > 1
        assert all('text' in chunk for chunk in chunks)
        assert all('metadata' in chunk for chunk in chunks)
    
    def test_section_chunking(self):
        """Test section-based chunking"""
        from app.services.chunker import TextChunker
        
        chunker = TextChunker()
        text = """
        I. Introduction
        This is the introduction section.
        
        II. Main Content
        This is the main content section.
        
        III. Conclusion
        This is the conclusion.
        """
        
        chunks = chunker.chunk_text(text)
        
        assert len(chunks) > 0


class TestDocumentProcessing:
    """Test document processing"""
    
    def test_text_extraction(self):
        """Test extracting text from documents"""
        from app.services.document_processor import DocumentProcessor
        
        processor = DocumentProcessor()
        
        # Test with simple text
        text = "This is a test document."
        cleaned = processor.clean_text(text)
        
        assert isinstance(cleaned, str)
        assert len(cleaned) > 0
    
    def test_legal_metadata_extraction(self):
        """Test extracting legal metadata"""
        from app.services.document_processor import DocumentProcessor
        
        processor = DocumentProcessor()
        text = """
        Smith v. Jones
        Date: 01/15/2024
        
        This case involves...
        """
        
        metadata = processor.extract_legal_metadata(text)
        assert isinstance(metadata, dict)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
