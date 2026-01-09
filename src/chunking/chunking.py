import math

def chunk_documents(documents, chunk_size=512, overlap=0.5):
    """
    Chunk a collection of documents into smaller segments.

    Args:
        documents (list[str]): A list of document texts.
        chunk_size (int): The maximum size of each chunk in tokens.
        overlap (float): The fraction of overlap between adjacent chunks.

    Returns:
        list[str]: A list of document chunks.
    """
    chunks = []
    for doc in documents:
        tokens = doc.split()
        num_chunks = math.ceil(len(tokens) / (chunk_size * (1 - overlap)))
        chunk_start = 0
        for _ in range(num_chunks):
            chunk_end = min(len(tokens), chunk_start + chunk_size)
            chunks.append(" ".join(tokens[chunk_start:chunk_end]))
            chunk_start = int(chunk_start + chunk_size * (1 - overlap))
    return chunks