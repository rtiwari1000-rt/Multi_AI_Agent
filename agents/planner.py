
import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:4b-instruct"


# Function 1: Generate test cases
def generate_test_cases(requirement):

    prompt = f"""
    You are an experienced QA Test Planner.

    Generate 3 test scenarios for this requirement:

    {requirement}

    For each scenario provide:
    1. Test Case ID
    2. Test Scenario
    3. Test Steps
    4. Expected Result

    Keep the answer simple and concise.
    """

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False
        },
        timeout=180
    )

    response.raise_for_status()

    return response.json()["message"]["content"]


# Function 2: Improve test cases using reviewer feedback
def improve_test_cases(requirement, test_cases, feedback):

    prompt = f"""
    You are an experienced QA Test Planner.

    Original Requirement:
    {requirement}

    Previously Generated Test Cases:
    {test_cases}

    Reviewer Feedback:
    {feedback}

    Improve the test cases based on the feedback.

    Add missing scenarios, correct issues and remove duplicates.

    Return the complete improved test case list.
    """

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False
        },
        timeout=180
    )

    response.raise_for_status()

    return response.json()["message"]["content"]
