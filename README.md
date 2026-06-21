# AI-Powered Investor Intelligence Platform

An end-to-end intelligence platform for digesting unstructured corporate financial reports (10-K, 10-Q PDFs), extracting key performance indicators (KPIs), indexing text for semantic retrieval, and enabling conversational financial analysis.

---

## 1. Problem Statement
Analyzing unstructured corporate financial filings (e.g., 10-Ks) is manual, labor-intensive, and prone to error. Crucial challenges include:
* **Unstructured Data Extraction:** Parsing mixed text, table formats, and scanned image regions from large PDF documents.
* **Vector Store Ingestion Latency:** Index updates in cloud vector stores (like Azure AI Search) are asynchronous and subject to indexing lag. Downstream extraction pipelines querying the vector store immediately after upload receive incomplete contexts, resulting in empty/`null` database records.
* **Embedding Context Windows:** Fixed-dimension token limitations (e.g., 512 tokens on legacy NIM models) cause API validation crashes when chunk blocks contain large amounts of formatted text or tables.
* **Schema Key Mismatch on Fallback:** Non-structured LLM completions fall back to varying casing formats (e.g., snake_case), which are silently dropped by Pydantic models mapping strictly to capitalized aliases.

---

## 2. Setup Guide

### Prerequisites
* Python 3.10+
* PostgreSQL Database
* Azure AI Search Service
* Azure OpenAI & NVIDIA NIM API keys

### Installation
1. **Clone the Repository & Navigate:**
   ```bash
   git clone <repository-url>
   cd AI-Powered-Investor-Intelligence-Platform
   ```

2. **Establish a Virtual Environment:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Create a `.env` file in the root directory:
   ```ini
   # Azure AI Search
   AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
   AZURE_SEARCH_API_KEY=your-search-api-key
   AZURE_SEARCH_INDEX_NAME=investor-intelligence

   # Azure OpenAI
   AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
   AZURE_OPENAI_API_KEY=your-openai-api-key
   AZURE_OPENAI_API_VERSION=2024-12-01-preview
   AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-5.4
   AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-ada-002
   AZURE_OPENAI_API_EMBEDDING_VERSION=2023-05-15

   # NVIDIA NIM
   NVIDIA_EMBEDDING_ENDPOINT=https://integrate.api.nvidia.com/v1
   NVIDIA_EMBEDDING_MODEL=nvidia/llama-nemotron-embed-1b-v2
   NVIDIA_API_KEY=your-nvidia-api-key
   USE_NVIDIA_EMBEDDINGS=true

   # PostgreSQL
   POSTGRES_HOST=localhost
   POSTGRES_PORT=5432
   POSTGRES_USER=postgres
   POSTGRES_PASSWORD=your-password
   POSTGRES_DATABASE=investor_intelligence
   POSTGRES_SSLMODE=disable
   ```

4. **Start the Application:**
   ```bash
   python main.py
   ```
   Access the dashboard at `http://localhost:8000`.

---

## 3. Input & Output

### Input
* **Files:** Financial filings in PDF format (e.g., `2024_Apple.pdf`, `2024_Tesla.pdf`) uploaded via the sidebar.
* **Conversations:** Natural language questions typed into the chat interface (e.g., "Which company has more growth over the course of 2024?").

### Output
* **DB Records:** Extracted and validated financial KPIs persisted to PostgreSQL database rows.
* **Vector Store Chunks:** 1536-dimensional searchable embeddings indexed in Azure AI Search.
* **Interface Displays:** Glassmorphic dark dashboard visualizing compared metrics and a markdown-parsed AI Chat panel.

---

## 4. Solution
* **Dynamic Matryoshka Embeddings:** Configures `nvidia/llama-nemotron-embed-1b-v2` with server-side truncation (`truncate="END"`) and dynamic output dimensions (`1536`) using Matryoshka learning to match the Azure Search index parameters.
* **In-Memory Context Passing:** Forwards full markdown content directly to the LLM extraction step, bypassing indexing lag.
* **Casing & Alias Reconciliation:** Configures `populate_by_name = True` on the Pydantic models to accept both property names (snake_case) and aliases.
* **Empty Chunk Protection:** Filters out empty/whitespace-only chunks during upload to prevent API validation crashes.
* **GSAP loading timeline:** Coordinated GSAP-driven loading transitions that show a progress bar and step checklist, keeping the page interactive during ingestion.

---

## 5. Ingestion Workflow
```mermaid
graph TD
    A[Upload PDF filename: YYYY_Company.pdf] --> B[Convert PDF to Markdown via PyMuPDF4LLM]
    B --> C[Evaluate Page OCR Worthiness]
    C -- Scanned Pages --> D[Run Tesseract OCR]
    C -- Digital Pages --> E[Extract Text Directly]
    D & E --> F[Create Semantic Chunks]
    F --> G[Generate 1536-dim Embeddings via Llama-Nemotron]
    G --> H[Upload Chunks to Azure AI Search]
    F --> I[Assemble In-Memory Context]
    I --> J[Run KPI Extraction via Azure OpenAI]
    J --> K[Validate JSON output using Pydantic FinancialMetrics]
    K --> L[Persist Metrics in PostgreSQL]
    H & L --> M[GSAP Ingestion Loader success, Refresh Dashboard]
```
1. **Document Conversion:** Parses PDF to Markdown with selective Tesseract OCR fallback on scanned pages.
2. **Indexing:** Semantic chunks are filtered for empty strings, embedded into 1536-dimensional vectors, and sent to Azure AI Search.
3. **Extraction & Database Save:** Full markdown content is extracted into structured JSON using strict schema injection, validated with Pydantic, and saved to PostgreSQL.
4. **Visual Reload:** Dashboard reloads to fetch the latest company/year metrics, while GSAP triggers smooth state transitions.
