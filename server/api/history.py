from fastapi import APIRouter, HTTPException, Query

from services import history_service
from models.history import HistoryListResponse, HistoryDetail
from utils.logger import logger

router = APIRouter(prefix="/history", tags=["History"])


@router.get("/", response_model=HistoryListResponse)
async def get_upload_history(
    status: str = Query("all", description="Filter by status: success, error, all"),
    track: str = Query("all", description="Filter by track: alpha, beta, production, all"),
    search: str = Query(None, description="Search query"),
    from_date: str = Query(None, description="Start date (ISO 8601)"),
    to_date: str = Query(None, description="End date (ISO 8601)"),
    limit: int = Query(50, description="Max items to return", ge=1, le=100),
    offset: int = Query(0, description="Offset for pagination", ge=0)
):
    """
    Get upload history with optional filters.

    Returns paginated list of uploads with filtering options.
    """
    logger.info(f"Fetching upload history: status={status}, track={track}")

    result = await history_service.get_history(
        status=status,
        track=track,
        search=search,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset
    )

    return result


@router.get("/{upload_id}", response_model=HistoryDetail)
async def get_upload_details(upload_id: str):
    """
    Get detailed information about a specific upload.

    Returns full details including API response, errors, and git info.
    """
    logger.info(f"Fetching upload details: {upload_id}")

    result = await history_service.get_upload_details(upload_id)

    if not result:
        raise HTTPException(status_code=404, detail="Upload not found")

    return result
