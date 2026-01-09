from src.chunking.chunking import chunk_documents

with open('/Users/nitishkumar/Documents/conversestional_ai/src/chunking/test_document.txt', 'r') as f:
    document = f.read()

chunks = chunk_documents([document], chunk_size=50, overlap=0.2)

for chunk in chunks:
    print(chunk)
    print('-' * 50)