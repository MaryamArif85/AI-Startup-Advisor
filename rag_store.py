import os
import logging
from typing import List
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

logger = logging.getLogger("startup_advisor_rag")

CHROMA_PERSIST_DIR = "./chroma_db"
COLLECTION_NAME = "market_benchmarks"

# 100% Free Local Embeddings (Runs on CPU, no API key required)
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

# Benchmark documents for automatic seeding on fresh deployments
BENCHMARK_DOCUMENTS = [
    Document(
        page_content="B2B SaaS Legal Tech Market Analysis (2025): Total addressable market for legal automation software in North America estimated at $12.4B with a 14.2% CAGR. SMB law firms (1-10 attorneys) represent $3.1B SAM.",
        metadata={"source": "Gartner Legal Tech Survey 2025", "category": "LegalTech"}
    ),
    Document(
        page_content="AI Productivity Tools Monetization Metrics: Average ARR for early-stage B2B AI copilots ranges from $15/user/month to $99/seat/month. Average customer acquisition cost (CAC) for SMB tech is $450 with 14-month payback.",
        metadata={"source": "SaaS Benchmarks Q1 2025", "category": "AI/SaaS"}
    ),
    Document(
        page_content="Healthcare Workflow Automation: HealthTech SAM for clinical workflow tools is estimated at $8.7B. Key adoption barriers include HIPAA compliance overhead, legacy EMR integration, and long sales cycles (6-9 months).",
        metadata={"source": "HealthTech Market Monitor", "category": "HealthTech"}
    ),
    Document(
        page_content="E-commerce Analytics & Personalization: Global SOM for Shopify app ecosystem plugins averages $1.2B. Key trends include zero-party data collection and automated AI ad creative generation.",
        metadata={"source": "E-Commerce Tech Trends 2025", "category": "E-commerce"}
    )
]

def auto_seed_database(vector_store: Chroma):
    """Populates ChromaDB with initial market research benchmarks if empty."""
    logger.info("Auto-seeding ChromaDB with initial benchmark documents...")
    try:
        vector_store.add_documents(BENCHMARK_DOCUMENTS)
        logger.info(f"Successfully auto-seeded {len(BENCHMARK_DOCUMENTS)} benchmark documents!")
    except Exception as e:
        logger.error(f"Failed to auto-seed ChromaDB: {e}")

def get_vector_store() -> Chroma:
    """
    Returns persistent Chroma vector store instance.
    Automatically seeds benchmark data if directory does not exist or collection is empty.
    """
    db_exists = os.path.exists(CHROMA_PERSIST_DIR)
    
    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_PERSIST_DIR
    )
    
    # Check if database needs auto-seeding
    try:
        if not db_exists or len(vector_store.get()["ids"]) == 0:
            auto_seed_database(vector_store)
    except Exception as e:
        logger.warning(f"Auto-seeding check encountered an issue: {e}. Retrying seed...")
        auto_seed_database(vector_store)
        
    return vector_store

def query_market_knowledge(query: str, top_k: int = 3) -> str:
    """Queries ChromaDB for relevant market research context."""
    try:
        vector_store = get_vector_store()
        results: List[Document] = vector_store.similarity_search(query, k=top_k)
        
        if not results:
            return "No prior market benchmark documents available."

        formatted_context = []
        for idx, doc in enumerate(results, 1):
            source = doc.metadata.get("source", "Industry Benchmark")
            formatted_context.append(f"--- Benchmark [{idx}] ({source}) ---\n{doc.page_content}")
            
        return "\n\n".join(formatted_context)
    except Exception as e:
        logger.error(f"ChromaDB Query Error: {e}")
        return "Market benchmark RAG store query failed."
