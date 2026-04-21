from shared.db.db import engine
from shared.models.models import Base

print("Creating all tables...")
Base.metadata.create_all(bind=engine)
print("Done.")
