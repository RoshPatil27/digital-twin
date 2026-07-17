from app.rag.vector_store import get_collection

collection = get_collection(1)  # replace 1 with your user id

print("Documents:", collection.count())