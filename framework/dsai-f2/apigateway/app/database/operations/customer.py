from sqlalchemy.orm import Session
from app.models.customer import Customer
from app.models.user import User
from app.models.user_role import UserRole
from app.models.role import Role
from app.models.onboarding_checklist import OnboardingChecklist
from app.models.customer_onboarding_checklist import CustomerOnboardingChecklist
from app.schemas.admin.customer import CustomerCreate
from app.utils.helpers import generate_customer_code, hash_password
from fastapi import HTTPException


def register_customer(db: Session, data: CustomerCreate):

    # Check if username already exists
    existing_user = db.query(User).filter(User.username == data.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")

    # Check if user email already exists
    existing_user_email = db.query(User).filter(User.email == data.user_email).first()
    if existing_user_email:
        raise HTTPException(status_code=400, detail="User email already exists")

    # Check if company email already exists
    existing_company_email = db.query(Customer).filter(Customer.contact_email == data.company_email).first()
    if existing_company_email:
        raise HTTPException(status_code=400, detail="Company email already exists")

    try:
        # 1️⃣ Create Customer (Company)
        customer_code = generate_customer_code(db, data.company_name)
        db_customer = Customer(
            customer_code=customer_code,
            customer_name=data.company_name,
            contact_email=data.company_email,
            contact_phone=data.phone,
            contact_address=data.address,
            status=data.status
        )

        db.add(db_customer)
        db.commit()
        db.refresh(db_customer)

        # 2️⃣ Create Admin User for that Customer
        hashed_password = hash_password(data.password)
        admin_user = User(
            customer_id=db_customer.customer_id,
            first_name=data.first_name,
            last_name=data.last_name,
            username=data.username,
            password_hash=hashed_password,
            email=data.user_email,
            status=data.status
        )

        db.add(admin_user)
        db.commit()

        # 3️⃣ Add user role in the UserRole table
        customer_admin_role = db.query(Role).filter(Role.role_name == "CUSTOMER_ADMIN").first()

        if not customer_admin_role:
            raise Exception("CUSTOMER_ADMIN role not found")

        user_role = UserRole(
            user_id=admin_user.user_id,
            role_id=customer_admin_role.role_id
        )

        db.add(user_role)
        db.commit()

        # 4️⃣ Fetch all rows from onboarding_checklist and create an entry
        #    in customer_onboarding_checklist for each one, scoped to this customer
        checklist_items = db.query(OnboardingChecklist).all()

        for item in checklist_items:
            customer_checklist = CustomerOnboardingChecklist(
                customer_id=db_customer.customer_id,
                checklist_id=item.checklist_id,
                status="PENDING",
                completion_percentage=0
            )
            db.add(customer_checklist)

        db.commit()

        return db_customer

    except Exception as e:
        db.rollback()
        raise e


def get_all_customer(db: Session):
    return db.query(Customer).all()


def get_customer_by_id(db: Session, customer_id: int):
    customer = db.query(Customer).filter(
        Customer.customer_id == customer_id
    ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    return customer