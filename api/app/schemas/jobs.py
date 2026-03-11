from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict, Field, constr

JobTypeStr = constr(strip_whitespace=True, min_length=1, max_length=64)


class JobEnqueue(BaseModel):
    type: JobTypeStr = Field(..., description="Job type")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Job payload")


class JobErrorOut(BaseModel):
    code: str
    message: str


class JobStatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    job_id: str
    type: JobTypeStr
    status: JobTypeStr
    attempt: int
    max_attempts: int
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    error: Optional[JobErrorOut] = None


class JobEnqueueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    job_id: str
    status: JobTypeStr
    attempt: int
    max_attempts: int
    created_at: datetime
