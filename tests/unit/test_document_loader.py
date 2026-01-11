"""
Unit tests for document loader.
"""
import pytest
from pathlib import Path
from src.document_processing.loader import DocumentLoader, Document


def test_load_txt_file(tmp_path):
    """Test loading a text file"""
    # Create a temporary text file
    test_file = tmp_path / "test.txt"
    test_content = "This is a test document."
    test_file.write_text(test_content)

    # Load the file
    loader = DocumentLoader()
    doc = loader.load_file(test_file)

    assert isinstance(doc, Document)
    assert doc.content == test_content
    assert doc.metadata["filename"] == "test.txt"
    assert doc.metadata["file_type"] == ".txt"


def test_unsupported_format(tmp_path):
    """Test that unsupported formats raise an error"""
    loader = DocumentLoader()

    # Create a file with unsupported extension
    test_file = tmp_path / "test.xyz"
    test_file.write_text("some content")

    with pytest.raises(ValueError, match="Unsupported file format"):
        loader.load_file(test_file)


def test_file_not_found():
    """Test that non-existent files raise an error"""
    loader = DocumentLoader()

    with pytest.raises(FileNotFoundError):
        loader.load_file(Path("nonexistent.txt"))


def test_load_directory(tmp_path):
    """Test loading multiple files from a directory"""
    # Create test files
    (tmp_path / "test1.txt").write_text("Document 1")
    (tmp_path / "test2.txt").write_text("Document 2")

    # Load directory
    loader = DocumentLoader()
    docs = loader.load_directory(tmp_path, recursive=False)

    assert len(docs) == 2
    assert all(isinstance(doc, Document) for doc in docs)
