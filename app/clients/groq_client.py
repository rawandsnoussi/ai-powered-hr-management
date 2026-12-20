from groq import Groq
from app.core.config import settings

client = Groq(api_key=settings.groq_api_key)

def ask_groq(prompt: str) -> str:
    response = client.chat.completions.create(
        model=settings.groq_model,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content