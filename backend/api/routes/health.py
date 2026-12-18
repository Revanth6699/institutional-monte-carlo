from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok", "service": "institutional-monte-carlo", "api_version": "v1"}
