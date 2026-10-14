import json
import logging

from pypdf import PdfReader

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

from llm_provider import get_llm as _provider_get_llm

logger = logging.getLogger(__name__)


# --------------------------------------------------
# MODULE-LEVEL SINGLETONS
# --------------------------------------------------
# These are expensive to construct (model loading / client init).
# Building them per-request (as the original code did) is the single
# biggest performance problem in this pipeline. Build once, reuse.
# --------------------------------------------------

import os

_embeddings = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
    return _embeddings


def get_llm(api_key=None, temperature=0):
    # Gemini (Google) model, using the key sent by the app
    return _provider_get_llm(api_key, temperature)


# --------------------------------------------------
# 1. EXTRACT TEXT FROM PDF
# --------------------------------------------------

def extract_resume_text(file_path):

    reader = PdfReader(file_path)

    text = ""

    for page in reader.pages:
        text += page.extract_text() or ""

    return text


# --------------------------------------------------
# 2. CREATE CHUNKS
# --------------------------------------------------

def create_chunks(text):

    document = Document(
        page_content=text
    )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100
    )

    chunks = splitter.split_documents(
        [document]
    )

    if not chunks:
        raise ValueError("No text chunks could be created from the resume")

    return chunks


# --------------------------------------------------
# 3. CREATE EMBEDDINGS + CHROMA
# --------------------------------------------------
# FIX: collection_name is now per-resume (caller passes a unique id)
# instead of a hardcoded "resume_collection". Reusing one fixed name
# across requests let chunks from different resumes leak into the
# same collection and pollute retrieval for other users.
# --------------------------------------------------

def create_vector_database(chunks, collection_name):

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        collection_name=collection_name,
    )

    return vectorstore


# --------------------------------------------------
# 4. RETRIEVE SKILLS AND PROJECT INFORMATION
# --------------------------------------------------

def retrieve_resume_information(vectorstore):

    queries = [
        "only skills",
        "only project"
    ]

    retrieved_documents = []

    for query in queries:

        docs = vectorstore.similarity_search(
            query,
            k=3
        )

        retrieved_documents.extend(docs)

    # Remove duplicate chunks
    unique_chunks = []

    seen = set()

    for doc in retrieved_documents:

        content = doc.page_content

        if content not in seen:

            seen.add(content)

            unique_chunks.append(content)

    return "\n\n".join(unique_chunks)


# --------------------------------------------------
# 5. SEND RETRIEVED DATA TO LLM
# --------------------------------------------------

def _stringify_llm_content(content):
    # response.content from langchain_google_genai is not always a
    # plain string — it can be a list of content blocks, e.g.
    # [{"type": "text", "text": "..."}]. Normalize either shape to
    # a single string before parsing.
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                parts.append(block.get("text", ""))
        return "".join(parts)

    return str(content)


def _parse_llm_json(content):
    content = _stringify_llm_content(content).strip()

    if content.startswith("```"):
        content = content.replace("```json", "")
        content = content.replace("```", "")
        content = content.strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        # FIX: previously this crashed uncaught, surfacing a raw
        # traceback to the client. Now it fails predictably.
        logger.error("LLM returned invalid JSON: %s", content)
        raise ValueError(
            f"Model returned invalid JSON: {exc}"
        ) from exc


def extract_skills_and_projects(vectorstore, api_key=None):

    relevant_information = retrieve_resume_information(
        vectorstore
    )

    if not relevant_information.strip():
        raise ValueError("No relevant resume content could be retrieved")

    prompt = f"""
Extract skills and projects from this resume data.

Rules:
- Use ONLY text that is explicitly written in the resume below.
- Do not guess, infer or add any skill or project that is not written there.
- Copy skill and project names exactly as written.
- If there are no skills or no projects, return an empty list for it.

Return JSON only:
{{
  "skills": [],
  "projects": []
}}

Resume:
{relevant_information}
"""

    response = get_llm(api_key).invoke(prompt)

    return _parse_llm_json(response.content)


# --------------------------------------------------
# 6. COMPLETE RAG PIPELINE
# --------------------------------------------------
# FIX: accepts resume_id so the Chroma collection is isolated per
# resume, and cleans the collection up afterwards so the vector
# store doesn't grow unbounded across requests.
# --------------------------------------------------

def process_resume(file_path, resume_id, api_key=None):

    # PDF
    text = extract_resume_text(file_path)

    if not text.strip():
        raise ValueError(
            "Could not extract text from PDF"
        )

    # Chunk
    chunks = create_chunks(text)

    # Embedding + Chroma (isolated collection per resume)
    collection_name = f"resume_{resume_id}"
    vectorstore = create_vector_database(chunks, collection_name)

    try:
        # Retrieve + LLM
        resume_data = extract_skills_and_projects(vectorstore, api_key)
    finally:
        # Free the collection now that we've extracted what we need.
        try:
            vectorstore.delete_collection()
        except Exception:
            logger.warning("Could not clean up collection %s", collection_name)

    return resume_data