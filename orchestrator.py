
from agents.planner import generate_test_cases, improve_test_cases
from agents.reviewer import review_test_cases


def run_qa_agents(requirement):

    print("\n========== PLANNER AGENT ==========")

    test_cases = generate_test_cases(requirement)
    print(test_cases)

    # Maximum number of review cycles
    MAX_REVIEW_CYCLES = 2

    for cycle in range(1, MAX_REVIEW_CYCLES + 1):

        print(f"\n========== REVIEW CYCLE {cycle} ==========")

        feedback = review_test_cases(requirement, test_cases)
        print(feedback)

        # Ask AI to decide whether improvements are required
        decision_prompt = f"""
        Review the following QA review feedback:

        {feedback}

        Does this feedback identify any meaningful issue
        that requires changes to the test cases?

        Reply with only one word:
        IMPROVE or ACCEPT
        """

        import requests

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

        if "ACCEPT" in decision:
            print("\nTest cases accepted. Workflow completed.")
            break

        if cycle == MAX_REVIEW_CYCLES:
            print("\nMaximum review cycles reached. Stopping.")
            break

        print("\nSending feedback to Planner for improvement...")

        test_cases = improve_test_cases(
            requirement,
            test_cases,
            feedback
        )

        print("\n========== IMPROVED TEST CASES ==========")
        print(test_cases)

    return test_cases
