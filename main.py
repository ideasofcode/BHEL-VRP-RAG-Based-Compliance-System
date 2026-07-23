"""
BHEL Vendor Rating & Classification — FastAPI Backend
=====================================================

Data layer and future ML/RAG orchestration hub for the BHEL VRP dashboard.
Serves raw vendor seed data to the React frontend and exposes endpoints for 
agentic compliance analysis, predictive scoring, and Retrieval-Augmented 
Generation (RAG) over vendor compliance documents.

Run:
    uvicorn main:app --reload
"""

from __future__ import annotations

import os
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import chromadb
from sentence_transformers import SentenceTransformer
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables (API keys)
load_dotenv()

# Initialize Gemini
if "GEMINI_API_KEY" in os.environ:
    genai.configure(api_key=os.environ["GEMINI_API_KEY"])

# Initialize Local Embedding Model
try:
    print("Loading local embedding model...")
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
except Exception as e:
    print(f"Warning: Could not load embedding model: {e}")
    embedding_model = None

# Initialize ChromaDB Vector Store
try:
    chroma_client = chromadb.PersistentClient(path="./chroma_db")
    doc_collection = chroma_client.get_or_create_collection(name="vendor_docs")
except Exception as e:
    print(f"Warning: Could not initialize ChromaDB: {e}")
    doc_collection = None


# ─────────────────────── APP SETUP ───────────────────────

app = FastAPI(
    title="BHEL VRP API",
    description="Backend API for the BHEL Vendor Rating & Classification Management System",
    version="0.2.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────── PYDANTIC SCHEMAS ───────────────────────

class RawVendor(BaseModel):
    sln: int = Field(..., description="Serial number within the department list")
    vCode: str = Field(..., description="Unique vendor code identifier")
    name: str = Field(..., description="Official vendor name")
    city: str = Field(..., description="Primary city of operation")
    country: str = Field(..., description="Country of origin")
    dept: str = Field(..., description="Department code (EM, TUR, FAB, SER, CN, BOI)")

class VendorsResponse(BaseModel):
    count: int
    vendors: list[RawVendor]

# Document Ingestion Schemas
class DocumentIngestRequest(BaseModel):
    doc_name: str = Field(..., description="Name of the document (e.g. Q3 Audit Report)")
    text: str = Field(..., description="Full text content of the document")

class DocumentIngestResponse(BaseModel):
    v_code: str
    doc_name: str
    chunks_indexed: int
    timestamp: str

# RAG Chat Schemas
class ChatRequest(BaseModel):
    query: str = Field(..., description="Natural language question about the vendor")
    top_k: int = Field(default=3, description="Number of document chunks to retrieve")

class ChatCitation(BaseModel):
    source: str
    snippet: str

class ChatResponse(BaseModel):
    v_code: str
    query: str
    answer: str
    citations: list[ChatCitation]
    timestamp: str

class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1)
    analysis_type: str = Field(default="compliance")

class AnalyzeResponse(BaseModel):
    v_code: str
    analysis_type: str
    scores: dict = Field(default_factory=dict)
    risk_flags: list[str] = Field(default_factory=list)
    summary: str = ""
    model_version: str = "stub-v0"
    timestamp: str = ""

class PredictResponse(BaseModel):
    v_code: str
    current_quarter: str = ""
    predictions: list[dict] = Field(default_factory=list)
    model_version: str = "stub-v0"
    timestamp: str = ""


# ─────────────────────── DATA LOADING ───────────────────────

SEED_DATA_PATH = Path(__file__).parent / "seed_data.json"

def load_seed_data() -> list[dict]:
    if not SEED_DATA_PATH.exists():
        raise FileNotFoundError(f"seed_data.json not found at {SEED_DATA_PATH}.")
    with open(SEED_DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

RAW_VENDORS: list[dict] = load_seed_data()
VENDOR_CODES: set[str] = {v["vCode"] for v in RAW_VENDORS}

def _validate_v_code(v_code: str) -> None:
    if v_code not in VENDOR_CODES:
        raise HTTPException(
            status_code=404,
            detail=f"Vendor with code '{v_code}' not found in the dataset.",
        )


# ─────────────────────── CORE ENDPOINTS ───────────────────────

from fastapi.responses import FileResponse

@app.get("/")
def serve_index():
    """Serve the React frontend directly from the root URL."""
    return FileResponse("index.html")

@app.get("/Bhel logo.jpg")
def serve_logo():
    """Serve the BHEL logo image."""
    return FileResponse("Bhel logo.jpg")

@app.get("/world-map.svg")
def serve_world_map():
    """Serve the world map SVG image."""
    return FileResponse("world-map.svg")

@app.get("/api/health", tags=["System"])
async def health_check():
    return {
        "status": "ok",
        "vendor_count": len(RAW_VENDORS),
        "chromadb_ready": doc_collection is not None,
        "embedding_model_ready": embedding_model is not None,
        "timestamp": datetime.utcnow().isoformat(),
    }

@app.get("/api/vendors", response_model=VendorsResponse, tags=["Vendors"])
async def get_vendors():
    return VendorsResponse(
        count=len(RAW_VENDORS),
        vendors=[RawVendor(**v) for v in RAW_VENDORS],
    )


# ─────────────────────── RAG ENDPOINTS ───────────────────────

def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Simple character-based chunking."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks

@app.post("/api/vendors/{v_code}/documents", response_model=DocumentIngestResponse, tags=["Document Vault"])
async def ingest_document(v_code: str, request: DocumentIngestRequest):
    """
    Ingest a text document into the local ChromaDB vector store.
    Chunks the text and generates embeddings via sentence-transformers.
    """
    _validate_v_code(v_code)
    
    if doc_collection is None or embedding_model is None:
        raise HTTPException(status_code=500, detail="Vector store or embedding model not initialized.")

    chunks = _chunk_text(request.text)
    
    # Generate embeddings
    embeddings = embedding_model.encode(chunks).tolist()
    
    # Generate IDs and Metadata
    ids = [f"{v_code}-{uuid.uuid4()}" for _ in chunks]
    metadatas = [{"v_code": v_code, "doc_name": request.doc_name, "snippet": chunk} for chunk in chunks]
    
    # Store in ChromaDB
    doc_collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=chunks,
        metadatas=metadatas
    )

    return DocumentIngestResponse(
        v_code=v_code,
        doc_name=request.doc_name,
        chunks_indexed=len(chunks),
        timestamp=datetime.utcnow().isoformat()
    )


