import json
import logging
import re

from pypdf import PdfReader
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from llm_provider import get_llm as _provider_get_llm


logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "models/gemini-embedding-001"


def get_embeddings(api_key=None):
    """Return a Gemini embedding client (runs on Google's servers, ~0 MB RAM)."""
    return GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL,
        google_api_key=api_key,
    )


def get_llm(api_key=None, temperature=0):
    """Get the configured LLM using the supplied API key."""
    return _provider_get_llm(api_key, temperature)


def extract_resume_text(file_path, max_pages=10):
    """Extract text from a PDF (first max_pages pages only)."""
    reader = PdfReader(file_path)
    text_parts = []

    try:
        total_pages = len(reader.pages)
        pages_to_process = min(total_pages, max_pages)

        if total_pages > max_pages:
            logger.warning(
                "PDF has %d pages; processing only the first %d",
                total_pages,
                max_pages,
            )

        for i in range(pages_to_process):
            page_text = reader.pages[i].extract_text() or ""
            if page_text.strip():
                text_parts.append(page_text)

    finally:
        reader.stream.close()

    return "\n".join(text_parts)


def create_chunks(text):
    """Split extracted resume text into manageable chunks."""
    if not text or not text.strip():
        raise ValueError("Resume text is empty")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
    )

    chunks = splitter.split_documents([Document(page_content=text)])

    if not chunks:
        raise ValueError("No text chunks could be created from the resume")

    return chunks


def create_vector_database(chunks, api_key=None):
    """Create a temporary in-memory vector store for one resume."""
    store = InMemoryVectorStore(embedding=get_embeddings(api_key))
    store.add_documents(chunks)
    return store


def retrieve_resume_information(vectorstore):
    """Retrieve and deduplicate resume skills and project information."""
    queries = [
        "skills and technical skills",
        "projects and project descriptions",
    ]

    unique_chunks = []
    seen = set()

    for query in queries:
        for doc in vectorstore.similarity_search(query, k=3):
            content = doc.page_content
            if content not in seen:
                seen.add(content)
                unique_chunks.append(content)

    return "\n\n".join(unique_chunks)


def _stringify_llm_content(content):
    """Convert common LLM response formats to text."""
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
    """Extract the likely JSON object or array from model output."""
    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]

    if not starts:
        return text

    start = min(starts)
    end = max(text.rfind("}"), text.rfind("]"))

    return text[start:end + 1] if end > start else text


def _parse_llm_json(content):
    """Parse JSON while tolerating code fences and trailing commas."""
    text = _stringify_llm_content(content).strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I).strip()

    block = _extract_json_block(text)
    no_trailing = re.sub(r",\s*([}\]])", r"\1", block)

    last_exc = None

    for candidate in (text, block, no_trailing):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_exc = exc

    try:
        import json_repair

        repaired = json_repair.loads(block)
        if isinstance(repaired, (dict, list)) and repaired:
            return repaired
    except Exception:
        logger.debug("JSON repair was unavailable or unsuccessful")

    logger.error("LLM returned invalid JSON: %s", text)
    raise ValueError(f"Model returned invalid JSON: {last_exc}") from last_exc


def invoke_json(prompt, api_key=None, temperature=0, tries=3):
    """Invoke the LLM and retry when its response is invalid JSON."""
    last_exc = None

    for attempt in range(1, tries + 1):
        response = get_llm(api_key, temperature).invoke(prompt)

        try:
            return _parse_llm_json(response.content)
        except ValueError as exc:
            last_exc = exc
            logger.warning(
                "Invalid JSON from model (attempt %d/%d)", attempt, tries
            )

    raise last_exc


def extract_skills_and_projects(vectorstore, api_key=None):
    """Extract only explicitly stated skills and projects."""
    relevant_information = retrieve_resume_information(vectorstore)

    if not relevant_information.strip():
        raise ValueError("No relevant resume content could be retrieved")

    prompt = f"""
Extract skills and projects from this resume data.

Rules:
- Use ONLY information explicitly written in the resume.
- Do not guess, infer, or invent skills or projects.
- Copy skill and project names exactly as written.
- If skills or projects are absent, return an empty list for that field.
- Return valid JSON only, without Markdown fences.

Required format:
{{
  "skills": [],
  "projects": []
}}

Resume:
{relevant_information}
"""

    return invoke_json(prompt, api_key, temperature=0)


def process_resume(file_path, resume_id, api_key=None):
    """Extract a resume's skills and projects using a temporary RAG store.

    resume_id is kept for compatibility; the in-memory store needs no
    collection name and is freed automatically when this function returns.
    """
    text = extract_resume_text(file_path)

    if not text.strip():
        raise ValueError(
            "Could not extract text from PDF. "
            "The file may be scanned or contain no selectable text."
        )

    chunks = create_chunks(text)
    vectorstore = create_vector_database(chunks, api_key)

    return extract_skills_and_projects(vectorstore, api_key)