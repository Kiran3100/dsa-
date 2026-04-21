from pydantic import BaseModel
from typing import Optional, List
from enum import Enum


class ChecklistStatusEnum(str, Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"


# Single row update object inside the list
class CustomerChecklistItemUpdate(BaseModel):
    checklist_id: int
    status: Optional[ChecklistStatusEnum] = None
    completion_percentage: Optional[int] = None


# Payload — list of row update objects
class CustomerChecklistBulkUpdate(BaseModel):
    items: List[CustomerChecklistItemUpdate]


# Single row in response
class CustomerChecklistItemResponse(BaseModel):
    customer_checklist_id: int
    customer_id: int
    checklist_id: int
    status: Optional[ChecklistStatusEnum]
    completion_percentage: Optional[int]

    class Config:
        from_attributes = True


# Full response — list of updated rows
class CustomerChecklistBulkResponse(BaseModel):
    updated_count: int
    items: List[CustomerChecklistItemResponse]