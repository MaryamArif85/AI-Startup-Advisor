from langchain_core.documents import Document
from rag_store import get_vector_store

def seed_database():
    """Seeds ChromaDB with initial market research and industry benchmark data."""
    print("Seeding ChromaDB with market research benchmarks...")

    benchmark_docs = [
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

    vector_store = get_vector_store()
    vector_store.add_documents(benchmark_docs)
    print(f"Successfully indexed {len(benchmark_docs)} benchmark documents into ChromaDB!")

if __name__ == "__main__":
    seed_database()