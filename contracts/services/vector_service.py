"""
Vector service for handling document embeddings and Milvus operations.
"""
import logging
from typing import List, Dict, Any
import openai
from django.conf import settings
from pymilvus import Collection, utility

from .milvus_client import get_milvus_connection

logger = logging.getLogger(__name__)


class VectorService:
    """Service for managing document embeddings and vector search."""

    def __init__(self):
        self.embedding_model = "text-embedding-ada-002"  # OpenAI's embedding model
        self.collection = get_milvus_connection()

        # Initialize OpenAI client
        openai.api_key = settings.OPENAI_API_KEY

    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding vector for text using OpenAI.

        Args:
            text: Text to embed

        Returns:
            Embedding vector as list of floats
        """
        try:
            response = openai.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        try:
            response = openai.embeddings.create(
                model=self.embedding_model,
                input=texts
            )
            return [item.embedding for item in response.data]
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise

    def store_contract_embeddings(self, contract_id: int, chunks: List[Dict[str, Any]]) -> bool:
        """
        Store all chunks of a contract in Milvus.

        Args:
            contract_id: ID of the contract
            chunks: List of text chunks with metadata

        Returns:
            True if successful, False otherwise
        """
        try:
            if not chunks:
                logger.warning(f"No chunks to store for contract {contract_id}")
                return True

            # Extract texts for embedding
            texts = [chunk['text'] for chunk in chunks]

            # Generate embeddings in batch
            embeddings = self.embed_texts(texts)

            # Prepare data for insertion
            data = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                data.append({
                    'contract_id': contract_id,
                    'chunk_id': f"{contract_id}_{chunk['index']}",
                    'embedding': embedding,
                    'text_content': chunk['text'][:65535],  # Truncate to max length
                    'chunk_index': chunk['index'],
                    'metadata': {
                        'start': chunk.get('start', 0),
                        'end': chunk.get('end', 0)
                    }
                })

            # Insert into Milvus
            insert_result = self.collection.insert(data)

            # Flush to ensure data is persisted
            self.collection.flush()

            logger.info(f"Stored {len(data)} embeddings for contract {contract_id}")
            return True

        except Exception as e:
            logger.error(f"Error storing embeddings for contract {contract_id}: {e}")
            return False

    def search_similar(self, query: str, contract_id: int, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar chunks within a contract.

        Args:
            query: Query text
            contract_id: Contract ID to search within
            top_k: Number of results to return

        Returns:
            List of similar chunks with scores
        """
        try:
            # Generate query embedding
            query_embedding = self.embed_text(query)

            # Search in Milvus with filter
            search_params = {
                "metric_type": "COSINE",
                "params": {"nprobe": 10}
            }

            results = self.collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                expr=f"contract_id == {contract_id}",
                output_fields=["chunk_id", "text_content", "chunk_index", "metadata"]
            )

            # Format results
            similar_chunks = []
            for hits in results:
                for hit in hits:
                    similar_chunks.append({
                        'chunk_id': hit.entity.get('chunk_id'),
                        'text': hit.entity.get('text_content'),
                        'score': hit.score,
                        'chunk_index': hit.entity.get('chunk_index'),
                        'metadata': hit.entity.get('metadata', {})
                    })

            return similar_chunks

        except Exception as e:
            logger.error(f"Error searching similar chunks: {e}")
            return []

    def delete_contract_embeddings(self, contract_id: int) -> bool:
        """
        Remove all embeddings for a contract.

        Args:
            contract_id: Contract ID to delete embeddings for

        Returns:
            True if successful, False otherwise
        """
        try:
            # Delete by expression
            expr = f"contract_id == {contract_id}"
            self.collection.delete(expr)

            logger.info(f"Deleted embeddings for contract {contract_id}")
            return True

        except Exception as e:
            logger.error(f"Error deleting embeddings for contract {contract_id}: {e}")
            return False

    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the Milvus collection."""
        try:
            stats = self.collection.num_entities
            return {
                'total_embeddings': stats,
                'collection_name': self.collection.name,
                'is_loaded': self.collection.is_loaded
            }
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {}