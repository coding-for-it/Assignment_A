import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL = os.environ["LLM_MODEL"]

_client = OpenAI(
    api_key=os.environ["LLM_API_KEY"],
    base_url=os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1"),
    timeout=20,
    # Ask for uncompressed replies, which avoids the broken decompression code
    default_headers={"Accept-Encoding": "identity"},
)


def ask_llm(system: str, user: str) -> str:
    """One question to the LLM, one text answer back."""
    response = _client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0,  # same input should give the same decision
    )
    return response.choices[0].message.content