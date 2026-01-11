"""
Unit tests for FAISS vector store.
"""
import pytest
import numpy as np
from pathlib import Path
from src.vector_store.faiss_store import FAISSVectorStore


def test_vector_store_initialization():
    """Test vector store initialization"""
    store = FAISSVectorStore(dimension=384)
    assert store.dimension == 384
    assert store.size == 0


def test_add_documents():
    """Test adding documents to vector store"""
    store = FAISSVectorStore(dimension=384)

    documents = ["doc1", "doc2", "doc3"]
    embeddings = np.random.rand(3, 384).astype(np.float32)

    store.add_documents(documents, embeddings)

    assert store.size == 3
    assert len(store.documents) == 3


def test_search():
    """Test similarity search"""
    store = FAISSVectorStore(dimension=384)

    documents = ["doc1", "doc2", "doc3"]
    embeddings = np.random.rand(3, 384).astype(np.float32)

    store.add_documents(documents, embeddings)

    query_embedding = np.random.rand(384).astype(np.float32)
    results = store.search(query_embedding, top_k=2)

    assert len(results) <= 2
    assert all("document" in r for r in results)
    assert all("similarity_score" in r for r in results)


def test_dimension_mismatch():
    """Test that dimension mismatch raises an error"""
    store = FAISSVectorStore(dimension=384)

    documents = ["doc1"]
    embeddings = np.random.rand(1, 128).astype(np.float32)  # Wrong dimension

    with pytest.raises(ValueError, match="Embedding dimension"):
        store.add_documents(documents, embeddings)


def test_save_and_load(tmp_path):
    """Test saving and loading vector store"""
    index_path = tmp_path / "test_index.index"
    metadata_path = tmp_path / "test_metadata.pkl"

    # Create and populate store
    store = FAISSVectorStore(
        dimension=384,
        index_path=index_path,
        metadata_path=metadata_path
    )

    documents = ["doc1", "doc2"]
    embeddings = np.random.rand(2, 384).astype(np.float32)
    store.add_documents(documents, embeddings)

    # Save
    store.save()

    # Load into new store
    new_store = FAISSVectorStore(
        dimension=384,
        index_path=index_path,
        metadata_path=metadata_path
    )
    loaded = new_store.load()

    assert loaded is True
    assert new_store.size == 2
    assert new_store.documents == documents
