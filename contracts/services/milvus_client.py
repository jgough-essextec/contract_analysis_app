"""
Milvus client configuration and connection management.
"""
from pymilvus import (
    connections,
    Collection,
    CollectionSchema,
    FieldSchema,
    DataType,
    utility
)
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class MilvusClient:
    """Singleton class for managing Milvus connections and collections."""

    _instance = None
    _collection = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.host = settings.MILVUS_HOST
        self.port = settings.MILVUS_PORT
        self.collection_name = "contract_embeddings"
        self._initialized = True

    def connect(self):
        """Establish connection to Milvus server."""
        try:
            connections.connect(
                alias="default",
                host=self.host,
                port=self.port
            )
            logger.info(f"Connected to Milvus at {self.host}:{self.port}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Milvus: {e}")
            return False

    def create_collection(self):
        """Create the contract embeddings collection if it doesn't exist."""
        if not self.connect():
            raise ConnectionError("Failed to connect to Milvus")

        # Check if collection exists
        if utility.has_collection(self.collection_name):
            logger.info(f"Collection '{self.collection_name}' already exists")
            self._collection = Collection(self.collection_name)
            return self._collection

        # Define schema
        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="contract_id", dtype=DataType.INT64),
            FieldSchema(name="chunk_id", dtype=DataType.VARCHAR, max_length=100),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1536),  # OpenAI embeddings dimension
            FieldSchema(name="text_content", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="chunk_index", dtype=DataType.INT64),
            FieldSchema(name="metadata", dtype=DataType.JSON)
        ]

        schema = CollectionSchema(
            fields=fields,
            description="Contract document embeddings for RAG"
        )

        # Create collection
        self._collection = Collection(
            name=self.collection_name,
            schema=schema
        )

        logger.info(f"Created collection '{self.collection_name}'")

        # Create index on embedding field for similarity search
        index_params = {
            "metric_type": "COSINE",
            "index_type": "IVF_FLAT",
            "params": {"nlist": 128}
        }

        self._collection.create_index(
            field_name="embedding",
            index_params=index_params
        )

        logger.info("Created index on embedding field")

        # Load collection into memory
        self._collection.load()

        return self._collection

    def get_collection(self):
        """Get or create the collection."""
        if self._collection is None:
            self._collection = self.create_collection()
        return self._collection

    def disconnect(self):
        """Disconnect from Milvus server."""
        try:
            connections.disconnect("default")
            logger.info("Disconnected from Milvus")
        except Exception as e:
            logger.error(f"Error disconnecting from Milvus: {e}")


def get_milvus_client():
    """Get singleton instance of MilvusClient."""
    return MilvusClient()


def get_milvus_connection():
    """Get a connected Milvus collection."""
    client = get_milvus_client()
    return client.get_collection()