"""
Ingesta de documentos PIPC -> ChromaDB.
Ejecutar una vez: python src/ingest.py
"""

import os
import time
from pathlib import Path
from dotenv import load_dotenv
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_cohere import CohereEmbeddings
from langchain_chroma import Chroma

load_dotenv()

CONTEXT_DIR = Path("Context")
CHROMA_DIR = Path("chroma_db")

DOCS = {
    "normativa": CONTEXT_DIR / "GUIA_PIPC-2025.pdf",
    "ejemplo": CONTEXT_DIR / "EJEMPLO_PIPC_UAMXOCH.pdf",
}

# Chunks pequenos: ~350 chars ~ 87 tokens cada uno
# Batch de 80 chunks ~ 7000 tokens << 100k/min limit
SPLITTER = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=80,
    separators=["\n\n", "\n", ".", " "],
)

BATCH_SIZE = 80
BATCH_PAUSE = 65  # segundos entre batches (reset ventana de 1 min)


def extract_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text)
    return "\n\n".join(pages)


def build_vectorstore():
    embeddings = CohereEmbeddings(
        model="embed-multilingual-v3.0",
        cohere_api_key=os.environ["COHERE_API_KEY"],
    )

    all_chunks = []
    all_metadatas = []

    for source_name, pdf_path in DOCS.items():
        print(f"Extrayendo {pdf_path.name}...")
        raw = extract_pdf(pdf_path)
        chunks = SPLITTER.split_text(raw)
        print(f"  -> {len(chunks)} chunks")
        all_chunks.extend(chunks)
        all_metadatas.extend([{"source": source_name, "file": pdf_path.name}] * len(chunks))

    total = len(all_chunks)
    print(f"\nTotal chunks: {total}")

    # Inicializar vectorstore vacio
    vectorstore = Chroma(
        persist_directory=str(CHROMA_DIR),
        embedding_function=embeddings,
        collection_name="pipc_normativa",
    )

    # Embeder en batches con pausa para no exceder rate limit
    num_batches = (total + BATCH_SIZE - 1) // BATCH_SIZE
    for i in range(0, total, BATCH_SIZE):
        batch_num = i // BATCH_SIZE + 1
        batch_texts = all_chunks[i:i + BATCH_SIZE]
        batch_metas = all_metadatas[i:i + BATCH_SIZE]
        print(f"Batch {batch_num}/{num_batches} ({len(batch_texts)} chunks)...", end=" ")
        vectorstore.add_texts(texts=batch_texts, metadatas=batch_metas)
        print("OK")
        if i + BATCH_SIZE < total:
            print(f"  Pausa {BATCH_PAUSE}s para respetar rate limit...")
            time.sleep(BATCH_PAUSE)

    print(f"\nChromaDB guardado en '{CHROMA_DIR}'")
    return vectorstore


if __name__ == "__main__":
    build_vectorstore()
