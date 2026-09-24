
import json
import logging

from dotenv import load_dotenv
load_dotenv()

# Reuse the same cached LLM/model-name setup as rag.py instead of
# building a second, differently-configured client with the same
# invalid model id ("gemini-3.6-flash"). Also reuse its JSON-parsing
# helper (handles response.content being a str or a list of blocks)
# instead of keeping a second, drifting copy here.
from upload_question.rag import get_llm, _parse_llm_json

logger = logging.getLogger(__name__)


def generate_questions(
    resume_data,
    question_count=5
):

    skills = resume_data.get(
        "skills",
        []
    )

    projects = resume_data.get(
        "projects",
        []
    )

    if not skills and not projects:
        raise ValueError(
            "Resume data has no skills or projects to generate questions from"
        )

    prompt = f"""
You are a technical interviewer.

Generate {question_count} interview questions
based ONLY on the candidate's skills and projects.
question should be simple and oneline
Skills:

{json.dumps(skills, indent=2)}

Projects:

{json.dumps(projects, indent=2)}


Format:

[
    {{
        "question": "Question here",
        "skill_or_project": "Related skill or project"
    }}
]
"""

    response = get_llm().invoke(prompt)

    return _parse_llm_json(response.content)
