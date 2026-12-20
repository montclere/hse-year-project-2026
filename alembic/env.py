from pathlib import Path

from dotenv import load_dotenv

from alembic import context
from dnd_rag.db.database import open_database
from dnd_rag.db.models import Base

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
engine = open_database()
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
