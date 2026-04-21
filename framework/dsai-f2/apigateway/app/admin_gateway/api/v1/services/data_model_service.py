from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.admin.data_model import DataModelCreate, DataModelUpdate
from app.database.operations.data_model import (
    create_data_model,
    get_data_model,
    get_all_data_models,
    update_data_model,
    delete_data_model,
)


def create_data_model_service(db: Session, data: DataModelCreate, current_user: User):
    """Creates a new data model scoped to the current user."""
    return create_data_model(db, data, current_user)


def get_data_model_service(db: Session, data_model_id: int):
    """Fetches a single data model by ID."""
    return get_data_model(db, data_model_id)


def get_all_data_models_service(db: Session):
    """Fetches all data models."""
    return get_all_data_models(db)


def update_data_model_service(db: Session, data_model_id: int, data: DataModelUpdate):
    """Updates an existing data model."""
    return update_data_model(db, data_model_id, data)


def delete_data_model_service(db: Session, data_model_id: int):
    """Deletes a data model by ID."""
    return delete_data_model(db, data_model_id)
