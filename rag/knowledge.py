
import chromadb

# Step 1: Connect to database
client = chromadb.PersistentClient(path="./chroma_db")

# Step 2: Get collection
collection = client.get_or_create_collection(
    name="qa_knowledge"
)

# Step 3: Prepare QA knowledge
documents = [
    "Login should be tested with valid and invalid credentials.",
    "API testing should validate status codes, response body and response time.",
    "Regression testing verifies that existing functionality works after code changes.",
    "Admin users can create, update and delete projects."
]

# Step 4: Store knowledge
collection.upsert(
    ids=["qa_1", "qa_2", "qa_3", "qa_4"],
    documents=documents
)

print("Knowledge inserted successfully!")
print("Total documents:", collection.count())


# Step 5: Semantic search
query = "How can I validate an API?"

results = collection.query(
    query_texts=[query],
    n_results=2
)

# Step 6: Display retrieved documents
print("\nSearch Query:", query)
print("\nRetrieved Knowledge:")

for document in results["documents"][0]:
    print("-", document)
