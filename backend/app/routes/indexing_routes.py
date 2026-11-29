from fastapi import APIRouter
from app.services.indexing_service import index_all

router = APIRouter(prefix="/api/indexing", tags=["Indexing"])


@router.post("/run")
def run_indexing():
    return index_all()
