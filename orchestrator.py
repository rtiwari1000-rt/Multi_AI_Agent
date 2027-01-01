
import requests

from agents.planner import generate_test_cases, improve_test_cases
from agents.reviewer import review_test_cases
from rag.rag_pipeline import retrieve_qa_knowledge


def run_qa_agents(requirement):

    # Step 1: Retrieve relevant QA knowledge
    print("\n========== RAG KNOWLEDGE RETRIEVAL ==========")

    qa_knowledge = retrieve_qa_knowledge(requirement)

    print(qa_knowledge)

    # Step 2: Planner generates test cases
    print("\n========== PLANNER AGENT ==========")

    test_cases = generate_test_cases(
        requirement,
        qa_knowledge
    )

    print(test_cases)

    # Step 3: Review and improve test cases
    MAX_REVIEW_CYCLES = 2

    for cycle in range(1, MAX_REVIEW_CYCLES + 1):

        print(f"\n========== REVIEW CYCLE {cycle} ==========")

        feedback = review_test_cases(
            requirement,
            test_cases,
            qa_knowledge
        )

        print(feedback)

        # Step 4: Ask AI whether improvement is required
        decision_prompt = f"""
        Review the following QA review feedback:

        {feedback}

        Does this feedback identify any meaningful issue
        that requires changes to the test cases?

        Reply with only one word:
        IMPROVE or ACCEPT
        """

        response = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "qwen3:4b-instruct",
                "messages": [
                    {"role": "user", "content": decision_prompt}
                ],
                "stream": False
            },
            timeout=180
        )

        response.raise_for_status()

        decision = response.json()["message"]["content"].strip().upper()

        print("\nORCHESTRATOR DECISION:", decision)

        if decision == "ACCEPT":
            print("\nTest cases accepted. Workflow completed.")
            break

        if cycle == MAX_REVIEW_CYCLES:
            print("\nMaximum review cycles reached. Stopping.")
            break

        print("\nSending feedback to Planner for improvement...")

        test_cases = improve_test_cases(
            requirement,
            test_cases,
            feedback,
            qa_knowledge
        )

        print("\n========== IMPROVED TEST CASES ==========")
        print(test_cases)

    return test_cases, feedback
