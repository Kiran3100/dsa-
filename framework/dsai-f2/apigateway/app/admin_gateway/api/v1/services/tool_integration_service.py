from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.schemas.admin.tools_integration import ToolsIntegrationCreate, ToolsIntegrationUpdate
from app.database.operations.tools_integration import (
    create_tool,
    get_all_tools,
    get_tool_by_id,
    update_tool,
    delete_tool,
)


def create_tool_integration_service(db: Session, customer_id: int, payload: ToolsIntegrationCreate):
    """Creates a new tool integration for the given customer."""
    return create_tool(db, customer_id, payload)


def get_all_tool_integrations_service(db: Session, customer_id: int):
    """Fetches all tool integrations belonging to the given customer."""
    return get_all_tools(db, customer_id)


def get_tool_integration_service(db: Session, tool_id: int, customer_id: int):
    """
    Fetches a single tool integration by ID, scoped to the customer.
    Raises 404 if not found.
    """
    record = get_tool_by_id(db, tool_id, customer_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


def update_tool_integration_service(
    db: Session, tool_id: int, customer_id: int, payload: ToolsIntegrationUpdate
):
    """
    Updates an existing tool integration.
    Raises 404 if the record does not exist or does not belong to the customer.
    """
    record = get_tool_by_id(db, tool_id, customer_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return update_tool(db, record, payload)


def delete_tool_integration_service(db: Session, tool_id: int, customer_id: int):
    """
    Deletes a tool integration.
    Raises 404 if the record does not exist or does not belong to the customer.
    """
    record = get_tool_by_id(db, tool_id, customer_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    delete_tool(db, record)
