

import json
import re
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage

from app.config import GROQ_API_KEY, GROQ_MODEL, LLM_TEMPERATURE, PROMPTS_DIR


def _get_llm():
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY not set. Add it to your .env file. "
            "Get a free key at https://console.groq.com/keys"
        )
    return ChatGroq(
        model=GROQ_MODEL,
        temperature=LLM_TEMPERATURE,
        groq_api_key=GROQ_API_KEY,
    )


def _load_prompt(filename: str) -> str:
    with open(PROMPTS_DIR / filename, "r", encoding="utf-8") as f:
        return f.read()


def _safe_json_parse(raw_text: str) -> dict:
    """
    LLMs sometimes wrap JSON in markdown fences or add stray text.
    This strips that before parsing, and raises a clear error if it still fails.
    """
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(json)?", "", cleaned).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to find the first { ... } block as a last resort
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError(f"LLM did not return valid JSON:\n{raw_text[:500]}")


def extract_and_structure(inspection_text: str, thermal_text: str) -> dict:
    """
    Step 1: Ask the LLM to read both raw documents and return a structured
    JSON list of observations (area, observation, source, page, etc).

    Uses plain str.replace() instead of ChatPromptTemplate so that literal
    {braces} inside the JSON example in the prompt file are never
    misinterpreted as LangChain template variables.
    """
    llm = _get_llm()
    template_str = _load_prompt("extract_prompt.txt")
    filled_prompt = (
        template_str
        .replace("{inspection_text}", inspection_text)
        .replace("{thermal_text}", thermal_text)
    )

    response = llm.invoke([HumanMessage(content=filled_prompt)])
    return _safe_json_parse(response.content)


def generate_ddr_report(observations: dict) -> dict:
    """
    Step 2: Ask the LLM to merge, deduplicate, flag conflicts, assess severity,
    and produce the final structured DDR content (7 sections).

    Uses plain str.replace() instead of ChatPromptTemplate so that literal
    {braces} inside the JSON example in the prompt file are never
    misinterpreted as LangChain template variables.
    """
    llm = _get_llm()
    template_str = _load_prompt("ddr_prompt.txt")
    filled_prompt = template_str.replace(
        "{observations_json}", json.dumps(observations, indent=2)
    )

    response = llm.invoke([HumanMessage(content=filled_prompt)])
    return _safe_json_parse(response.content)
