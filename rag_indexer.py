import os
import chromadb
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter

KNOWLEDGE_FILE = "knowledge_base.txt"
DB_FOLDER = "chroma_db"
COLLECTION_NAME = "polytech_docs"

print("Загружаю модель эмбеддингов...")
model = SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')

def create_database():
    with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as f:
        full_text = f.read()

    # Режем текст на куски по 800 символов
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = text_splitter.split_text(full_text)

    client = chromadb.PersistentClient(path=DB_FOLDER)
    try:
        client.delete_collection(name=COLLECTION_NAME)
    except Exception:
        pass
        
    collection = client.create_collection(name=COLLECTION_NAME)

    print(f"Сохраняю {len(chunks)} кусков в базу...")
    for i, chunk in enumerate(chunks):
        embedding = model.encode(chunk).tolist()
        collection.add(embeddings=[embedding], documents=[chunk], ids=[f"doc_{i}"])
    print("База знаний создана!")

def search_context(user_question: str, n_results: int = 3) -> str:
    client = chromadb.PersistentClient(path=DB_FOLDER)
    collection = client.get_collection(name=COLLECTION_NAME)
    query_embedding = model.encode(user_question).tolist()
    results = collection.query(query_embeddings=[query_embedding], n_results=n_results)
    if results['documents'] and results['documents'][0]:
        return "\n\n".join(results['documents'][0])
    return ""

if __name__ == "__main__":
    create_database()