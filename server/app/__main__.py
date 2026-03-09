import os
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from sqlalchemy import insert, select
from sqlalchemy.orm import Session

import app.models as models
import app.schemas as schemas
from app.data import DOCUMENT_1, DOCUMENT_2
from app.db import Base, SessionLocal, engine, get_db

load_dotenv()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(insert(models.Document).values(id=1, content=DOCUMENT_1))
        db.execute(insert(models.Document).values(id=2, content=DOCUMENT_2))
        db.execute(
            insert(models.DocumentVersion).values(
                document_id=1,
                version_number=1,
                content=DOCUMENT_1,
                label="Initial version",
                created_at=datetime.now(timezone.utc),
            )
        )
        db.execute(
            insert(models.DocumentVersion).values(
                document_id=2,
                version_number=1,
                content=DOCUMENT_2,
                label="Initial version",
                created_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Document routes ---

@app.get("/document/{document_id}")
def get_document(document_id: int, db: Session = Depends(get_db)) -> schemas.DocumentRead:
    """Get a document by ID."""
    doc = db.scalar(select(models.Document).where(models.Document.id == document_id))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@app.post("/save/{document_id}")
def save(document_id: int, document: schemas.DocumentBase, db: Session = Depends(get_db)):
    """Save content directly to a document (legacy endpoint)."""
    doc = db.scalar(select(models.Document).where(models.Document.id == document_id))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    doc.content = document.content
    db.commit()
    return {"document_id": document_id, "content": document.content}


# --- Versioning routes ---

@app.get("/document/{document_id}/versions")
def list_versions(
    document_id: int, db: Session = Depends(get_db)
) -> list[schemas.VersionRead]:
    """List all versions for a document, ordered by version number."""
    _require_document(document_id, db)
    versions = db.scalars(
        select(models.DocumentVersion)
        .where(models.DocumentVersion.document_id == document_id)
        .order_by(models.DocumentVersion.version_number)
    ).all()
    return list(versions)


@app.post("/document/{document_id}/versions", status_code=201)
def create_version(
    document_id: int,
    payload: schemas.VersionCreate,
    db: Session = Depends(get_db),
) -> schemas.VersionRead:
    """Create a new version of a document from the provided content."""
    _require_document(document_id, db)
    next_number = _next_version_number(document_id, db)
    label = payload.label or f"Version {next_number}"
    version = models.DocumentVersion(
        document_id=document_id,
        version_number=next_number,
        content=payload.content,
        label=label,
        created_at=datetime.now(timezone.utc),
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


@app.get("/document/{document_id}/versions/{version_id}")
def get_version(
    document_id: int,
    version_id: int,
    db: Session = Depends(get_db),
) -> schemas.VersionRead:
    """Get a specific version of a document."""
    return _require_version(document_id, version_id, db)


@app.put("/document/{document_id}/versions/{version_id}")
def update_version(
    document_id: int,
    version_id: int,
    payload: schemas.VersionUpdate,
    db: Session = Depends(get_db),
) -> schemas.VersionRead:
    """Update the content (and optionally label) of an existing version."""
    version = _require_version(document_id, version_id, db)
    version.content = payload.content
    if payload.label is not None:
        version.label = payload.label
    db.commit()
    db.refresh(version)
    return version


# --- AI editing route ---

@app.post("/ai/edit")
def ai_edit(payload: schemas.AIEditRequest) -> schemas.AIEditResponse:
    """Apply a natural-language editing instruction to a patent document using OpenAI."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY not configured")

    client = OpenAI(api_key=api_key)
    model = os.getenv("OPENAI_MODEL", "gpt-4o")

    system_prompt = (
        "You are a patent document editor. You receive a patent document in HTML format "
        "and an editing instruction. Apply the instruction precisely and return the complete "
        "modified HTML.\n\n"
        "Rules:\n"
        "- Return ONLY the complete modified HTML, with no explanation or markdown fences\n"
        "- Preserve the overall structure and formatting of the document\n"
        "- Only make the specific changes requested\n"
        "- Keep patent claim numbering consistent after any additions or deletions"
    )

    user_message = (
        f"Document HTML:\n{payload.document_html}\n\nInstruction: {payload.instruction}"
    )
    if payload.context_file:
        user_message += f"\n\nAdditional context from uploaded file:\n{payload.context_file}"

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=0.1,
    )

    updated_html = response.choices[0].message.content.strip()
    updated_html = _strip_markdown_fences(updated_html)
    return schemas.AIEditResponse(updated_html=updated_html)


# --- Helpers ---

def _require_document(document_id: int, db: Session) -> models.Document:
    doc = db.scalar(select(models.Document).where(models.Document.id == document_id))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


def _require_version(
    document_id: int, version_id: int, db: Session
) -> models.DocumentVersion:
    version = db.scalar(
        select(models.DocumentVersion).where(
            models.DocumentVersion.id == version_id,
            models.DocumentVersion.document_id == document_id,
        )
    )
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    return version


def _next_version_number(document_id: int, db: Session) -> int:
    latest = db.scalar(
        select(models.DocumentVersion.version_number)
        .where(models.DocumentVersion.document_id == document_id)
        .order_by(models.DocumentVersion.version_number.desc())
        .limit(1)
    )
    return (latest or 0) + 1


def _strip_markdown_fences(text: str) -> str:
    """Remove markdown code fences that an LLM may wrap around HTML output."""
    text = re.sub(r"^```(?:html)?\s*\n?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\n?```\s*$", "", text)
    return text.strip()
