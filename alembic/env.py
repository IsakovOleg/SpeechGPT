import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, pool

from alembic import context
from app.db import Base

load_dotenv()
url = os.environ.get("DATABASE_URL", "sqlite:///./voice.db")

if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
