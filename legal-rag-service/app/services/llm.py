"""
LLM service for text generation using Anthropic Claude
"""
from anthropic import Anthropic
from typing import List, Dict, Optional
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """LLM service for RAG generation"""
    
    def __init__(self):
        self.client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = settings.DEFAULT_MODEL
        logger.info(f"LLM service initialized with model: {self.model}")
    
    def generate_answer(
        self,
        query: str,
        context_chunks: List[Dict],
        max_tokens: int = 2000,
        temperature: float = 0.3
    ) -> str:
        """
        Generate answer using retrieved context
        
        Args:
            query: User's question
            context_chunks: List of relevant document chunks with metadata
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
            
        Returns:
            Generated answer
        """
        try:
            # Build context from chunks
            context = self._build_context(context_chunks)
            
            # Create prompt
            system_prompt = self._get_system_prompt()
            user_prompt = self._build_user_prompt(query, context)
            
            # Generate response
            message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Extract text from response
            answer = message.content[0].text
            
            return answer
        
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            raise
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for legal RAG"""
        return """You are a legal research assistant with expertise in analyzing legal documents.

Your responsibilities:
1. Provide accurate answers based ONLY on the provided context
2. Cite specific documents and sections when making claims
3. If the context doesn't contain enough information, say so clearly
4. Note any conflicting information across sources
5. Use precise legal terminology
6. Be objective and avoid speculation
7. Indicate your confidence level in the answer

Format your responses clearly with:
- Direct answer to the question
- Supporting evidence with citations
- Any caveats or limitations
- Relevant sources referenced

Remember: You are assisting with legal research, not providing legal advice."""
    
    def _build_context(self, chunks: List[Dict]) -> str:
        """Build context string from retrieved chunks"""
        context_parts = []
        
        for i, chunk in enumerate(chunks, 1):
            doc_title = chunk.get('document_title', 'Unknown Document')
            doc_id = chunk.get('document_id', 'N/A')
            chunk_text = chunk.get('text', '')
            page = chunk.get('page_number', '')
            section = chunk.get('section_title', '')
            score = chunk.get('similarity_score', 0)
            
            # Build chunk header
            header = f"[Source {i}] {doc_title} (ID: {doc_id})"
            if page:
                header += f" - Page {page}"
            if section:
                header += f" - Section: {section}"
            header += f" [Relevance: {score:.2f}]"
            
            context_parts.append(f"{header}\n{chunk_text}\n")
        
        return "\n---\n".join(context_parts)
    
    def _build_user_prompt(self, query: str, context: str) -> str:
        """Build user prompt with query and context"""
        return f"""Based on the following legal document excerpts, please answer the question.

CONTEXT:
{context}

QUESTION:
{query}

Please provide a comprehensive answer with citations to specific sources. If the context doesn't contain sufficient information, clearly state this."""
    
    def generate_summary(
        self,
        text: str,
        max_tokens: int = 500,
        focus: Optional[str] = None
    ) -> str:
        """Generate summary of a document"""
        try:
            prompt = f"Summarize the following legal document"
            if focus:
                prompt += f", focusing on {focus}"
            prompt += f":\n\n{text}"
            
            message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=0.3,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return message.content[0].text
        
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            raise
    
    def extract_entities(self, text: str) -> Dict:
        """Extract legal entities from text (parties, dates, citations)"""
        try:
            prompt = f"""Extract the following information from this legal document:
1. Parties involved
2. Important dates
3. Legal citations
4. Jurisdictions mentioned
5. Key terms and definitions

Document:
{text}

Provide the information in a structured format."""
            
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                temperature=0.1,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            # Note: This returns text. For production, you'd want to parse this into structured data
            return {"entities": message.content[0].text}
        
        except Exception as e:
            logger.error(f"Error extracting entities: {e}")
            raise
    
    def rerank_chunks(
        self,
        query: str,
        chunks: List[Dict],
        top_k: int = 5
    ) -> List[Dict]:
        """
        Rerank chunks using LLM for better relevance
        
        This is a simple implementation. For production, consider using
        a dedicated reranking model or service.
        """
        # For now, return top_k chunks as-is
        # In production, you would:
        # 1. Use cross-encoder models for reranking
        # 2. Or use LLM to score relevance
        # 3. Sort by new scores
        
        return chunks[:top_k]
