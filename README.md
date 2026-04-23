# RAG Assistants - Multi-Agente IA

Plataforma MVP de **Asistentes RAG Personalizados** con aislamiento multitenancy.
Cada asistente tiene sus propios documentos y NUNCA accede a información de otros asistentes.

## Stack Tecnológico

| Componente | Tecnología |
|---|---|
| **Backend** | FastAPI (Python) |
| **Vector DB** | ChromaDB (persistencia local) |
| **LLM** | OpenAI GPT-4o-mini |
| **Orquestación** | LangChain |
| **DB Relacional** | SQLite (SQLAlchemy) |
| **Frontend** | React + Vite + TailwindCSS v4 |

## Estructura del Proyecto

```
├── backend/
│   ├── main.py            # FastAPI app + endpoints
│   ├── database.py        # SQLAlchemy models (Assistant, ChatMessage)
│   ├── schemas.py         # Pydantic validation schemas
│   ├── rag_engine.py      # LangChain + ChromaDB RAG engine
│   ├── requirements.txt   # Python dependencies
│   └── .env.example       # Environment variables template
├── frontend/
│   ├── src/
│   │   ├── App.jsx            # Root component
│   │   ├── main.jsx           # Entry point
│   │   ├── index.css          # TailwindCSS + design tokens
│   │   ├── api.js             # API client
│   │   └── components/
│   │       ├── Sidebar.jsx            # Assistant list
│   │       ├── ChatWindow.jsx         # Chat interface
│   │       ├── CreateAssistantModal.jsx  # New assistant form
│   │       └── FileUpload.jsx         # Document upload
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
└── README.md
```

## Instalación y Ejecución

### 1. Backend

```bash
cd backend

# Crear entorno virtual
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate # Linux/Mac

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
copy .env.example .env     # Windows
# cp .env.example .env     # Linux/Mac
# Editar .env con tu OPENAI_API_KEY

# Ejecutar servidor
uvicorn main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

La app estará disponible en **http://localhost:5173**
El frontend hace proxy de `/api` → `http://localhost:8000`

## API Endpoints

| Método | Endpoint | Descripción |
|---|---|---|
| `POST` | `/assistants` | Crear nuevo asistente |
| `GET` | `/assistants` | Listar todos los asistentes |
| `GET` | `/assistants/{id}` | Obtener un asistente |
| `DELETE` | `/assistants/{id}` | Eliminar asistente + documentos |
| `POST` | `/assistants/{id}/upload` | Subir documentos PDF/TXT |
| `POST` | `/assistants/{id}/chat` | Enviar mensaje (RAG) |
| `GET` | `/assistants/{id}/history` | Obtener historial de chat |
| `DELETE` | `/assistants/{id}/history` | Limpiar historial |

## Aislamiento Multitenancy

El aislamiento se garantiza en **dos niveles**:

1. **Ingesta**: Cada chunk se almacena con `metadata={"assistant_id": str(id)}`
2. **Recuperación**: Toda búsqueda usa `where={"assistant_id": str(id)}` en ChromaDB

Esto asegura que un asistente **NUNCA** recupere documentos de otro asistente.
