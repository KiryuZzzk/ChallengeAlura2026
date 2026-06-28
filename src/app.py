"""
UI Streamlit — Agente Revisor de PIPC.
Ejecutar: streamlit run src/app.py
"""

import os
import sys
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Revisor de PIPC",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Fuente e imports */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* Hero header */
.hero {
    background: linear-gradient(135deg, #E85D04 0%, #9D0208 100%);
    border-radius: 16px;
    padding: 2.5rem 2rem;
    margin-bottom: 2rem;
    text-align: center;
}
.hero h1 { color: #fff; font-size: 2.2rem; font-weight: 700; margin: 0; }
.hero p  { color: rgba(255,255,255,0.85); margin: 0.5rem 0 0; font-size: 1rem; }

/* Stat cards */
.stat-grid { display: flex; gap: 1rem; margin: 1.5rem 0; }
.stat-card {
    flex: 1;
    background: #1A1D27;
    border-radius: 12px;
    padding: 1.2rem 1rem;
    text-align: center;
    border: 1px solid #2A2D3A;
}
.stat-card .number { font-size: 2rem; font-weight: 700; }
.stat-card .label  { font-size: 0.8rem; color: #8B8FA8; margin-top: 0.2rem; }
.stat-cumple   .number { color: #22C55E; }
.stat-incompleto .number { color: #F59E0B; }
.stat-falta    .number { color: #EF4444; }
.stat-total    .number { color: #E85D04; }

/* Badge de estado */
.badge {
    display: inline-block;
    padding: 0.2rem 0.7rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.05em;
}
.badge-cumple      { background: #14532D; color: #86EFAC; }
.badge-incompleto  { background: #451A03; color: #FCD34D; }
.badge-falta       { background: #450A0A; color: #FCA5A5; }

/* Formato card */
.formato-card {
    background: #1A1D27;
    border-radius: 10px;
    border-left: 4px solid #2A2D3A;
    padding: 1rem 1.2rem;
    margin: 0.5rem 0;
}
.formato-card.cumple     { border-left-color: #22C55E; }
.formato-card.incompleto { border-left-color: #F59E0B; }
.formato-card.falta      { border-left-color: #EF4444; }
.formato-card h4 { margin: 0 0 0.4rem; font-size: 0.95rem; font-weight: 600; }
.formato-card p  { margin: 0; font-size: 0.85rem; color: #A0A3B1; line-height: 1.5; }

/* Info box */
.info-box {
    background: #1A1D27;
    border: 1px solid #2A2D3A;
    border-radius: 10px;
    padding: 1rem 1.2rem;
    font-size: 0.9rem;
    color: #A0A3B1;
    margin-bottom: 1rem;
}

/* Divider */
hr { border-color: #2A2D3A !important; margin: 1.5rem 0; }

/* Tab styling */
button[data-baseweb="tab"] { font-weight: 600; }

/* Hide streamlit branding */
#MainMenu, footer { visibility: hidden; }
.stDeployButton { display: none; }
</style>
""", unsafe_allow_html=True)

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>🛡️ Revisor de PIPC</h1>
    <p>Auditor inteligente de Programas Internos de Protección Civil · Normativa CDMX 2025</p>
</div>
""", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_revisor, tab_qa = st.tabs(["📋  Revisar mi PIPC", "💬  Consultar Normativa"])


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — REVISOR
# ═══════════════════════════════════════════════════════════════════════════════
with tab_revisor:
    col_upload, col_info = st.columns([3, 2], gap="large")

    with col_upload:
        st.markdown("### Sube tu PIPC en PDF")
        pdf_file = st.file_uploader(
            "Arrastra o selecciona el archivo",
            type=["pdf"],
            key="pipc_upload",
            label_visibility="collapsed",
        )

    with col_info:
        st.markdown("""
<div class="info-box">
<strong>¿Cómo funciona?</strong><br><br>
El agente analiza tu PIPC contra los <strong>24 formatos</strong> requeridos
por la SGIRPC / AEFCM y genera un reporte de brechas con recomendaciones
específicas por sección.
</div>
""", unsafe_allow_html=True)

    if pdf_file:
        if st.button("🔍  Analizar PIPC", type="primary", use_container_width=True):
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(pdf_file.read())
                tmp_path = tmp.name

            from src.reviewer import review_pipc, format_report, FORMATOS_PIPC

            progress = st.progress(0, text="Iniciando análisis...")

            def on_progress(fid, nombre, estado):
                idx = next(i for i, (x, _) in enumerate(FORMATOS_PIPC) if x == fid)
                pct = (idx + 1) / len(FORMATOS_PIPC)
                icons = {"CUMPLE": "✅", "INCOMPLETO": "⚠️", "FALTA": "❌"}
                progress.progress(pct, text=f"{icons.get(estado,'❓')} {fid}: {nombre}")

            with st.spinner("Analizando... (~2 minutos)"):
                review = review_pipc(tmp_path, progress_callback=on_progress)

            os.unlink(tmp_path)
            progress.progress(1.0, text="Análisis completado")

            if "error" in review:
                st.error(review["error"])
            else:
                stats = review["stats"]

                # Stat cards
                st.markdown(f"""
<div class="stat-grid">
  <div class="stat-card stat-total">
    <div class="number">{stats['total']}</div>
    <div class="label">FORMATOS TOTALES</div>
  </div>
  <div class="stat-card stat-cumple">
    <div class="number">{stats['cumplidos']}</div>
    <div class="label">CUMPLEN</div>
  </div>
  <div class="stat-card stat-incompleto">
    <div class="number">{stats['incompletos']}</div>
    <div class="label">INCOMPLETOS</div>
  </div>
  <div class="stat-card stat-falta">
    <div class="number">{stats['faltantes']}</div>
    <div class="label">FALTAN</div>
  </div>
</div>
""", unsafe_allow_html=True)

                st.markdown("---")
                st.markdown("### Resumen Ejecutivo")
                st.markdown(review["resumen"])

                st.markdown("---")
                st.markdown("### Detalle por Formato")

                icon_map = {"CUMPLE": "✅", "INCOMPLETO": "⚠️", "FALTA": "❌"}
                badge_map = {
                    "CUMPLE":     '<span class="badge badge-cumple">✅ CUMPLE</span>',
                    "INCOMPLETO": '<span class="badge badge-incompleto">⚠️ INCOMPLETO</span>',
                    "FALTA":      '<span class="badge badge-falta">❌ FALTA</span>',
                }

                for r in review["resultados"]:
                    estado = r["estado"]
                    icon = icon_map.get(estado, "❓")
                    badge = badge_map.get(estado, "")
                    with st.expander(f"{icon} {r['id']} — {r['nombre']}", expanded=False):
                        st.markdown(badge, unsafe_allow_html=True)
                        st.markdown(r["detalle"])

                report_md = format_report(review)
                st.download_button(
                    "📥  Descargar reporte completo (.md)",
                    data=report_md.encode("utf-8"),
                    file_name=f"reporte_{pdf_file.name.replace('.pdf', '')}.md",
                    mime="text/markdown",
                    use_container_width=True,
                )


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Q&A
# ═══════════════════════════════════════════════════════════════════════════════
with tab_qa:
    st.markdown("### Consulta la normativa de Protección Civil CDMX")
    st.markdown("""
<div class="info-box">
Pregunta sobre requisitos, formatos, procedimientos y marco jurídico del PIPC.
La respuesta se genera a partir de la <strong>Guía PIPC-2025</strong> y el ejemplo de UAM Xochimilco.
</div>
""", unsafe_allow_html=True)

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if question := st.chat_input("¿Qué requisitos tiene el Acta Constitutiva del comité?"):
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        from src.retriever import get_qa_chain
        chain = get_qa_chain()

        with st.chat_message("assistant"):
            with st.spinner("Consultando normativa..."):
                result = chain.invoke({"query": question})
            answer = result["result"]
            sources = {d.metadata["source"] for d in result["source_documents"]}
            source_labels = {"normativa": "Guía PIPC-2025", "ejemplo": "Ejemplo UAM Xochimilco"}
            src_text = " · ".join(source_labels.get(s, s) for s in sources)
            full = f"{answer}\n\n---\n*Fuentes: {src_text}*"
            st.markdown(full)

        st.session_state.messages.append({"role": "assistant", "content": full})
