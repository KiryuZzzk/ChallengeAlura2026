"""
RAG Q&A sobre normativa PIPC. Fase 2 — validación del vector store.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_cohere import CohereEmbeddings, ChatCohere
from langchain_chroma import Chroma
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate

load_dotenv()

CHROMA_DIR = Path("chroma_db")

PROMPT_TEMPLATE = """Eres un experto en Protección Civil de la Ciudad de México.
Responde usando ÚNICAMENTE la información del contexto. Cita el documento de origen cuando sea posible.
Si no tienes información suficiente, dilo claramente.

Contexto:
{context}

Pregunta: {question}

Respuesta:"""


def get_qa_chain():
    embeddings = CohereEmbeddings(
        model="embed-multilingual-v3.0",
        cohere_api_key=os.environ["COHERE_API_KEY"],
    )

    vectorstore = Chroma(
        persist_directory=str(CHROMA_DIR),
        embedding_function=embeddings,
        collection_name="pipc_normativa",
    )

    retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

    llm = ChatCohere(
        model="command-r-plus-08-2024",
        cohere_api_key=os.environ["COHERE_API_KEY"],
        temperature=0.2,
    )

    prompt = PromptTemplate(
        input_variables=["context", "question"],
        template=PROMPT_TEMPLATE,
    )

    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=retriever,
        chain_type_kwargs={"prompt": prompt},
        return_source_documents=True,
    )

    return qa_chain


if __name__ == "__main__":
    chain = get_qa_chain()
    print("Agente PIPC listo. Escribe 'salir' para terminar.\n")
    while True:
        q = input("Pregunta: ").strip()
        if q.lower() in ("salir", "quit", "exit"):
            break
        if not q:
            continue
        result = chain.invoke({"query": q})
        print(f"\nRespuesta: {result['result']}")
        sources = {d.metadata["source"] for d in result["source_documents"]}
        print(f"Fuentes: {', '.join(sources)}\n")
