
import requests


def generate_answer(question, context):

    prompt = f"""
    You are an expert QA engineer.

    Answer the question using the knowledge provided below.

    Knowledge:
    {context}

    Question:
    {question}

    Give a clear and simple answer.
    """

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "qwen3:4b-instruct",
            "prompt": prompt,
            "stream": False
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["response"]
