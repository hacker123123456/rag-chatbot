# RAG Chatbot

A local Retrieval-Augmented Generation (RAG) chatbot that answers
questions using uploaded documents, semantic search and a locally
running large language model.

Developed as a Semester 7 Information Storage and Retrieval (ISR)
project.

## Features

- Document upload and text extraction
- PDF, DOCX and TXT document support
- Semantic search using sentence embeddings
- FAISS vector indexing and retrieval
- Local LLM inference using Ollama
- Source references and retrieval similarity scores
- Conversation memory
- Document management
- Grounded responses based on retrieved information
- React-based user interface

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Embeddings | all-MiniLM-L6-v2 |
| Vector Search | FAISS |
| Language Model | Llama 3.2 3B |
| Local Inference | Ollama |
| Document Parsing | PyPDF, python-docx |

## System Architecture

    Uploaded Documents
           |
    Text Extraction
           |
    Text Chunking
           |
    Sentence Embeddings
           |
    FAISS Vector Index
           |
    User Question -> Semantic Retrieval
                           |
                    Retrieved Context
                           |
                     Ollama LLM
                           |
                 Answer + Source References

## Getting Started

### Prerequisites

- Python 3.11 recommended
- Node.js 22.12+ or a compatible newer version
- npm
- Ollama

### 1. Clone the repository

    git clone https://github.com/hacker123123456/rag-chatbot.git
    cd rag-chatbot

### 2. Set up the Python environment

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

### 3. Configure the environment

    cp .env.example .env

### 4. Download the local language model

    ollama pull llama3.2:3b

Ensure the Ollama service is running.

### 5. Start the backend

    python -m uvicorn backend.main:app --port 8000

API documentation:

http://localhost:8000/docs

### 6. Start the frontend

In a separate terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173

## Example Usage

A fictional sample document is included at:

    examples/sample-knowledge.txt

Upload and index this document before asking questions.

Example questions:

- Who is the project lead of Project Aurora?
- What is the project budget?
- How many team members are involved?

The chatbot retrieves relevant document chunks and generates
answers using the retrieved context.

## Application Screenshots

### Document-Based Question Answering

![RAG response](docs/screenshots/rag-response.png)

### Source References

![Source references](docs/screenshots/source-reference.png)

## Privacy

Language model inference and vector retrieval run locally.
Uploaded documents, generated vector indexes and environment
secrets are excluded from version control.

Initial model downloads require an internet connection.

## Limitations

- Response quality depends on document quality and retrieval accuracy.
- Retrieval similarity is not an answer-confidence probability.
- Local language models may generate incorrect information.
- Performance depends on available hardware.
- This is an educational prototype, not a production-validated system.

## Author

Aaryan Mhatre

B.Tech Computer Science and Engineering

GitHub: https://github.com/hacker123123456
