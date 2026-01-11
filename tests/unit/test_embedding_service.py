"""
Unit tests for embedding service.
"""
import pytest
import numpy as np
from src.embeddings.embedding_service import EmbeddingService


@pytest.fixture
def embedding_service():
    """Create an embedding service instance"""
    return EmbeddingService()


def test_embed_text(embedding_service):
    """Test single text embedding"""
    text = "This is a test sentence."
    embedding = embedding_service.embed_text(text)

    assert isinstance(embedding, np.ndarray)
    assert embedding.shape[0] == embedding_service.dimension
    assert not np.all(embedding == 0)


def test_embed_empty_text(embedding_service):
    """Test embedding empty text"""
    embedding = embedding_service.embed_text("")

    assert isinstance(embedding, np.ndarray)
    assert embedding.shape[0] == embedding_service.dimension
    assert np.all(embedding == 0)


def test_embed_batch(embedding_service):
    """Test batch embedding"""
    texts = ["Text 1", "Text 2", "Text 3"]
    embeddings = embedding_service.embed_batch(texts, show_progress=False)

    assert isinstance(embeddings, np.ndarray)
    assert embeddings.shape == (3, embedding_service.dimension)


def test_compute_similarity(embedding_service):
    """Test similarity computation"""
    emb1 = embedding_service.embed_text("The quick brown fox")
    emb2 = embedding_service.embed_text("The quick brown fox")
    emb3 = embedding_service.embed_text("Completely different text")

    # Similar texts should have high similarity
    sim_same = embedding_service.compute_similarity(emb1, emb2)
    assert sim_same > 0.99

    # Different texts should have lower similarity
    sim_diff = embedding_service.compute_similarity(emb1, emb3)
    assert sim_diff < sim_same
