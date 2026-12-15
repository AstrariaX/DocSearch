from typing import Annotated
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import PositiveInt
from backend.common import Identity, Key, Page, PageNumber, PageSize, Result, paginate
from contracts import Document, Label
from . import service
from .schemas import CategoryName, Metadata, TagName

router = APIRouter(tags=["B · 文档管理"])


@router.get("/documents", response_model=Result[Page[Document]])
def documents(page: PageNumber = 1, page_size: PageSize = 20):
    return {"data": paginate(service.list_documents(), page, page_size)}


@router.post("/documents", status_code=201, response_model=Result[Identity])
def upload(file: Annotated[UploadFile, File()],
           title: Annotated[str, Form(min_length=1, max_length=200)],
           category_id: Annotated[PositiveInt | None, Form()] = None,
           tag_ids: Annotated[list[PositiveInt] | None, Form()] = None):
    data = file.file.read(20971521)
    if len(data) > 20971520:
        raise HTTPException(413)
    filename = (file.filename or "").replace(chr(92), "/").split("/")[-1].strip()
    if (not data or not title.strip() or len(filename) > 255 or not filename[:-4].strip()
            or not filename.lower().endswith((".pdf", ".txt")) or not filename.isprintable()):
        raise HTTPException(422)
    key = service.upload_document(data, filename, title.strip(), category_id, tuple(sorted(set(tag_ids or []))))
    return {"data": {"id": key}}


@router.get("/documents/{document_id}", response_model=Result[Document])
def document(document_id: Key):
    return {"data": service.get_document(document_id)}


@router.put("/documents/{document_id}", response_model=Result[None])
def update(document_id: Key, body: Metadata):
    service.update_document(document_id, body.title, body.category_id, tuple(sorted(set(body.tag_ids))))
    return {"data": None}


@router.delete("/documents/{document_id}", response_model=Result[None])
def delete(document_id: Key):
    service.delete_document(document_id)
    return {"data": None}


@router.get("/categories", response_model=Result[list[Label]])
def categories():
    return {"data": service.list_categories()}


@router.post("/categories", status_code=201, response_model=Result[Identity])
def create_category(body: CategoryName):
    return {"data": {"id": service.create_category(body.name)}}


@router.put("/categories/{category_id}", response_model=Result[None])
def rename_category(category_id: Key, body: CategoryName):
    service.rename_category(category_id, body.name)
    return {"data": None}


@router.delete("/categories/{category_id}", response_model=Result[None])
def delete_category(category_id: Key):
    service.delete_category(category_id)
    return {"data": None}


@router.get("/tags", response_model=Result[list[Label]])
def tags():
    return {"data": service.list_tags()}


@router.post("/tags", status_code=201, response_model=Result[Identity])
def create_tag(body: TagName):
    return {"data": {"id": service.create_tag(body.name)}}


@router.put("/tags/{tag_id}", response_model=Result[None])
def rename_tag(tag_id: Key, body: TagName):
    service.rename_tag(tag_id, body.name)
    return {"data": None}


@router.delete("/tags/{tag_id}", response_model=Result[None])
def delete_tag(tag_id: Key):
    service.delete_tag(tag_id)
    return {"data": None}
