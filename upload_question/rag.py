
import json
import logging
import re
from threading import Lock

from pypdf import PdfReader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

from llm_provider import get_llm as _provider_get_llm


logger = logging.getLogger(__name__)

# Embedding model is initialized once per Python process.
_embeddings = None
_embeddings_lock = Lock()


def get_embeddings():
    """Return a cached Hugging Face embedding model."""
    global _embeddings

    if _embeddings is None:
        with _embeddings_lock:
            if _embeddings is None:
                _embeddings = HuggingFaceEmbeddings(
                    model_name="sentence-transformers/all-MiniLM-L6-v2",
                    model_kwargs={"device": "cpu"},
                )
                logger.info("Hugging Face embedding model initialized")

    return _embeddings


def get_llm(api_key=None, temperature=0):
    """Get the configured LLM using the supplied API key."""
    return _provider_get_llm(api_key, temperature)


def extract_resume_text(file_path, max_pages=30):
    """Extract text from a PDF without repeated string concatenation."""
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

        for page in reader.pages[:pages_to_process]:
            page_text = page.extract_text() or ""

            if page_text.strip():
                text_parts.append(page_text)

    finally:
        reader.stream.close()

    return "\n".join(text_parts)


def create_chunks(text):
    """Split extracted resume text into manageable chunks."""
    if not text or not text.strip():
        raise ValueError("Resume text is empty")

    document = Document(page_content=text)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
    )

    chunks = splitter.split_documents([document])

    if not chunks:
        raise ValueError(
            "No text chunks could be created from the resume"
        )

    return chunks


def create_vector_database(chunks, collection_name):
    """Create a temporary ChromaDB collection for a resume."""
    return Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        collection_name=collection_name,
    )


def retrieve_resume_information(vectorstore):
    """Retrieve and deduplicate resume skills and project information."""
    queries = [
        "skills and technical skills",
        "projects and project descriptions",
    ]

    unique_chunks = []
    seen = set()

    for query in queries:
        docs = vectorstore.similarity_search(query, k=3)

        for doc in docs:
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
    starts = [
        i for i in (text.find("{"), text.find("["))
        if i != -1
    ]

    if not starts:
        return text

    start = min(starts)
    end = max(text.rfind("}"), text.rfind("]"))

    return text[start:end + 1] if end > start else text


def _parse_llm_json(content):
    """Parse JSON while tolerating code fences and trailing commas."""
    text = _stringify_llm_content(content).strip()

    text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        text,
        flags=re.I,
    ).strip()

    block = _extract_json_block(text)
    no_trailing = re.sub(r",\s*([}\]])", r"\1", block)

    last_exc = None

    for candidate in (text, block, no_trailing):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_exc = exc

    # Optional fallback if json-repair is installed.
    try:
        import json_repair

        repaired = json_repair.loads(block)

        if isinstance(repaired, (dict, list)) and repaired:
            return repaired

    except Exception:
        logger.debug("JSON repair was unavailable or unsuccessful")

    logger.error("LLM returned invalid JSON: %s", text)
    raise ValueError(
        f"Model returned invalid JSON: {last_exc}"
    ) from last_exc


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
                "Invalid JSON from model (attempt %d/%d)",
                attempt,
                tries,
            )

    raise last_exc


def extract_skills_and_projects(vectorstore, api_key=None):
    """Extract only explicitly stated skills and projects."""
    relevant_information = retrieve_resume_information(vectorstore)

    if not relevant_information.strip():
        raise ValueError(
            "No relevant resume content could be retrieved"
        )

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
    """Extract a resume's skills and projects using temporary RAG."""
    text = extract_resume_text(file_path)

    if not text.strip():
        raise ValueError(
            "Could not extract text from PDF. "
            "The file may be scanned or contain no selectable text."
        )

    chunks = create_chunks(text)

    # Chroma collection names should be valid and unique per resume.
    safe_resume_id = re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        str(resume_id),
    )
    collection_name = f"resume_{safe_resume_id}"

    vectorstore = None

    try:
        vectorstore = create_vector_database(
            chunks,
            collection_name,
        )

        return extract_skills_and_projects(
            vectorstore,
            api_key,
        )

    finally:
        if vectorstore is not None:
            try:
                vectorstore.delete_collection()

                logger.info(
                    "Deleted temporary ChromaDB collection %s",
                    collection_name,
                )

            except Exception:
                logger.exception(
                    "Could not clean up collection %s",
                    collection_name,
                )

        # Release references to per-resume objects.
        del chunks
        del text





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