@app.post("/api/vendors/{v_code}/chat", response_model=ChatResponse, tags=["Document Vault"])
async def chat_with_vendor_docs(v_code: str, request: ChatRequest):
    """
    Query the vendor's Document Vault using natural language.
    Retrieves chunks via ChromaDB and generates a structured answer via Gemini.
    """
    _validate_v_code(v_code)
    
    if doc_collection is None or embedding_model is None:
        raise HTTPException(status_code=500, detail="Vector store or embedding model not initialized.")
    
    if "GEMINI_API_KEY" not in os.environ:
         raise HTTPException(status_code=500, detail="GEMINI_API_KEY not configured.")

    # 1. Embed Query and Retrieve
    query_embedding = embedding_model.encode(request.query).tolist()
    
    results = doc_collection.query(
        query_embeddings=[query_embedding],
        n_results=request.top_k,
        where={"v_code": v_code}
    )
    
    retrieved_chunks = results["documents"][0] if results["documents"] else []
    retrieved_metadatas = results["metadatas"][0] if results["metadatas"] else []

    if not retrieved_chunks:
        return ChatResponse(
            v_code=v_code,
            query=request.query,
            answer="No relevant documents found in the vault for this vendor.",
            citations=[],
            timestamp=datetime.utcnow().isoformat()
        )

    # 2. Build Context for LLM
    context_text = ""
    for idx, (chunk, meta) in enumerate(zip(retrieved_chunks, retrieved_metadatas)):
        context_text += f"\n--- Source {idx+1}: {meta['doc_name']} ---\n{chunk}\n"

    # 3. Generate structured response with Gemini using Structured Outputs
    prompt = f"""
    You are an AI assistant helping a procurement manager analyze vendor compliance documents.
    Answer the user's query based ONLY on the provided context. If you don't know the answer 
    based on the context, state that clearly.
    
    Context:
    {context_text}
    
    Query: {request.query}
    
    Return your response strictly adhering to this JSON schema:
    {{
        "answer": "Your detailed answer here.",
        "citations": [
            {{"source": "Name of the source document", "snippet": "A short exact quote from the document supporting your claim"}}
        ]
    }}
    """
    
    model = genai.GenerativeModel('gemini-1.5-flash', generation_config={"response_mime_type": "application/json"})
    
    try:
        response = model.generate_content(prompt)
        response_data = json.loads(response.text)
        
        # Parse into Pydantic models to ensure correctness
        citations = []
        for cit in response_data.get("citations", []):
            citations.append(ChatCitation(source=cit.get("source", ""), snippet=cit.get("snippet", "")))
            
        answer = response_data.get("answer", "Error generating answer.")
        
    except Exception as e:
        print(f"LLM Generation Error: {e}")
        answer = "Sorry, there was an error generating the answer."
        citations = []

    return ChatResponse(
        v_code=v_code,
        query=request.query,
        answer=answer,
        citations=citations,
        timestamp=datetime.utcnow().isoformat()
    )


# ─────────────────────── STUB ENDPOINTS ───────────────────────

@app.post("/api/vendors/{v_code}/analyze", response_model=AnalyzeResponse, tags=["AI/ML"])
async def analyze_vendor(v_code: str, request: AnalyzeRequest):
    _validate_v_code(v_code)
    return AnalyzeResponse(
        v_code=v_code,
        analysis_type=request.analysis_type,
        scores={"Quality": 0, "Delivery": 0, "Cost Stability": 0, "Compliance": 0, "Responsiveness": 0},
        risk_flags=["STUB: No analysis performed — endpoint not yet implemented"],
        summary="[STUB] Integration with LLM pipeline pending.",
        timestamp=datetime.utcnow().isoformat(),
    )

@app.get("/api/vendors/{v_code}/predict", response_model=PredictResponse, tags=["AI/ML"])
async def predict_vendor_scores(v_code: str):
    _validate_v_code(v_code)
    return PredictResponse(
        v_code=v_code,
        current_quarter="Q2 FY25",
        predictions=[
            {"quarter": "Q3 FY25", "predicted_score": 0, "confidence_lower": 0, "confidence_upper": 0},
            {"quarter": "Q4 FY25", "predicted_score": 0, "confidence_lower": 0, "confidence_upper": 0},
        ],
        timestamp=datetime.utcnow().isoformat(),
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
