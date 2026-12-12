from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel

from app.ingest.parse import extract_pages, split_clauses
from app.store import audit, documents, latest_version, new_id, now
from app.tenants import get_tenant

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_EXTENSIONS = (".pdf", ".docx", ".txt", ".md")


class DocumentUpdate(BaseModel):
    text: str


@router.post("")
async def upload_document(file: UploadFile, tenant: str = Depends(get_tenant)):
    filename = file.filename or "document"
    if not filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(status_code=400, detail=f"Allowed types: {', '.join(ALLOWED_EXTENSIONS)}")
    data = await file.read()
    try:
        pages = extract_pages(filename, data)
        clauses = split_clauses(pages)
        note = "parsed" if clauses else "no numbered clauses found"
        version = {"version": 1, "text": "\n".join(pages), "clauses": clauses, "created_at": now(), "note": note}
    except Exception as e:  # unreadable file is stored with a note, not silently dropped
        version = {"version": 1, "text": "", "clauses": [], "created_at": now(),
                   "note": f"could not parse: {type(e).__name__}"}
    doc_id = new_id("doc")
    documents[doc_id] = {"id": doc_id, "tenant": tenant, "title": filename, "versions": [version]}
    audit(tenant, "user", "document.uploaded",
          details={"document_id": doc_id, "title": filename, "clauses": len(version["clauses"])})
    return documents[doc_id]


@router.get("")
def list_documents(tenant: str = Depends(get_tenant)):
    return [d for d in documents.values() if d["tenant"] == tenant]


@router.patch("/{doc_id}")
def update_document(doc_id: str, body: DocumentUpdate, tenant: str = Depends(get_tenant)):
    doc = documents.get(doc_id)
    if not doc or doc["tenant"] != tenant:
        raise HTTPException(status_code=404, detail="Document not found")
    version = len(doc["versions"]) + 1
    doc["versions"].append({
        "version": version, "text": body.text, "clauses": split_clauses([body.text]),
        "created_at": now(), "note": "manual edit",
    })
    audit(tenant, "user", "document.edited", details={"document_id": doc_id, "version": version})
    return doc
