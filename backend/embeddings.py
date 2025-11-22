# embeddings.py
# Vector Embedding Generator for RAG (Retrieval-Augmented Generation)
# This module creates and manages FAISS vector store for knowledge base

import os
import pickle
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Check if required libraries are available
try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    logger.error("sentence-transformers not installed. Run: pip install sentence-transformers")
    raise

try:
    import faiss
except ImportError:
    logger.error("faiss-cpu not installed. Run: pip install faiss-cpu")
    raise


# Configuration
KNOWLEDGE_BASE_DIR = Path(__file__).parent.parent / "knowledge_base"
FAISS_INDEX_PATH = Path(__file__).parent / "faiss_index.bin"
CHUNK_METADATA_PATH = Path(__file__).parent / "chunk_metadata.pkl"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
CHUNK_SIZE = 400  # characters per chunk
CHUNK_OVERLAP = 50  # overlap between chunks


class EmbeddingGenerator:
    """
    Manages vector embeddings and FAISS index for knowledge base retrieval.
    
    This class handles:
    - Loading and chunking text files from knowledge base
    - Generating embeddings using sentence-transformers
    - Creating and managing FAISS vector store
    - Saving and loading pre-built indices
    """
    
    def __init__(
        self,
        model_name: str = EMBEDDING_MODEL_NAME,
        chunk_size: int = CHUNK_SIZE,
        chunk_overlap: int = CHUNK_OVERLAP
    ):
        """
        Initialize the embedding generator.
        
        Args:
            model_name: Name of sentence-transformers model to use
            chunk_size: Size of text chunks in characters
            chunk_overlap: Overlap between consecutive chunks
        """
        self.model_name = model_name
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.model: Optional[SentenceTransformer] = None
        self.index: Optional[faiss.Index] = None
        self.chunk_metadata: Dict[int, Dict[str, str]] = {}
        
        logger.info(f"Initialized EmbeddingGenerator with model: {model_name}")
    
    def _load_model(self) -> SentenceTransformer:
        """
        Load the sentence transformer model.
        
        Returns:
            SentenceTransformer model instance
        """
        if self.model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            logger.info(f"Model loaded. Embedding dimension: {self.model.get_sentence_embedding_dimension()}")
        return self.model
    
    def _load_text_files(self) -> Dict[str, str]:
        """
        Load all text files from knowledge base directory.
        
        Returns:
            Dictionary mapping filename to file content
            
        Raises:
            FileNotFoundError: If knowledge base directory doesn't exist
        """
        if not KNOWLEDGE_BASE_DIR.exists():
            raise FileNotFoundError(f"Knowledge base directory not found: {KNOWLEDGE_BASE_DIR}")
        
        text_files = {}
        txt_files = list(KNOWLEDGE_BASE_DIR.glob("*.txt"))
        
        if not txt_files:
            logger.warning(f"No .txt files found in {KNOWLEDGE_BASE_DIR}")
            return text_files
        
        logger.info(f"Found {len(txt_files)} text files in knowledge base")
        
        for file_path in txt_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    text_files[file_path.name] = content
                    logger.info(f"Loaded: {file_path.name} ({len(content)} chars)")
            except Exception as e:
                logger.error(f"Error loading {file_path.name}: {str(e)}")
        
        return text_files
    
    def _split_into_chunks(self, text: str, source_file: str) -> List[Dict[str, str]]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Text content to split
            source_file: Name of source file
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        chunks = []
        text = text.strip()
        
        if len(text) == 0:
            return chunks
        
        # Split by paragraphs first to maintain context
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        current_chunk = ""
        
        for paragraph in paragraphs:
            # If adding this paragraph exceeds chunk size, save current chunk
            if len(current_chunk) + len(paragraph) > self.chunk_size and current_chunk:
                chunks.append({
                    'text': current_chunk.strip(),
                    'source': source_file,
                    'length': len(current_chunk)
                })
                
                # Start new chunk with overlap from previous
                overlap_text = current_chunk[-self.chunk_overlap:] if len(current_chunk) > self.chunk_overlap else current_chunk
                current_chunk = overlap_text + " " + paragraph
            else:
                # Add paragraph to current chunk
                if current_chunk:
                    current_chunk += "\n\n" + paragraph
                else:
                    current_chunk = paragraph
            
            # If current chunk is too large, split it at sentence boundaries
            while len(current_chunk) > self.chunk_size * 1.5:
                # Find a good split point (sentence boundary) within chunk_size
                split_pos = self.chunk_size
                
                # Look for sentence endings (., !, ?) near the split point
                search_start = max(0, split_pos - 200)
                search_end = min(len(current_chunk), split_pos + 200)
                search_text = current_chunk[search_start:search_end]
                
                # Find last sentence ending before chunk_size
                sentence_endings = [m.end() for m in __import__('re').finditer(r'[.!?]\s+', search_text)]
                if sentence_endings:
                    # Use the last sentence ending before our target
                    relative_pos = max([pos for pos in sentence_endings if pos < (split_pos - search_start)], default=split_pos - search_start)
                    split_pos = search_start + relative_pos
                
                # Extract chunk at sentence boundary
                chunk_text = current_chunk[:split_pos].strip()
                
                # Only add if we have meaningful content
                if len(chunk_text) > 50:
                    chunks.append({
                        'text': chunk_text,
                        'source': source_file,
                        'length': len(chunk_text)
                    })
                
                # Move forward with overlap
                current_chunk = current_chunk[split_pos - self.chunk_overlap:].strip()
        
        # Add remaining text as final chunk
        if current_chunk:
            chunks.append({
                'text': current_chunk.strip(),
                'source': source_file,
                'length': len(current_chunk)
            })
        
        return chunks
    
    def _create_embeddings(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for list of texts.
        
        Args:
            texts: List of text strings to embed
            
        Returns:
            NumPy array of embeddings
        """
        model = self._load_model()
        logger.info(f"Generating embeddings for {len(texts)} chunks...")
        
        # Generate embeddings in batches for efficiency
        embeddings = model.encode(
            texts,
            batch_size=32,
            show_progress_bar=True,
            convert_to_numpy=True
        )
        
        logger.info(f"Generated embeddings with shape: {embeddings.shape}")
        return embeddings
    
    def _build_faiss_index(self, embeddings: np.ndarray) -> faiss.Index:
        """
        Create FAISS index from embeddings.
        
        Args:
            embeddings: NumPy array of embeddings
            
        Returns:
            FAISS index
        """
        dimension = embeddings.shape[1]
        logger.info(f"Building FAISS index with dimension: {dimension}")
        
        # Use IndexFlatL2 for exact search (good for small-medium datasets)
        # For larger datasets, consider IndexIVFFlat or IndexHNSWFlat
        index = faiss.IndexFlatL2(dimension)
        
        # Normalize embeddings for cosine similarity (optional)
        faiss.normalize_L2(embeddings)
        
        # Add embeddings to index
        index.add(embeddings)
        
        logger.info(f"FAISS index built with {index.ntotal} vectors")
        return index
    
    def _save_index(self, index: faiss.Index, metadata: Dict[int, Dict[str, str]]) -> None:
        """
        Save FAISS index and metadata to disk.
        
        Args:
            index: FAISS index to save
            metadata: Chunk metadata dictionary
        """
        try:
            # Save FAISS index
            faiss.write_index(index, str(FAISS_INDEX_PATH))
            logger.info(f"Saved FAISS index to: {FAISS_INDEX_PATH}")
            
            # Save metadata
            with open(CHUNK_METADATA_PATH, 'wb') as f:
                pickle.dump(metadata, f)
            logger.info(f"Saved chunk metadata to: {CHUNK_METADATA_PATH}")
            
        except Exception as e:
            logger.error(f"Error saving index: {str(e)}")
            raise
    
    def _load_index(self) -> Tuple[faiss.Index, Dict[int, Dict[str, str]]]:
        """
        Load FAISS index and metadata from disk.
        
        Returns:
            Tuple of (FAISS index, chunk metadata)
            
        Raises:
            FileNotFoundError: If index files don't exist
        """
        if not FAISS_INDEX_PATH.exists() or not CHUNK_METADATA_PATH.exists():
            raise FileNotFoundError("Index files not found")
        
        try:
            # Load FAISS index
            index = faiss.read_index(str(FAISS_INDEX_PATH))
            logger.info(f"Loaded FAISS index from: {FAISS_INDEX_PATH} ({index.ntotal} vectors)")
            
            # Load metadata
            with open(CHUNK_METADATA_PATH, 'rb') as f:
                metadata = pickle.load(f)
            logger.info(f"Loaded chunk metadata ({len(metadata)} chunks)")
            
            return index, metadata
            
        except Exception as e:
            logger.error(f"Error loading index: {str(e)}")
            raise
    
    def build_vectorstore(self) -> Tuple[faiss.Index, Dict[int, Dict[str, str]]]:
        """
        Build vector store from knowledge base files.
        
        Returns:
            Tuple of (FAISS index, chunk metadata dictionary)
        """
        logger.info("Building vector store from knowledge base...")
        
        # Load all text files
        text_files = self._load_text_files()
        
        if not text_files:
            raise ValueError("No text files found in knowledge base")
        
        # Split into chunks
        all_chunks = []
        for filename, content in text_files.items():
            chunks = self._split_into_chunks(content, filename)
            all_chunks.extend(chunks)
        
        logger.info(f"Created {len(all_chunks)} chunks from {len(text_files)} files")
        
        # Extract texts for embedding
        chunk_texts = [chunk['text'] for chunk in all_chunks]
        
        # Generate embeddings
        embeddings = self._create_embeddings(chunk_texts)
        
        # Build FAISS index
        index = self._build_faiss_index(embeddings)
        
        # Create metadata mapping
        metadata = {
            i: {
                'text': chunk['text'],
                'source': chunk['source'],
                'length': chunk['length'],
                'chunk_id': i
            }
            for i, chunk in enumerate(all_chunks)
        }
        
        # Save to disk
        self._save_index(index, metadata)
        
        self.index = index
        self.chunk_metadata = metadata
        
        return index, metadata


def load_or_build_vectorstore(
    force_rebuild: bool = False
) -> Tuple[faiss.Index, Dict[int, Dict[str, str]]]:
    """
    Load existing vector store or build new one from knowledge base.
    
    This is the main entry point for the embeddings module.
    
    Args:
        force_rebuild: If True, rebuild index even if it exists
        
    Returns:
        Tuple of (FAISS index, chunk metadata dictionary)
        
        The metadata dictionary maps chunk_id (int) to:
        {
            'text': str,        # Original chunk text
            'source': str,      # Source filename
            'length': int,      # Length in characters
            'chunk_id': int     # Unique identifier
        }
        
    Raises:
        FileNotFoundError: If knowledge base directory doesn't exist
        ValueError: If no text files found in knowledge base
        
    Example:
        >>> index, metadata = load_or_build_vectorstore()
        >>> # Use index for similarity search
        >>> query_embedding = model.encode(["What are PEP 8 rules?"])
        >>> distances, indices = index.search(query_embedding, k=5)
        >>> for idx in indices[0]:
        ...     print(metadata[idx]['text'])
    """
    generator = EmbeddingGenerator()
    
    # Try to load existing index
    if not force_rebuild and FAISS_INDEX_PATH.exists() and CHUNK_METADATA_PATH.exists():
        try:
            logger.info("Loading existing vector store...")
            index, metadata = generator._load_index()
            generator.index = index
            generator.chunk_metadata = metadata
            logger.info("Vector store loaded successfully")
            return index, metadata
        except Exception as e:
            logger.warning(f"Failed to load existing index: {str(e)}")
            logger.info("Building new index...")
    
    # Build new index
    logger.info("Building new vector store...")
    index, metadata = generator.build_vectorstore()
    logger.info("Vector store built successfully")
    
    return index, metadata


def search_knowledge_base(
    query: str,
    index: faiss.Index,
    metadata: Dict[int, Dict[str, str]],
    top_k: int = 5
) -> List[Dict[str, any]]:
    """
    Search knowledge base for relevant chunks.
    
    Args:
        query: Search query string
        index: FAISS index
        metadata: Chunk metadata dictionary
        top_k: Number of top results to return
        
    Returns:
        List of dictionaries containing:
        {
            'text': str,           # Chunk text
            'source': str,         # Source file
            'score': float,        # Similarity score (lower is better for L2)
            'chunk_id': int        # Chunk identifier
        }
    """
    # Load model and generate query embedding
    model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    query_embedding = model.encode([query], convert_to_numpy=True)
    
    # Normalize for cosine similarity
    faiss.normalize_L2(query_embedding)
    
    # Search
    distances, indices = index.search(query_embedding, top_k)
    
    # Format results
    results = []
    for i, (dist, idx) in enumerate(zip(distances[0], indices[0])):
        chunk_info = metadata[int(idx)]
        results.append({
            'text': chunk_info['text'],
            'source': chunk_info['source'],
            'score': float(dist),
            'chunk_id': int(idx),
            'rank': i + 1
        })
    
    return results


if __name__ == "__main__":
    """
    Test the embeddings module.
    """
    print("=" * 80)
    print("EMBEDDINGS MODULE TEST")
    print("=" * 80)
    
    try:
        # Load or build vector store
        index, metadata = load_or_build_vectorstore(force_rebuild=False)
        
        print(f"\n✅ Vector store ready!")
        print(f"   Total chunks: {len(metadata)}")
        print(f"   Index size: {index.ntotal}")
        
        # Test search
        test_query = "What are the PEP 8 naming conventions?"
        print(f"\n🔍 Test search query: '{test_query}'")
        
        results = search_knowledge_base(test_query, index, metadata, top_k=3)
        
        print(f"\n📊 Top {len(results)} results:")
        for result in results:
            print(f"\n   Rank {result['rank']} (score: {result['score']:.4f})")
            print(f"   Source: {result['source']}")
            print(f"   Text preview: {result['text'][:200]}...")
        
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise
