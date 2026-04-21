from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class OnboardingChecklistUpdate(BaseModel):
    checklist_name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    is_mandatory: Optional[bool] = None


class OnboardingChecklistResponse(BaseModel):
    checklist_id: int
    checklist_name: Optional[str]
    description: Optional[str]
    category: Optional[str]
    is_mandatory: Optional[bool]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True