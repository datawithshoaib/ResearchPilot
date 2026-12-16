"""Each signed-in user's archive of finished reports."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel

from app.api.deps import CurrentUser, get_service
from app.graph.models import Analyst
from app.schemas.research import Source
from app.services.reports import ReportStore
from app.services.research import ResearchService

router = APIRouter(prefix="/reports", tags=["reports"])

PAGE_SIZE = 50


def get_report_store(service: Annotated[ResearchService, Depends(get_service)]) -> ReportStore:
    return service.report_store


Store = Annotated[ReportStore, Depends(get_report_store)]


class ReportSummary(BaseModel):
    thread_id: str
    topic: str
    analysts: list[Analyst]
    sources: list[Source]
    created_at: datetime
    completed_at: datetime


class ReportDetail(ReportSummary):
    final_report: str


@router.get("", response_model=list[ReportSummary])
async def list_reports(store: Store, user: CurrentUser) -> list[ReportSummary]:
    """Newest first, without report bodies so the list stays light."""
    records = await store.list_for_user(user.id, limit=PAGE_SIZE)
    return [ReportSummary.model_validate(r.model_dump()) for r in records]


@router.get("/{thread_id}", response_model=ReportDetail)
async def get_report(thread_id: str, store: Store, user: CurrentUser) -> ReportDetail:
    record = await store.get_for_user(user.id, thread_id)
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found.")
    return ReportDetail.model_validate(record.model_dump())


@router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report(thread_id: str, store: Store, user: CurrentUser) -> Response:
    if not await store.delete_for_user(user.id, thread_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
