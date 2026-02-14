"""
RAG service - orchestrates retrieval and generation
"""
from typing import List, Dict, Optional
import logging
import time
from app.services.embeddings import EmbeddingService
from app.services.vector_db import VectorDatabase
from app.services.llm import LLMService
from app.core.config import settings

logger = logging.getLogger(__name__)


class RAGService:
    """Main RAG service orchestrating retrieval and generation"""
    
    def __init__(self):
        logger.info("Initializing RAG service...")
        self.embedding_service = EmbeddingService()
        self.vector_db = VectorDatabase()
        self.llm_service = LLMService()
        logger.info("RAG service initialized successfully")
    
    def query(
        self,
        query_text: str,
        top_k: int = None,
        filters: Optional[Dict] = None,
        include_sources: bool = True
    ) -> Dict:
        """
        Execute RAG query
        
        Args:
            query_text: User's question
            top_k: Number of chunks to retrieve
            filters: Metadata filters for retrieval
            include_sources: Whether to include source references
            
        Returns:
            Dict with answer, sources, and metrics
        """
        start_time = time.time()
        
        try:
            # 1. Generate query embedding
            retrieval_start = time.time()
            query_embedding = self.embedding_service.encode_query(query_text)
            
            # 2. Retrieve relevant chunks
            top_k = top_k or settings.TOP_K_RESULTS
            results = self.vector_db.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=top_k,
                where=filters
            )
            
            # 3. Process retrieval results
            chunks = self._process_retrieval_results(results)
            
            # Filter by similarity threshold
            chunks = [
                chunk for chunk in chunks
                if chunk['similarity_score'] >= settings.SIMILARITY_THRESHOLD
            ]
            
            retrieval_time = (time.time() - retrieval_start) * 1000
            
            # 4. Rerank if enabled
            if settings.RERANK_ENABLED and len(chunks) > 0:
                chunks = self.llm_service.rerank_chunks(query_text, chunks, top_k)
            
            # 5. Generate answer
            generation_start = time.time()
            
            if not chunks:
                answer = "I couldn't find any relevant information in the documents to answer your question. Please try rephrasing or ensure the relevant documents have been uploaded."
                sources = []
            else:
                answer = self.llm_service.generate_answer(query_text, chunks)
                sources = self._format_sources(chunks) if include_sources else []
            
            generation_time = (time.time() - generation_start) * 1000
            total_time = (time.time() - start_time) * 1000
            
            # 6. Build response
            response = {
                'query': query_text,
                'answer': answer,
                'sources': sources,
                'num_sources': len(sources),
                'retrieval_time_ms': round(retrieval_time, 2),
                'generation_time_ms': round(generation_time, 2),
                'total_time_ms': round(total_time, 2)
            }
            
            logger.info(f"Query completed in {total_time:.2f}ms. Retrieved {len(chunks)} chunks.")
            
            return response
        
        except Exception as e:
            logger.error(f"Error executing RAG query: {e}")
            raise
    
    def _process_retrieval_results(self, results: Dict) -> List[Dict]:
        """Process raw ChromaDB results into structured chunks"""
        chunks = []
        
        # ChromaDB returns results for each query
        # Since we only query with one embedding, take first result
        if not results['ids'] or not results['ids'][0]:
            return chunks
        
        ids = results['ids'][0]
        documents = results['documents'][0]
        metadatas = results['metadatas'][0]
        distances = results['distances'][0]
        
        for i in range(len(ids)):
            # Convert distance to similarity score (1 - distance for L2)
            # ChromaDB uses L2 distance by default
            similarity_score = 1 / (1 + distances[i])
            
            chunk = {
                'chunk_id': metadatas[i].get('chunk_id'),
                'document_id': metadatas[i].get('document_id'),
                'document_title': metadatas[i].get('document_title', 'Unknown'),
                'text': documents[i],
                'similarity_score': similarity_score,
                'page_number': metadatas[i].get('page_number'),
                'section_title': metadatas[i].get('section_title'),
                'chunk_index': metadatas[i].get('chunk_index')
            }
            
            chunks.append(chunk)
        
        return chunks
    
    def _format_sources(self, chunks: List[Dict]) -> List[Dict]:
        """Format chunks into source references"""
        sources = []
        
        for chunk in chunks:
            source = {
                'document_id': chunk['document_id'],
                'document_title': chunk['document_title'],
                'chunk_text': chunk['text'][:500] + '...' if len(chunk['text']) > 500 else chunk['text'],
                'similarity_score': round(chunk['similarity_score'], 3),
                'page_number': chunk.get('page_number'),
                'section_title': chunk.get('section_title')
            }
            sources.append(source)
        
        return sources
    
    def add_document(
        self,
        document_id: int,
        document_title: str,
        chunks: List[Dict]
    ) -> List[str]:
        """
        Add document chunks to vector database
        
        Args:
            document_id: Database document ID
            document_title: Document title
            chunks: List of chunk dicts with 'text' and 'metadata'
            
        Returns:
            List of vector IDs
        """
        try:
            # Extract texts
            texts = [chunk['text'] for chunk in chunks]
            
            # Generate embeddings
            embeddings = self.embedding_service.encode_documents(texts)
            
            # Prepare metadatas
            metadatas = []
            for i, chunk in enumerate(chunks):
                metadata = {
                    'document_id': document_id,
                    'document_title': document_title,
                    'chunk_index': i,
                    **chunk.get('metadata', {})
                }
                metadatas.append(metadata)
            
            # Add to vector database
            vector_ids = self.vector_db.add_documents(
                embeddings=embeddings.tolist(),
                documents=texts,
                metadatas=metadatas
            )
            
            logger.info(f"Added {len(chunks)} chunks for document {document_id}")
            
            return vector_ids
        
        except Exception as e:
            logger.error(f"Error adding document to RAG: {e}")
            raise
    
    def delete_document(self, document_id: int) -> None:
        """Delete all chunks for a document"""
        try:
            self.vector_db.delete_by_metadata(
                where={'document_id': document_id}
            )
            logger.info(f"Deleted chunks for document {document_id}")
        except Exception as e:
            logger.error(f"Error deleting document from RAG: {e}")
            raise
    
    def search(
        self,
        query_text: str,
        top_k: int = 10,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search for relevant chunks without generation
        
        Returns:
            List of matching chunks
        """
        try:
            # Generate query embedding
            query_embedding = self.embedding_service.encode_query(query_text)
            
            # Retrieve relevant chunks
            results = self.vector_db.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=top_k,
                where=filters
            )
            
            # Process results
            chunks = self._process_retrieval_results(results)
            
            return chunks
        
        except Exception as e:
            logger.error(f"Error searching: {e}")
            raise
    
    def health_check(self) -> Dict[str, bool]:
        """Check health of RAG components"""
        return {
            'vector_db': self.vector_db.health_check(),
            'embedding_service': True,  # If initialized, it's healthy
            'llm_service': True
        }
