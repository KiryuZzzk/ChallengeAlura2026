"""
Revisor de PIPC: analiza un PDF subido contra los 24 formatos requeridos.
Devuelve reporte de brechas: ✓ Cumple / ⚠ Incompleto / ✗ Falta.
"""

import os
import time
from pathlib import Path
from dotenv import load_dotenv
from pypdf import PdfReader
from langchain_cohere import CohereEmbeddings, ChatCohere
from langchain_chroma import Chroma
from langchain_core.messages import SystemMessage, HumanMessage

# Trial key: 10 LLM calls/minute → pause between evaluations
CALL_PAUSE = 7  # seconds

load_dotenv()

CHROMA_DIR = Path("chroma_db")

FORMATOS_PIPC = [
    ("F1", "Datos generales del inmueble"),
    ("F2", "Instalaciones hidrosanitarias"),
    ("F3", "Instalaciones eléctricas"),
    ("F4", "Instalaciones especiales"),
    ("F5", "Instalaciones de gas"),
    ("F6", "Análisis de riesgos internos"),
    ("F7", "Análisis de riesgos externos"),
    ("F8", "Acta constitutiva del comité"),
    ("F9", "Organigrama del comité"),
    ("F10", "Cronograma de capacitación"),
    ("F11", "Evidencia de capacitación"),
    ("F12", "Cronograma de simulacros"),
    ("F13", "Bitácora de simulacros"),
    ("F14", "Cronograma y bitácora de mantenimiento"),
    ("F15", "Iluminación de emergencia"),
    ("F16", "Primeros auxilios"),
    ("F17", "Sustancias peligrosas"),
    ("F18", "Zonificación para atención de emergencias"),
    ("F19", "Medidas genéricas para manejo de contingencias"),
    ("F20", "Procedimientos de actuación"),
    ("F21", "Plan de continuidad de operaciones"),
    ("F22", "Oficio de modificación al inmueble"),
    ("F23", "Registro de emergencia real"),
    ("F24", "Carta de responsabilidad"),
]

def build_eval_messages(normativa: str, pipc_extracto: str, formato_nombre: str) -> list:
    system = (
        "Eres un auditor experto en Protección Civil de la Ciudad de México (SGIRPC/AEFCM).\n"
        "Tu tarea: evaluar si el PIPC del usuario cumple con un formato específico de la normativa.\n\n"
        "Normativa de referencia para este formato:\n"
        + normativa
        + "\n\nContenido del PIPC del usuario:\n"
        + pipc_extracto
        + "\n\nEvalúa el cumplimiento del formato \""
        + formato_nombre
        + "\" y responde en este formato EXACTO:\n\n"
        "ESTADO: [CUMPLE / INCOMPLETO / FALTA]\n"
        "EVALUACIÓN: [1-2 oraciones explicando qué encontraste]\n"
        "RECOMENDACIÓN: [qué debe agregar o corregir el usuario, si aplica]"
    )
    return [SystemMessage(content=system), HumanMessage(content=f"Evalúa el formato {formato_nombre}.")]


def build_resumen_messages(resultados: str) -> list:
    system = (
        "Eres un auditor de Protección Civil de CDMX.\n"
        "Basado en los siguientes resultados de evaluación por formato, genera un resumen ejecutivo del PIPC.\n\n"
        "Resultados:\n" + resultados + "\n\n"
        "Genera:\n"
        "1. Puntuación general (X/24 formatos cumplidos)\n"
        "2. Fortalezas principales (máx 3 puntos)\n"
        "3. Áreas críticas a corregir (máx 5 puntos, ordenados por importancia)\n"
        "4. Siguiente paso recomendado\n\n"
        "Sé directo y práctico."
    )
    return [SystemMessage(content=system), HumanMessage(content="Genera el resumen ejecutivo.")]


def extract_pdf_text(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text)
    return "\n\n".join(pages)


def get_retriever():
    embeddings = CohereEmbeddings(
        model="embed-multilingual-v3.0",
        cohere_api_key=os.environ["COHERE_API_KEY"],
    )
    vectorstore = Chroma(
        persist_directory=str(CHROMA_DIR),
        embedding_function=embeddings,
        collection_name="pipc_normativa",
    )
    return vectorstore.as_retriever(
        search_kwargs={"k": 4, "filter": {"source": "normativa"}}
    )


