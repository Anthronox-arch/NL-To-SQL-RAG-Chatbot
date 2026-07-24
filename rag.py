import re
import os
import chromadb
from google import genai
from dotenv import load_dotenv

load_dotenv()


def clean_readme_text(readme_text):
    return re.sub(r"^!\[.*?\]\(.*?\)\s*$\n?", "", readme_text, flags=re.MULTILINE,)

def chunk_readme(readme_text):
    readme_text = clean_readme_text(readme_text)
    sections = readme_text.split("\n## ")
    chunks = []

    for i, section in enumerate(sections):
        if i > 0:
            section = "## " + section

        section = section.strip()

        if section:
            chunks.append(section)

    return chunks


client = genai.Client(api_key = (os.getenv("GEMINI_API_KEY")))
chroma_client = chromadb.PersistentClient(path = "./chroma_store")
collection = chroma_client.get_or_create_collection(name = "readme_chunks")


def embed_text(text):
    results = client.models.embed_content(
        model = "gemini-embedding-001",
        contents = text,
        )

    return results.embeddings[0].values


def build_vector_store(readme_path):
    with open(readme_path, "r", encoding = "utf-8") as f:
        readme_text = f.read()

        chunks = chunk_readme(readme_text)

        for i, chunk in enumerate(chunks):
            vector = embed_text(chunk)
            collection.add(
                ids = [f"chunk_{i}"],
                embeddings = [vector],
                documents = [chunk],
                )

        print(f"Stored {len(chunks)} chunks in the vector store.")


def retrieve_relevant_chunks(question, top_k = 3):
    query_vector = embed_text(question)

    results = collection.query(
        query_embeddings = [query_vector],
        n_results = top_k,

        )

    return results["documents"][0]
