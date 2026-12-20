import json
from pathlib import Path

from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


BASE_DIR = Path(__file__).resolve().parents[2]

KB_PATH = (
    BASE_DIR
    / "data"
    / "knowledge_base"
    / "internships.json"
)


class FormReadyRetriever:

    def __init__(self):

        self.embeddings = HuggingFaceEmbeddings(
            model_name=(
                "sentence-transformers/"
                "paraphrase-multilingual-MiniLM-L12-v2"
            ),
            model_kwargs={"device": "cpu"},
            encode_kwargs={
                "normalize_embeddings": True
            }
        )

        self.documents = self.load_documents()

        self.vector_store = FAISS.from_documents(
            self.documents,
            self.embeddings
        )

    def load_documents(self):

        with open(
            KB_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            records = json.load(file)

        documents = []

        for record in records:

            content = f"""
Internship: {record["title"]}
Category: {record["category"]}

Required Documents:
{", ".join(record["required_documents"])}

Requirements:
{", ".join(record["requirements"])}
"""

            document = Document(
                page_content=content,
                metadata={
                    "id": record["id"],
                    "title": record["title"],
                    "source_type": record["source_type"],
                    "source_url": record.get("source_url") or ""
                }
            )

            documents.append(document)

        return documents

    def search(self, query, k=2):

        return self.vector_store.similarity_search(
            query,
            k=k
        )


if __name__ == "__main__":

    retriever = FormReadyRetriever()

    queries = [
        "What documents are required for the AI internship?",
        "ايه الاوراق المطلوبة لتدريب الذكاء الاصطناعي؟"
    ]

    for query in queries:

        print("\nQuery:", query)

        results = retriever.search(query, k=1)

        for document in results:

            print("\nRetrieved Document:")
            print(document.page_content)

            print("Metadata:")
            print(document.metadata)