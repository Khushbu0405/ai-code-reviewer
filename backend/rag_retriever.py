"""
RAG Retriever Module
====================

Provides a simple, reusable function for retrieving best practices
from the knowledge base using RAG (Retrieval-Augmented Generation).

This module wraps the embeddings functionality in a clean interface
suitable for integration with the code reviewer.
"""

import logging
from typing import List, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)

# Global cache for vector store (loaded once)
_vector_index = None
_vector_metadata = None
_model = None


def retrieve_best_practices(query: str, k: int = 5) -> List[str]:
    """
    Retrieve relevant best practices from knowledge base using RAG.
    
    This function uses FAISS vector similarity search to find the most
    relevant code review best practices for a given query.
    
    Args:
        query: Natural language query describing the code or issue
        k: Number of best practice chunks to retrieve (default: 5)
        
    Returns:
        List of strings containing relevant best practices.
        Returns empty list on error.
        
    Example:
        >>> practices = retrieve_best_practices("variable naming conventions", k=3)
        >>> for practice in practices:
        ...     print(practice)
        
        "Functions, variables, attributes: lowercase_with_underscores"
        "Classes: CapitalizedWords (PascalCase)"
        "Constants: UPPERCASE_WITH_UNDERSCORES"
    """
    global _vector_index, _vector_metadata, _model
    
    try:
        # Lazy load vector store and model
        if _vector_index is None or _vector_metadata is None:
            logger.info("Loading vector store for RAG retrieval...")
            _vector_index, _vector_metadata = _load_vector_store()
            logger.info(f"Vector store loaded: {len(_vector_metadata)} chunks")
        
        if _model is None:
            logger.info("Loading embedding model...")
            _model = _load_embedding_model()
            logger.info("Embedding model loaded")
        
        # Generate query embedding
        query_embedding = _embed_query(query, _model)
        
        # Retrieve more results than needed so we can filter low-quality chunks
        search_k = min(k * 3, 15)  # Get 3x the requested amount, max 15
        results = _search_vector_store(
            query_embedding,
            _vector_index,
            _vector_metadata,
            search_k
        )
        
        # Filter out low-quality chunks (too short, incomplete, or from README)
        filtered_results = []
        seen_sources = set()
        
        for result in results:
            text = result['text'].strip()
            source = result.get('source', 'Unknown')
            
            # Skip README.txt chunks (usually just table of contents)
            if 'README' in source.upper():
                continue
            
            # Skip very short chunks (likely incomplete)
            if len(text) < 100:
                continue
            
            # Skip chunks that start or end mid-word (incomplete)
            words = text.split()
            if len(words) < 10:  # Too few words
                continue
            
            # Check if first/last words look complete (no weird fragments)
            first_word = words[0]
            last_word = words[-1]
            
            # Skip if starts with lowercase (likely mid-sentence)
            if first_word[0].islower() and not first_word.startswith('def') and not first_word.startswith('class'):
                continue
            
            # Prefer diverse sources (don't get all from same file)
            if source in seen_sources and len(filtered_results) >= k:
                continue
            
            filtered_results.append(result)
            seen_sources.add(source)
            
            # Stop when we have enough good results
            if len(filtered_results) >= k:
                break
        
        # If we don't have enough after filtering, use best available
        if len(filtered_results) < k:
            filtered_results = results[:k]
        
        # Format and clean up best practices for UI display
        best_practices = []
        for i, result in enumerate(filtered_results[:k], 1):
            text = result['text'].strip()
            source = result.get('source', 'Unknown')
            
            # Clean up the text
            text = _clean_practice_text(text)
            
            # Format as a numbered practice with source
            formatted = f"**Best Practice {i}** (from {source})\n\n{text}"
            best_practices.append(formatted)
        
        logger.info(f"Retrieved {len(best_practices)} best practices for query: {query[:50]}...")
        return best_practices
        
    except Exception as e:
        logger.error(f"Error retrieving best practices: {str(e)}", exc_info=True)
        return []


def _clean_practice_text(text: str) -> str:
    """
    Clean and format retrieved text for better UI display.
    
    Args:
        text: Raw text from vector store
        
    Returns:
        Cleaned and formatted text
    """
    # Remove excessive whitespace
    text = ' '.join(text.split())
    
    # Ensure text doesn't start/end mid-sentence
    # Truncate if too long (keep first 500 chars with complete sentences)
    if len(text) > 500:
        # Find last period within first 500 chars
        truncated = text[:500]
        last_period = truncated.rfind('.')
        if last_period > 100:  # Only truncate if we have meaningful content
            text = truncated[:last_period + 1]
        else:
            text = truncated + "..."
    
    # Add bullet points if text contains list-like items
    if '\n-' in text or '\n*' in text:
        lines = text.split('\n')
        formatted_lines = []
        for line in lines:
            line = line.strip()
            if line.startswith('-') or line.startswith('*'):
                formatted_lines.append('  • ' + line[1:].strip())
            elif line:
                formatted_lines.append(line)
        text = '\n'.join(formatted_lines)
    
    return text


def _load_vector_store() -> Tuple:
    """
    Load or build FAISS vector store.
    
    Returns:
        Tuple of (index, metadata)
        
    Raises:
        ImportError: If embeddings module not available
        Exception: If vector store cannot be loaded
    """
    try:
        from embeddings import load_or_build_vectorstore
        
        index, metadata = load_or_build_vectorstore()
        
        if index is None or metadata is None:
            raise ValueError("Vector store loading returned None")
        
        return index, metadata
        
    except ImportError as e:
        logger.error("Embeddings module not found. Ensure embeddings.py exists.")
        raise ImportError("embeddings module required for RAG") from e
    except Exception as e:
        logger.error(f"Failed to load vector store: {str(e)}")
        raise


