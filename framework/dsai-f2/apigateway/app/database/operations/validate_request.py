# app/database/operations/mysql_ops.py

from sqlalchemy.orm import Session
from app.models.user import User
from app.models.customer import Customer
from app.models.licenses import Licenses
from datetime import datetime

def validate_tenant_and_user(db, tenant_code, username, api_key):

        result = (
            db.query(User.user_id, Customer.customer_id)
            .join(Customer, User.customer_id == Customer.customer_id)
            .join(Licenses, Licenses.customer_id == Customer.customer_id)
            .filter(
                Customer.customer_code == tenant_code,
                User.username == username,
                Licenses.api_key == api_key,
                Licenses.status == "ACTIVE",
                User.status == "ACTIVE",
                ((Licenses.end_date == None) | (Licenses.end_date >= datetime.now()))
            )
            .first()
        )

        if result:
            return {
                "user_id": result.user_id,
                "customer_id": result.customer_id
            }

        return None