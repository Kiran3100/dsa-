from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import List

from app.database.connection import get_db
from app.schemas.admin.tools_integration import (
    ToolsIntegrationCreate,
    ToolsIntegrationUpdate,
    ToolsIntegrationResponse,
)
from app.auth.dependencies import get_current_user
from app.admin_gateway.api.v1.services.tool_integration_service import (
    create_tool_integration_service,
    get_all_tool_integrations_service,
    get_tool_integration_service,
    update_tool_integration_service,
    delete_tool_integration_service,
)

router = APIRouter(tags=["Tools Integration"])


@router.post("", response_model=ToolsIntegrationResponse, status_code=status.HTTP_201_CREATED)
def create_tools_integration(
    payload: ToolsIntegrationCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return create_tool_integration_service(db, current_user.customer_id, payload)


@router.get("", response_model=List[ToolsIntegrationResponse])
def get_my_tools_integrations(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return get_all_tool_integrations_service(db, current_user.customer_id)


@router.get("/{tool_id}", response_model=ToolsIntegrationResponse)
def get_tools_integration(
    tool_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return get_tool_integration_service(db, tool_id, current_user.customer_id)


@router.put("/{tool_id}", response_model=ToolsIntegrationResponse)
def update_tools_integration(
    tool_id: int,
    payload: ToolsIntegrationUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return update_tool_integration_service(db, tool_id, current_user.customer_id, payload)


@router.delete("/{tool_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tools_integration(
    tool_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    delete_tool_integration_service(db, tool_id, current_user.customer_id)
    return None
