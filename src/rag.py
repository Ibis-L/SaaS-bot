import os
from langchain_community.document_loaders import TextLoader
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

def setup_rag():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(current_dir, '..', 'chroma_db')
    embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")
    
    # If the vectorstore already exists, load it directly
    if os.path.exists(db_path) and os.listdir(db_path):
        vectorstore = Chroma(persist_directory=db_path, embedding_function=embeddings)
    else:
        # Load document
        data_path = os.path.join(current_dir, '..', 'data', 'knowledge_base.md')
        loader = TextLoader(data_path)
        documents = loader.load()
        
        # Create persistent ChromaDB
        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            persist_directory=db_path
        )
        
    return vectorstore.as_retriever()