def evaluate_formato(
    llm: ChatCohere,
    retriever,
    formato_id: str,
    formato_nombre: str,
    pipc_text: str,
    progress_callback=None,
) -> dict:
    docs = retriever.invoke(f"requisitos {formato_nombre} PIPC protección civil")
    normativa = "\n\n".join(d.page_content for d in docs)

    pipc_extracto = pipc_text[:4000]

    messages = build_eval_messages(normativa, pipc_extracto, f"{formato_id} - {formato_nombre}")
    response = llm.invoke(messages)

    content = response.content
    estado = "FALTA"
    if "ESTADO: CUMPLE" in content:
        estado = "CUMPLE"
    elif "ESTADO: INCOMPLETO" in content:
        estado = "INCOMPLETO"

    if progress_callback:
        progress_callback(formato_id, formato_nombre, estado)

    return {
        "id": formato_id,
        "nombre": formato_nombre,
        "estado": estado,
        "detalle": content,
    }


def review_pipc(pdf_path: str, progress_callback=None) -> dict:
    print(f"Extrayendo texto de {pdf_path}...")
    pipc_text = extract_pdf_text(pdf_path)

    if not pipc_text.strip():
        return {"error": "No se pudo extraer texto del PDF. ¿Es un PDF escaneado?"}

    llm = ChatCohere(
        model="command-r-plus-08-2024",
        cohere_api_key=os.environ["COHERE_API_KEY"],
        temperature=0.1,
    )
    retriever = get_retriever()

    resultados = []
    for i, (formato_id, formato_nombre) in enumerate(FORMATOS_PIPC):
        if i > 0:
            time.sleep(CALL_PAUSE)
        print(f"  Evaluando {formato_id}: {formato_nombre}...")
        resultado = evaluate_formato(
            llm, retriever, formato_id, formato_nombre, pipc_text, progress_callback
        )
        resultados.append(resultado)

    resultados_texto = "\n\n".join(
        f"{r['id']} - {r['nombre']}: {r['estado']}\n{r['detalle']}"
        for r in resultados
    )
    resumen_messages = build_resumen_messages(resultados_texto)
    resumen = llm.invoke(resumen_messages)

    cumplidos = sum(1 for r in resultados if r["estado"] == "CUMPLE")
    incompletos = sum(1 for r in resultados if r["estado"] == "INCOMPLETO")
    faltantes = sum(1 for r in resultados if r["estado"] == "FALTA")

    return {
        "resultados": resultados,
        "resumen": resumen.content,
        "stats": {
            "cumplidos": cumplidos,
            "incompletos": incompletos,
            "faltantes": faltantes,
            "total": len(FORMATOS_PIPC),
        },
    }


def format_report(review: dict) -> str:
    if "error" in review:
        return f"❌ Error: {review['error']}"

    stats = review["stats"]
    lines = [
        "# Revisión de PIPC — Reporte de Auditoría",
        "",
        f"**Puntuación: {stats['cumplidos']}/{stats['total']} formatos**  ",
        f"✅ Cumple: {stats['cumplidos']}  |  ⚠️ Incompleto: {stats['incompletos']}  |  ❌ Falta: {stats['faltantes']}",
        "",
        "---",
        "",
        "## Resumen Ejecutivo",
        "",
        review["resumen"],
        "",
        "---",
        "",
        "## Detalle por Formato",
        "",
    ]

    iconos = {"CUMPLE": "✅", "INCOMPLETO": "⚠️", "FALTA": "❌"}

    for r in review["resultados"]:
        icono = iconos.get(r["estado"], "❓")
        lines.append(f"### {icono} {r['id']} — {r['nombre']}")
        lines.append("")
        lines.append(r["detalle"])
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Uso: python src/reviewer.py <ruta_al_pipc.pdf>")
        sys.exit(1)

    pdf = sys.argv[1]
    review = review_pipc(pdf)
    report = format_report(review)
    print("\n" + report)

    out = Path(pdf).stem + "_reporte.md"
    Path(out).write_text(report, encoding="utf-8")
    print(f"\nReporte guardado en: {out}")
