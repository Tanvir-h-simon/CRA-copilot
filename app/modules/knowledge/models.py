from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Document(Base):
    """One ingested source document (e.g. the CRA regulation PDF).

    The chunks and their vectors live in the langchain-postgres table (langchain_pg_embedding).
    This table keeps track of WHICH documents are in the knowledge base and when they were indexed.
    """

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    file_name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    source_name: Mapped[str] = mapped_column(String(255))
    chunks: Mapped[int] = mapped_column(Integer, default=0)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
