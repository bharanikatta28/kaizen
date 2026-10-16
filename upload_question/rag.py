import json
import logging
import re

from pypdf import PdfReader

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

from llm_provider import get_llm as _provider_get_llm

logger = logging.getLogger(__name__)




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




def extract_resume_text(file_path):

    reader = PdfReader(file_path)

    text = ""

    for page in reader.pages:
        text += page.extract_text() or ""

    return text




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




def create_vector_database(chunks, collection_name):

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        collection_name=collection_name,
    )

    return vectorstore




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

    
    unique_chunks = []

    seen = set()

    for doc in retrieved_documents:

        content = doc.page_content

        if content not in seen:

            seen.add(content)

            unique_chunks.append(content)

    return "\n\n".join(unique_chunks)




def _stringify_llm_content(content):
    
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


def _extract_json_block(text):
    """Return the substring from the first { or [ to its matching last } or ]."""
    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not starts:
        return text
    start = min(starts)
    end = max(text.rfind("}"), text.rfind("]"))
    return text[start:end + 1] if end > start else text


def _parse_llm_json(content):
    """Parse JSON from an LLM reply, tolerating fences, extra text and trailing commas."""
    text = _stringify_llm_content(content).strip()

    # Remove ```json fences
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I).strip()

    block = _extract_json_block(text)
    # Remove trailing commas before } or ]
    no_trailing = re.sub(r",\s*([}\]])", r"\1", block)

    last_exc = None
    for candidate in (text, block, no_trailing):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_exc = exc

    # Last resort: json-repair (pip install json-repair), if installed
    try:
        import json_repair
        repaired = json_repair.loads(block)
        if isinstance(repaired, (dict, list)) and repaired:
            return repaired
    except Exception:
        pass

    logger.error("LLM returned invalid JSON: %s", text)
    raise ValueError(f"Model returned invalid JSON: {last_exc}") from last_exc


def invoke_json(prompt, api_key=None, temperature=0, tries=3):
    """Call the LLM and parse its JSON reply, retrying if the JSON is invalid."""
    last_exc = None
    for attempt in range(1, tries + 1):
        response = get_llm(api_key, temperature).invoke(prompt)
        try:
            return _parse_llm_json(response.content)
        except ValueError as exc:
            last_exc = exc
            logger.warning("Invalid JSON from model (attempt %d/%d)", attempt, tries)
    raise last_exc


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

    return invoke_json(prompt, api_key, 0)




def process_resume(file_path, resume_id, api_key=None):

    # PDF
    text = extract_resume_text(file_path)

    if not text.strip():
        raise ValueError(
            "Could not extract text from PDF"
        )

    
    chunks = create_chunks(text)

    
    collection_name = f"resume_{resume_id}"
    vectorstore = create_vector_database(chunks, collection_name)

    try:
        
        resume_data = extract_skills_and_projects(vectorstore, api_key)
    finally:
        
        try:
            vectorstore.delete_collection()
        except Exception:
            logger.warning("Could not clean up collection %s", collection_name)

    return resume_data