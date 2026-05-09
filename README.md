#  RAG Platform

## Project Description
 is an advanced Retrieval-Augmented Generation (RAG) platform, combining a chat interface with document indexing capabilities, image uploading, and a robust microservices-oriented backend. The system allows users to upload various document types (PDF, Excel, CSV, text, images), indexes them using a central RAG package (`llm-utils-rag`), and enables AI conversational agents (via LangGraph and Langchain) to answer queries contextually based on user documents.

## Architecture
The system consists of three main components:
1. **Frontend (FE):** React-based Single Page Application providing a chat interface, thread management, and file upload.
2. **Backend (BE):** FastAPI Python backend handling authentication, API endpoints, MinIO (S3) file storage, PostgreSQL database interactions, LangGraph agent workflows, and Kafka messaging for async tasks.
3. **RAG Package (`RAG_package`):** A standalone, installable Python library (`llm-utils-rag`) containing the core logic for text extraction, chunking, embedding generation, vector storage (ChromaDB), and retrieval.

## Tech Stack
| Component | Technologies |
|-----------|--------------|
| **Frontend** | React, Vite, Tailwind CSS, Axios, React Router |
| **Backend** | Python, FastAPI, SQLAlchemy, PostgreSQL, Langchain, LangGraph |
| **Storage & Messaging** | MinIO (S3), Kafka, Redis, ChromaDB |
| **RAG Engine** | OpenAI (GPT models), Sentence Transformers, FAISS/Chroma |

## Setup & Installation Guide

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL
- MinIO
- Redis
- Kafka

### 1. RAG Package Setup
```bash
cd RAG_package/packages/llm-utils-rag
pip install -e .
```

### 2. Backend Setup
```bash
cd BE
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your local credentials and API keys
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup
```bash
cd FE
npm install
# Set VITE_API_URL in .env if not default http://localhost:8000
npm run dev
```

## Environment Variables Reference
Ensure the following variables are configured in `BE/.env` (see `BE/.env.example` for details):
- `DATABASE_URL`: PostgreSQL connection string
- `S3_ENDPOINT_URL`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`: MinIO/S3 credentials
- `REDIS_HOST`, `REDIS_PORT`, `REDIS_PASSWORD`: Redis connection
- `KAFKA_BOOTSTRAP_SERVERS`: Kafka servers
- `OPENAI_API_KEY`: Default fallback OpenAI API key (though users can provide their own via Settings)

## API Endpoints Summary

### Authentication (`/auth`)
- `POST /auth/register`: Create a new user account.
- `POST /auth/login`: Authenticate and receive a JWT token.
- `GET /auth/me`: Get current user profile.
- `PUT /auth/settings`: Update user settings (e.g., OpenAI API Key).

### Chatbot (`/chatbot`)
- `POST /chatbot/threads`: Create a new chat thread.
- `GET /chatbot/threads`: List all user threads.
- `GET /chatbot/threads/{id}/messages`: Retrieve message history for a thread.
- `POST /chatbot/threads/{id}/files`: Upload and index a document into the thread.
- `POST /chatbot/chat/stream`: Send a message and stream the AI response (SSE).

### Image IO (`/io`)
- `POST /io/upload_file`: Upload an image and send to async processing queue.
- `GET /io/list_images`: List user's uploaded images.