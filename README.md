# RAG AI Assistant
### AI-Powered Document Intelligence System

An intelligent document processing and question-answering application built using **Retrieval-Augmented Generation (RAG)**. The system enables users to upload PDF documents, retrieve relevant information, generate context-aware answers, summarize documents and analyze multiple documents using locally hosted Large Language Models (LLMs).

The application combines semantic search, vector databases and generative AI to provide responses grounded in uploaded document content, along with relevant source references.

---

## Project Overview

Traditional document reading and information retrieval can be time-consuming, particularly when working with lengthy technical documents and multiple PDF files.

The RAG AI Assistant addresses this challenge by combining document processing, semantic retrieval and local LLM-based generation.

Users can interact with their uploaded documents through a conversational interface, retrieve relevant information, compare documents and evaluate retrieval and answer quality.

**Key Highlights**
- Local LLM integration using Ollama.
- Semantic document retrieval using FAISS.
- Context-aware question answering.
- Multi-document analysis.
- Source-grounded responses.
- Conversation management.
- RAG evaluation and analytics.

---

## Key Features

### 1. Multi-Document Intelligence
- Upload and select multiple PDF documents.
- Retrieve relevant information independently from each selected document.
- Compare information across documents.
- Generate structured comparisons covering similarities, differences and important findings.

### 2. Grounded AI Responses and Source Verification
- Generate answers using retrieved document content.
- Display source references with document names and page numbers when available.
- Show supporting passages for retrieved information.
- Handle incomplete, missing or conflicting information.
- Avoid generating unsupported answers when relevant document evidence is unavailable.

### 3. Intelligent Document Summarization
Supports three summarization modes:

- **Quick Summary:** Provides a concise overview.
- **Detailed Summary:** Generates a more comprehensive explanation.
- **Section-wise Summary:** Organizes information according to document sections.

Uses page-aware extraction and a map-reduce summarization approach to process longer documents.

### 4. Contextual Follow-Up Questions
- Generates suggested follow-up questions based on the current response.
- Allows users to continue conversations without repeatedly entering related questions.
- Provides clickable follow-up question suggestions.

### 5. Conversation Context and Memory
- Maintains recent conversational context.
- Supports contextual questions and references to previous messages.
- Uses conversation history to improve follow-up question retrieval.
- Applies configurable conversation history limits to manage local model resources.

### 6. Advanced Chat History and Conversation Management
- Create and switch between conversations.
- Search previous conversations.
- Rename and delete conversations.
- Export conversations as PDF or TXT.
- Restore previous conversations and messages.
- Maintain conversation ordering based on recent activity.

### 7. RAG Evaluation and Answer Quality Analytics
Provides an evaluation dashboard to assess retrieval and response performance.

**Retrieval Metrics**
- Precision@K
- Recall@K
- Mean Reciprocal Rank (MRR)

**Answer and Grounding Metrics**
- Token-overlap F1-based answer quality score.
- Grounding classification:
  - Supported
  - Partially Supported
  - Unsupported
  - Correct Refusal
- Response time measurement.

Additional capabilities:
- Create and manage evaluation questions.
- Run evaluation datasets.
- View individual evaluation results.
- Analyze aggregate evaluation performance through dashboard visualizations.

*Note: Answer-quality and grounding scores use heuristic-based methods. They are useful for evaluation but do not independently establish factual correctness.*

---

## System Architecture

The application follows a Retrieval-Augmented Generation architecture.

```text
             USER
               |
               v
       React Frontend
               |
               v
         FastAPI Backend
               |
               v
        PDF Processing
               |
               v
       Text Extraction
               |
               v
        Text Chunking
               |
               v
     Sentence Transformers
        (Embeddings)
               |
               v
          FAISS Index
               |
               v
       Semantic Retrieval
               |
               v
      Relevant Documents
               |
               v
       Context Formation
               |
               v
       Ollama - Qwen2.5
               |
               v
      Grounded AI Response
               |
               v
       Source References
               |
               v
          USER
```

### Architecture Components

| Component | Responsibility |
|---|---|
| React | User interface and document interaction |
| FastAPI | Backend API and application logic |
| LangChain | Document processing and RAG integration |
| Sentence Transformers | Text embedding generation |
| FAISS | Vector similarity search |
| Ollama | Local LLM execution |
| Qwen2.5-3B | Response generation |
| SQLite | Persistent application and conversation data |

---

## Technology Stack

### Frontend
- React.js
- Vite
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- LangChain
- SQLite

### AI and Machine Learning
- Retrieval-Augmented Generation (RAG)
- Ollama
- Qwen2.5-3B
- Sentence Transformers
- all-MiniLM-L6-v2

### Vector Database
- FAISS (Facebook AI Similarity Search)

### Development Tools
- Visual Studio Code
- Git
- GitHub
- npm
- Pytest

---

## Installation and Setup

### Prerequisites

Install the following tools before running the application:

- Python
- Node.js and npm
- Ollama
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Inba482/rag-ai-assistant.git

cd rag-ai-assistant
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

Start the FastAPI server:

```bash
uvicorn app.main:app --reload
```

Backend API:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Ensure the frontend environment configuration contains:

```env
VITE_API_URL=http://127.0.0.1:8000/api
```

Start the development server:

```bash
npm run dev
```

Frontend application:

```text
http://localhost:5173
```

### 4. Local LLM Setup

Install and start Ollama.

Download the configured model:

```bash
ollama pull qwen2.5:3b
```

Ensure Ollama is running locally before interacting with the application.

The application uses Qwen2.5-3B for local response generation.

---

## Evaluation and Testing

The project includes an automated testing suite for backend functionality and API operations.

### Backend Testing

Run:

```bash
pytest app/tests/test_api.py
```

### Frontend Build Verification

Navigate to the frontend directory and run:

```bash
npm run build
```

### Evaluation Dashboard

The evaluation module measures:
- Retrieval relevance.
- Retrieval ranking.
- Answer similarity against reference answers.
- Grounding classification.
- Response execution time.

These metrics provide measurable insights into the behavior of the RAG pipeline.

**Evaluation limitation:** Precision, Recall and MRR depend on relevance labels. The answer-quality score uses token overlap, while grounding classification uses heuristic checks. These metrics should not be interpreted as a guarantee of factual accuracy.

---

## Data Storage

The application uses local storage for persistent data.

| Storage | Purpose |
|---|---|
| SQLite | Document records and conversation history |
| FAISS | Vector embeddings and similarity search index |
| PDF Storage | Uploaded document files |
| Ollama | Local LLM execution |

Uploaded documents, vector indexes and conversation records are maintained locally.

---

## Project Structure

```text
rag-ai-assistant/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── rag/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── data/
│   │   │   ├── documents/
│   │   │   └── vector_store/
│   │   ├── tests/
│   │   └── main.py
│   │
│   ├── requirements.txt
│   └── venv/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── ...
│   │
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

*This is a conceptual overview of the project structure; individual filenames and folders may vary.*

---

## Applications and Use Cases

- Research paper analysis.
- Academic document understanding.
- Technical documentation analysis.
- Multi-document comparison.
- Knowledge retrieval from PDF collections.
- Conversational document assistance.
- Document summarization.

---

## Current Limitations

- Response generation speed depends on local hardware and model configuration.
- Large documents can require significant processing time during summarization.
- Answer quality depends on document extraction, chunking and retrieval relevance.
- Grounding and answer-quality metrics are heuristic-based rather than independent factual verification.
- Conversation memory is limited to a configurable number of recent turns.
- Page references may be unavailable for older documents without page metadata.

---

## Future Enhancements

- Improved retrieval using hybrid search and reranking.
- Support for additional document formats.
- Advanced evaluation using independent LLM-as-a-judge methods.
- Improved response optimization for larger document collections.
- Enhanced visualization of retrieval and evaluation performance.
- Deployment for broader user access.

---

## Project Information

**Project Name:** RAG AI Assistant – AI-Powered Document Intelligence System

**Category:** Artificial Intelligence / Machine Learning / Full-Stack Development

**Core Concepts:** Retrieval-Augmented Generation, Natural Language Processing, Semantic Search, Vector Embeddings and Large Language Models.

**Repository:**  
https://github.com/Inba482/rag-ai-assistant

---

## Acknowledgements

This project was developed as an exploration of Retrieval-Augmented Generation, local Large Language Models, semantic search and full-stack application development.

---
