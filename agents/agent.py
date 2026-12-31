
import requests
import json

from agents.tools import inspect_website

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:4b-instruct"


def run_agent(user_instruction):

    # STEP 1: Ask AI to select a tool

    prompt = f"""
    You are a QA Automation Agent.

    Available tool:
    inspect_website(url)

    User instruction:
    {user_instruction}

    Return JSON only.

    Example:
    {{
        "tool": "inspect_website",
        "arguments": {{
            "url": "https://example.com"
        }}
    }}
    """

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "format": "json"
        },
        timeout=180
    )

    response.raise_for_status()

    ai_response = response.json()["message"]["content"]

    decision = json.loads(ai_response)

    # STEP 2: Execute selected tool

    if decision["tool"] == "inspect_website":

        url = decision["arguments"]["url"]

        tool_result = inspect_website(url)

    else:
        return "No tool selected."

    # STEP 3: Send tool result back to AI

    final_prompt = f"""
    You are a QA Automation Agent.

    User instruction:
    {user_instruction}

    Website inspection result:
    {json.dumps(tool_result)}

    Explain the inspection result in simple English.

    Do not invent any information.
    """

    final_response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": [
                {"role": "user", "content": final_prompt}
            ],
            "stream": False
        },
        timeout=180
    )

    final_response.raise_for_status()

    return final_response.json()["message"]["content"]


if __name__ == "__main__":

    instruction = input("Enter your QA instruction: ")

    output = run_agent(instruction)

    print("\n========== AI AGENT RESULT ==========")

    print(output)