def _load_embedding_model():
    """
    Load sentence transformer model for embeddings.
    
    Returns:
        SentenceTransformer model instance
        
    Raises:
        ImportError: If sentence-transformers not installed
    """
    try:
        from sentence_transformers import SentenceTransformer
        
        model = SentenceTransformer("all-MiniLM-L6-v2")
        return model
        
    except ImportError as e:
        logger.error("sentence-transformers not installed. Run: pip install sentence-transformers")
        raise ImportError("sentence-transformers required for RAG") from e


def _embed_query(query: str, model) -> 'np.ndarray':
    """
    Convert query string to embedding vector.
    
    Args:
        query: Query string
        model: SentenceTransformer model
        
    Returns:
        NumPy array containing query embedding
    """
    try:
        import numpy as np
        
        # Generate embedding
        embedding = model.encode([query], convert_to_numpy=True)
        
        # Normalize for cosine similarity
        try:
            import faiss
            faiss.normalize_L2(embedding)
        except ImportError:
            logger.warning("faiss not available for normalization")
        
        return embedding
        
    except Exception as e:
        logger.error(f"Error embedding query: {str(e)}")
        raise


def _search_vector_store(
    query_embedding,
    index,
    metadata: dict,
    k: int
) -> List[dict]:
    """
    Search FAISS index for similar vectors.
    
    Args:
        query_embedding: Query vector
        index: FAISS index
        metadata: Chunk metadata dictionary
        k: Number of results
        
    Returns:
        List of result dictionaries
    """
    try:
        # Ensure k doesn't exceed available vectors
        max_k = min(k, index.ntotal)
        
        # Search index
        distances, indices = index.search(query_embedding, max_k)
        
        # Format results
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            chunk_info = metadata[int(idx)]
            results.append({
                'text': chunk_info['text'],
                'source': chunk_info['source'],
                'score': float(dist),
                'chunk_id': int(idx)
            })
        
        return results
        
    except Exception as e:
        logger.error(f"Error searching vector store: {str(e)}")
        raise


def get_context_for_code(code: str, k: int = 5) -> str:
    """
    Get formatted best practices context for code review.
    
    This is a convenience function that retrieves best practices
    and formats them as a string suitable for AI prompts.
    
    Args:
        code: Python code to review
        k: Number of best practices to retrieve
        
    Returns:
        Formatted string of best practices, or empty string on error
        
    Example:
        >>> context = get_context_for_code("def f(x): return x+1", k=3)
        >>> print(context)
        
        BEST PRACTICES FROM KNOWLEDGE BASE:
        
        1. Functions, variables, attributes: lowercase_with_underscores
        Classes: CapitalizedWords (PascalCase)
        
        2. Use descriptive names that reveal intent
        Avoid abbreviations and single-letter names (except i, j, k for loops)
        ...
    """
    try:
        # Create query from code
        query = f"Python code review best practices for: {code[:300]}"
        
        # Retrieve best practices
        practices = retrieve_best_practices(query, k)
        
        if not practices:
            return ""
        
        # Format as numbered list
        context = "BEST PRACTICES FROM KNOWLEDGE BASE:\n\n"
        for i, practice in enumerate(practices, 1):
            # Trim very long practices
            practice_text = practice if len(practice) <= 500 else practice[:497] + "..."
            context += f"{i}. {practice_text}\n\n"
        
        return context.strip()
        
    except Exception as e:
        logger.error(f"Error getting context for code: {str(e)}")
        return ""


def clear_cache():
    """
    Clear the cached vector store and model.
    
    Useful for testing or if the knowledge base is updated.
    Call this function to force reload on next retrieval.
    """
    global _vector_index, _vector_metadata, _model
    
    _vector_index = None
    _vector_metadata = None
    _model = None
    
    logger.info("RAG cache cleared")


# Convenience aliases
get_best_practices = retrieve_best_practices
search_knowledge_base = retrieve_best_practices


if __name__ == "__main__":
    """
    Test the RAG retriever with example queries.
    """
    import sys
    
    print("=" * 80)
    print("RAG RETRIEVER TEST")
    print("=" * 80)
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s:%(name)s: %(message)s'
    )
    
    # Test queries
    test_queries = [
        "What are PEP 8 naming conventions?",
        "How to handle errors in Python?",
        "Security best practices for user input",
        "Code organization and structure",
        "Performance optimization tips"
    ]
    
    print("\nTesting RAG retrieval with sample queries...\n")
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{'='*80}")
        print(f"Query {i}: {query}")
        print('='*80)
        
        try:
            # Retrieve best practices
            practices = retrieve_best_practices(query, k=3)
            
            if practices:
                print(f"\nRetrieved {len(practices)} best practices:\n")
                for j, practice in enumerate(practices, 1):
                    # Show first 200 chars of each practice
                    preview = practice[:200] + "..." if len(practice) > 200 else practice
                    print(f"{j}. {preview}\n")
            else:
                print("No practices retrieved")
                
        except Exception as e:
            print(f"Error: {str(e)}")
            sys.exit(1)
    
    # Test get_context_for_code function
    print(f"\n{'='*80}")
    print("Testing get_context_for_code()")
    print('='*80)
    
    test_code = """
def calculate(x, y):
    result = x + y
    return result
"""
    
    print(f"\nTest code:\n{test_code}")
    
    context = get_context_for_code(test_code, k=3)
    
    if context:
        print(f"\nContext generated:\n\n{context}")
    else:
        print("No context generated")
    
    print(f"\n{'='*80}")
    print("All tests completed successfully!")
    print('='*80)
