from sqlalchemy import create_engine

def get_connection():
    user = "root"
    password = "mysql"
    host = "localhost"
    port = "3306"
    db = "dynamic_pricing"

    engine = create_engine(
        f"mysql+pymysql://{user}:{password}@{host}:{port}/{db}"
    )
    return engine