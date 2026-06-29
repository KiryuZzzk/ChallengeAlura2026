# 🛡️ Agente Revisor de PIPC

Auditor inteligente de **Programas Internos de Protección Civil** para inmuebles de la Ciudad de México. Basado en la normativa SGIRPC/AEFCM 2025.

## ¿Qué hace?

Subes tu PIPC en PDF → el agente lo analiza contra los **24 formatos requeridos** por la normativa CDMX → recibes un reporte de brechas con veredicto por sección y recomendaciones concretas.

También puedes consultar la normativa en lenguaje natural mediante un chat integrado.

---

## Arquitectura

```
Documentos de normativa (PDF)
  ├── GUIA_PIPC-2025.pdf    (274 pág — requisitos por formato)
  └── EJEMPLO_PIPC_UAMXOCH.pdf  (183 pág — PIPC real de referencia)
           │
           ▼
    pypdf → chunks → Cohere embed-multilingual-v3.0 → ChromaDB
                                                          │
PIPC del usuario (PDF) ──────────────────────────────────┤
           │                                              │
           ▼                                             ▼
    Extracción de texto                         Recuperación RAG
           │                                    (k=4 por formato)
           └──────────────────┬─────────────────────────┘
                              ▼
               Cohere command-r-plus-08-2024
               (evaluación de los 24 formatos)
                              │
                              ▼
              Reporte: ✅ Cumple / ⚠️ Incompleto / ❌ Falta
                     + Resumen ejecutivo con prioridades
```

**Stack:**
| Componente | Tecnología |
|---|---|
| LLM | Cohere `command-r-plus-08-2024` |
| Embeddings | Cohere `embed-multilingual-v3.0` |
| Vector store | ChromaDB (local) |
| Framework | LangChain |
| PDF parsing | pypdf |
| UI | Streamlit |
| Deploy | Oracle Cloud Infrastructure (OCI Compute) |

---

## Ejemplos de preguntas y respuestas

### Tab "Consultar Normativa"

**Pregunta:** ¿Cuántas brigadas necesita un inmueble con 200 personas?

**Respuesta:** Según la normativa, el personal debe organizarse en las 5 brigadas básicas obligatorias: Primeros Auxilios, Prevención y Combate de Incendios, Evacuación y Repliegue, Apoyo Psicosocial, y Búsqueda y Rescate. El número de integrantes por brigada depende del aforo y giro del inmueble. *Fuentes: Guía PIPC-2025, Ejemplo UAM Xochimilco*

---

**Pregunta:** ¿Qué debe incluir el Acta Constitutiva del Comité Interno?

**Respuesta:** El Acta Constitutiva debe contener: nombre del inmueble y domicilio, fecha de constitución, nombre y cargo del responsable del PIPC, lista de integrantes con nombre, cargo institucional y función en el comité, firma de todos los integrantes y del responsable oficial. *Fuentes: Guía PIPC-2025*

---

### Tab "Revisar PIPC" — Ejemplo de reporte

```
Puntuación: 18/24 formatos

✅ CUMPLE (18)
  F1 Datos generales, F6 Análisis de riesgos internos,
  F8 Acta constitutiva, F9 Organigrama...

⚠️ INCOMPLETO (4)
  F10 Cronograma de capacitación — falta especificar fechas y temas
  F14 Bitácora de mantenimiento — no incluye instalaciones eléctricas
  ...

❌ FALTA (2)
  F21 Plan de continuidad de operaciones
  F24 Carta de responsabilidad
```

---

## Instrucciones de instalación

### Requisitos
- Python 3.10+
- API key de Cohere (trial gratuito en [dashboard.cohere.com](https://dashboard.cohere.com))

### 1. Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/agente-revisor-pipc.git
cd agente-revisor-pipc
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar variables de entorno

Copia `.env.example` a `.env` y añade tu API key:

```bash
cp .env.example .env
# Edita .env y pon tu COHERE_API_KEY
```

### 4. Construir la base de conocimiento (una sola vez)

> ⚠️ Con key de trial tarda ~20 minutos (rate limit de embeddings). Con key de producción es instantáneo.

```bash
python src/ingest.py
```

### 5. Correr la aplicación

```bash
streamlit run src/app.py
```

Abre [http://localhost:8501](http://localhost:8501)

---

## Estructura del proyecto

```
.
├── Context/
│   ├── GUIA_PIPC-2025.pdf          # Normativa CDMX 2025 (fuente de verdad)
│   └── EJEMPLO_PIPC_UAMXOCH.pdf    # PIPC real de referencia (UAM Xochimilco)
├── src/
│   ├── ingest.py       # Ingesta PDFs → ChromaDB (ejecutar una vez)
│   ├── retriever.py    # Q&A RAG sobre normativa
│   ├── reviewer.py     # Pipeline de revisión: 24 formatos → reporte
│   └── app.py          # UI Streamlit
├── chroma_db/          # Vector store local (generado por ingest.py)
├── .env.example
├── requirements.txt
└── README.md
```

---

## Deploy en la nube

La aplicación está desplegada en **Railway** con deploy automático desde GitHub.

> **Nota:** Se intentó desplegar en Oracle Cloud Infrastructure (OCI Compute) tal como sugiere el challenge, pero el Free Tier no tenía capacidad disponible en ninguna VM (shapes `VM.Standard.E2.1.Micro` y `VM.Standard.A1.Flex`) en la región asignada — AD-1 estaba saturado. Como alternativa se utilizó Railway, que cumple el mismo propósito: aplicación corriendo en la nube y accesible públicamente.

**URL pública:** https://web-production-60296f.up.railway.app/

![App desplegada en Railway](src/assets/deployed.png)

---

## Marco normativo

Este agente se basa en:
- **Guía PIPC-2025** — AEFCM / SGIRPC, Ciudad de México
- **Ley de Gestión Integral de Riesgos y Protección Civil de la CDMX**
- **Términos de Referencia TR-SGIRPC-PIPC-ES-001-2-2023**
- **NOM-002-STPS, NOM-026-STPS, NOM-029-STPS** (entre otras)

---

## Tecnologías sugeridas por Alura utilizadas

- ✅ Python
- ✅ LangChain
- ✅ Cohere (LLM + Embeddings)
- ✅ Deploy en la nube (OCI)
