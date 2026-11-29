# 🚀 A1 Startup Strategy Advisor (Multi-Agent System)

[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github)](https://github.com/MaryamArif85/AI-Startup-Advisor)
[![Streamlit App](https://img.shields.io/badge/Streamlit-Live%20App-FF4B4B?style=for-the-badge&logo=streamlit)](https://ai-startup-advisor-3r8r7ohdch8zpphh8zqeqe.streamlit.app/)

An AI-powered startup strategy advisory system built with **LangGraph**, **Streamlit**, **ChromaDB**, and **ReportLab**. The system orchestrates **6 specialized AI agents** over a shared Pydantic state (`AdvisorState`) to validate startup concepts, perform RAG-grounded market research, run competitor and SWOT analyses, design business models, project financial break-even horizons, and generate investor pitch summaries with downloadable Markdown and PDF reports.

- **GitHub Repository:** ` https://github.com/MaryamArif85/AI-Startup-Advisor`
- **Live Streamlit App:** `https://ai-startup-advisor-3r8r7ohdch8zpphh8zqeqe.streamlit.app/`

---

## 🌟 Key Features

- **Multi-Agent Orchestration (LangGraph):** 6 sequential agent nodes (`idea_validation`, `market_research`, `competitor_analysis`, `business_model`, `financial_planning`, `investor_pitch`) plus a `report_compilation` synthesis node sharing a unified `AdvisorState`.
- **Data Grounding with RAG (ChromaDB + HuggingFace):** Market research retrieves relevant industry benchmarks using local CPU embeddings (`sentence-transformers/all-MiniLM-L6-v2`) and persistent ChromaDB storage (`./chroma_db`).
- **Human-in-the-Loop Governance:** Compiled with `MemorySaver` and `interrupt_before=["report_compilation"]` so founders can review agent outputs across 6 dashboard tabs before approving final report compilation.
- **Two-Key Groq Rotation & Clean Limit Handling:** Supports rotating across up to two configured Groq API keys (`GROQ_API_KEY_1` and `GROQ_API_KEY_2`, with fallback to `GROQ_API_KEY`) on rate/token limits or transient errors, surfacing a clean `"hit token limit"` notice instead of raw tracebacks.
- **Publication-Quality PDF & Markdown Export:** Generates formatted Markdown briefs and in-memory multi-page PDF reports via ReportLab with custom typography, summary KPI tables, and running headers/footers.

---

## 📸 Application Screenshots

### Streamlit Interface & Startup Idea Input
![Multi-Agent Advisor UI](images/Multi-Agent-Advisor-UI.png)

### Multi-Agent Execution & Intelligence Dashboard
![Agent Dashboard Output 1](images/output-1.png)

### Detailed Agent Insights & Founder Approval Gate
![Agent Dashboard Output 2](images/output-2.png)

### Final Strategy Report & Export
![Final Report Output 3](images/output-3.png)

---

## 🛠️ Tech Stack

| Domain | Technology / Library |
| :--- | :--- |
| Agent Orchestration | LangGraph, LangChain-Core |
| LLM Inference | Groq (`openai/gpt-oss-120b` via `langchain-groq`) |
| Vector Store & Embeddings | ChromaDB (`langchain-chroma`), HuggingFace Embeddings (`sentence-transformers/all-MiniLM-L6-v2`) |
| Structured Schemas | Pydantic v2 |
| Frontend UI & Data | Streamlit, Pandas |
| Document Generation | ReportLab |

---

## 📁 Repository Directory Structure

```text
A1-Startup-Advisor/
├── images/
│   ├── Multi-Agent-Advisor-UI.png
│   ├── output-1.png
│   ├── output-2.png
│   └── output-3.png
├── chroma_db/              # Persistent ChromaDB vector store (created on seed/run)
├── venv/                   # Python virtual environment
├── .env                    # API keys & environment configuration
├── .env.example            # Example environment variable template
├── .gitignore              # Git ignore rules
├── app.py                  # Optional/legacy API module
├── graph.py                # LangGraph StateGraph assembly, MemorySaver & interrupt breakpoint
├── nodes.py                # 6 agent nodes, key rotation, RAG lookup & report compilation
├── pdf_generator.py        # ReportLab in-memory PDF report generator
├── rag_store.py            # ChromaDB initialization, auto-seeding & similarity search
├── README.md               # Project documentation
├── requirements.txt        # Python dependencies
├── schemas.py              # Pydantic output schemas & AdvisorState model
├── seed_rag_data.py        # Benchmark dataset seeding script
└── streamlit_app.py        # Streamlit dashboard, approval gate & MD/PDF export UI
```

---

## ⚡ Quick Start & Installation

### 1. Prerequisites
- Python 3.10+ installed
- At least one valid Groq API key (`GROQ_API_KEY_1` / `GROQ_API_KEY_2`)

### 2. Clone Repository & Set Up Virtual Environment
```bash
git clone https://github.com/MaryamArif85/AI-Startup-Advisor
cd A1-Startup-Advisor

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the project root with your Groq API keys (supporting up to two keys in rotation):

```env
GROQ_API_KEY_1=gsk_your_first_groq_api_key_here
GROQ_API_KEY_2=gsk_your_second_groq_api_key_here
```

### 5. Seed ChromaDB Benchmark Vector Store
Index the starter market research benchmarks into `./chroma_db`:

```bash
python seed_rag_data.py
```

---

## 🚀 Running the Application

Start the Streamlit application from the project root:

```bash
streamlit run streamlit_app.py
```

- **Local Web Application UI:** `http://localhost:8501`
- **Live Deployed App:** `https://ai-startup-advisor-3r8r7ohdch8zpphh8zqeqe.streamlit.app/`

### Workflow Overview
1. **Enter or Select an Idea:** Pick a sample startup concept or enter a custom startup idea and optional target audience.
2. **Run Multi-Agent Analysis:** LangGraph executes `idea_validation`, `market_research` (with ChromaDB RAG context), `competitor_analysis`, `business_model`, `financial_planning`, and `investor_pitch`, then pauses before `report_compilation`.
3. **Review & Approve:** Inspect results across the 6 dashboard tabs and click **Approve & Synthesize Report** to run `report_compilation`.
4. **Export Deliverables:** Download the generated strategy brief as `.md` or export a formatted `.pdf` report.
