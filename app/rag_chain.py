import json
import os
from typing import Any, Dict, List, Optional

from langchain.prompts import PromptTemplate
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

LOCAL_VECTOR_STORE_PATH = os.getenv("LOCAL_VECTOR_STORE_PATH", "chroma_db")
LOCAL_COLLECTION_NAME = os.getenv("LOCAL_COLLECTION_NAME", "code_assistant_local")
LOCAL_EMBEDDING_MODEL = os.getenv(
    "LOCAL_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)

vectorstore = None
_local_embedder = None


CODE_QA_TEMPLATE = """
You are an expert software developer AI assistant. Your role is to answer questions about a codebase.
Use the following context (which consists of code chunks from the codebase) to answer the question.

If the context provides relevant information, use it to give a helpful and detailed answer.
If the context doesn't contain enough information, provide what you can based on the available code and indicate what information is missing.
Only state "Answer not available in the indexed codebase" if the question is completely unrelated to the provided context.

Maintain a professional and helpful tone. When showing code, preserve proper formatting.

QUESTION: {question}

CONTEXT:
{context}

ANSWER:
"""

QA_PROMPT = PromptTemplate.from_template(CODE_QA_TEMPLATE)


def _get_embedding_model():
    global _local_embedder
    if _local_embedder is None:
        print(f"Loading Hugging Face embedding model: {LOCAL_EMBEDDING_MODEL}")
        _local_embedder = HuggingFaceEmbeddings(model_name=LOCAL_EMBEDDING_MODEL)
    return _local_embedder


def initialize_rag_components():
    """Initializes the vector store and sets up RAG components."""
    global vectorstore

    embedding_model = _get_embedding_model()
    vectorstore = Chroma(
        persist_directory=LOCAL_VECTOR_STORE_PATH,
        collection_name=LOCAL_COLLECTION_NAME,
        embedding_function=embedding_model,
    )
    print(f"Vector store loaded from {LOCAL_VECTOR_STORE_PATH} (collection: {LOCAL_COLLECTION_NAME})")


def get_answer(question: str) -> dict:
    """Get answer using vector search with Ollama."""
    global vectorstore

    # Try to initialize if not already done
    if vectorstore is None:
        initialize_rag_components()

    if vectorstore is None:
        return {
            "answer": "The vector store is not initialized. Please check the backend logs.",
            "sources": [],
        }

    try:
        # Simple retrieval without complex RAG chain
        retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
        docs = retriever.get_relevant_documents(question)
        
        # Combine document contents
        context = "\n\n".join([doc.page_content for doc in docs])
        
        # Use Ollama directly
        from .llm_factory import get_llm
        llm = get_llm()
        
        # Create a simple prompt
        prompt = f"""You are an expert software developer AI assistant. Answer the question using the provided code context.

QUESTION: {question}

CONTEXT:
{context}

ANSWER:"""
        
        result = llm.invoke(prompt)
        
        # Format sources
        sources = []
        for doc in docs:
            sources.append({
                "source": doc.metadata.get("source", "unknown"),
                "content": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
            })
        
        return {
            "answer": result.content if hasattr(result, 'content') else str(result),
            "sources": sources,
        }
        
    except Exception as e:
        return {
            "answer": f"Error processing question: {str(e)}",
            "sources": [],
        }


def list_all_document_sources() -> List[Dict[str, Any]]:
    """Lists all document sources in the vector store."""
    global vectorstore
    
    if vectorstore is None:
        initialize_rag_components()
    
    if vectorstore is None:
        return []
    
    try:
        # Get all documents from the collection
        docs = vectorstore._collection.get()
        sources = []
        
        for i, (content, metadata) in enumerate(zip(docs['documents'], docs['metadatas'])):
            sources.append({
                "id": i,
                "source": metadata.get("source", "unknown") if metadata else "unknown",
                "content_preview": content[:200] + "..." if len(content) > 200 else content,
                "metadata": metadata or {}
            })
        
        return sources
    except Exception as e:
        print(f"Error listing documents: {e}")
        return []
