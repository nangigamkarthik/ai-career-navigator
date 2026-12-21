import os

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from app.config import database_url

engine = create_engine(
    database_url("navigator_migrate", os.environ["MIGRATION_PASSWORD"]),
    poolclass=NullPool,
    hide_parameters=True,
)
with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
