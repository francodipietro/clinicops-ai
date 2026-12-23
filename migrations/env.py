"""Alembic environment for the local synthetic dataset store."""

import os

from alembic import context
from sqlalchemy import create_engine

url = os.environ.get(
    "CLINICOPS_DATABASE_URL",
    "postgresql+psycopg://clinicops:clinicops_local_only@127.0.0.1:55432/clinicops",
)
if url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg://", 1)

if context.is_offline_mode():
    context.configure(url=url, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
