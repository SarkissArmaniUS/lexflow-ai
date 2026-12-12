from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel

from app.store import audit, documents, new_id, now
from app.tenants import get_tenant

router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentUpdate(BaseModel):
    text: str


@router.post("")
async def upload_document(file: UploadFile, tenant: str = Depends(get_tenant)):
    content = await file.read()
    doc_id = new_id("doc")
    documents[doc_id] = {
        "id": doc_id,
        "tenant": tenant,
        "title": file.filename,
        "original_size": len(content),
        # TODO: extract text via DocParseAI (PDF/DOCX, page and clause numbers)
        "versions": [{"version": 1, "text": None, "created_at": now(), "note": "parsing pending"}],
    }
    audit(tenant, "user", "document.uploaded", details={"document_id": doc_id, "title": file.filename})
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
    doc["versions"].append({"version": version, "text": body.text, "created_at": now(), "note": "manual edit"})
    audit(tenant, "user", "document.edited", details={"document_id": doc_id, "version": version})
    return doc
