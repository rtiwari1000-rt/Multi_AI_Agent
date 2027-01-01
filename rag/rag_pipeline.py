
from rag.knowledge import collection


def retrieve_qa_knowledge(question):

    # Step 1: Search ChromaDB
    results = collection.query(
        query_texts=[question],
        n_results=4
    )

    # Step 2: Extract documents and distances
    documents = results["documents"][0]
    distances = results["distances"][0]

    # Step 3: Keep only relevant documents
    relevant_documents = []

    print("\nRetrieved QA Knowledge:")

    for document, distance in zip(documents, distances):

        print(f"\nDocument: {document}")
        print(f"Distance: {distance:.4f}")

        if distance < 0.8:
            relevant_documents.append(document)

    # Step 4: Prepare knowledge for Planner and Reviewer
    if not relevant_documents:
        return "No relevant QA knowledge found in ChromaDB."

    return "\n".join(relevant_documents)


if __name__ == "__main__":

    question = "How should I test user login?"

    knowledge = retrieve_qa_knowledge(question)

    print("\nFinal Retrieved Knowledge:")
    print(knowledge)
