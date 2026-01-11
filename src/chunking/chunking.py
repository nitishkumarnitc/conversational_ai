from langchain.text_splitter import CharacterTextSplitter

def chunk_documents(documents, chunk_size=512, overlap=0.5):
    """
    Chunk a collection of documents into smaller segments using LangChain.

    Args:
        documents (list[str]): A list of document texts.
        chunk_size (int): The maximum size of each chunk in tokens.
        overlap (float): The fraction of overlap between adjacent chunks.

    Returns:
        list[str]: A list of document chunks.
    """
    text_splitter = CharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=int(chunk_size * overlap),
        separator=" "
    )
    chunks = []
    for doc in documents:
        chunks.extend(text_splitter.split_text(doc))
    return chunks