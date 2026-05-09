FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y gcc g++ libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY BE/requirements.txt ./BE/
RUN pip install --no-cache-dir -r BE/requirements.txt

# Copy RAG package and install it
COPY RAG_package ./RAG_package
RUN pip install -e ./RAG_package/packages/llm-utils-rag

WORKDIR /app/BE

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
