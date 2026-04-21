"""
Shared SQLAlchemy ORM operations.
These work for ALL relational DBs (MySQL, Postgres, Oracle, SQLServer).
SQLAlchemy handles dialect differences — operations do not need to change per DB.
Only sessions/ needs a different connection URL per DB.
"""
from app.database.operations.customer         import *  # noqa
from app.database.operations.user             import *  # noqa
from app.database.operations.licenses          import *  # noqa
from app.database.operations.file_storage     import *  # noqa
from app.database.operations.storage_provider import *  # noqa
from app.database.operations.idp_config       import *  # noqa
from app.database.operations.fusion_config    import *  # noqa
