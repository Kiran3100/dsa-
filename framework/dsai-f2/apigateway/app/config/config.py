"""
Replaces: config_loader.py + config.json
All config now comes from environment variables via settings.py
config.json is no longer needed.
"""
from app.config.settings import get_settings

settings = get_settings()

# # MySQL connection string (used by database/factory.py)
# MYSQL_DATABASE_URL = (
#     f"mysql+mysqlconnector://{settings.DB_USERNAME}:{settings.DB_PASSWORD}"
#     f"@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
# )

# Expose ENVIRONMENT for use across the app (replaces config_loader.ENVIRONMENT)
ENVIRONMENT = settings.ENVIRONMENT
