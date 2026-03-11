from fastapi import APIRouter, Depends, status

from app.core.auth import CurrentUser, get_current_user
from app.schemas.jobs import JobEnqueue, JobEnqueueOut, JobStatusOut
from app.services import jobs as jobs_service

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobEnqueueOut, status_code=status.HTTP_202_ACCEPTED)
def enqueue_job(
    payload: JobEnqueue,
    user: CurrentUser = Depends(get_current_user),
) -> JobEnqueueOut:
    return jobs_service.enqueue(user.user_id, payload)


@router.get("/{job_id}", response_model=JobStatusOut)
def get_job_status(
    job_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> JobStatusOut:
    return jobs_service.get_status(user.user_id, job_id)
