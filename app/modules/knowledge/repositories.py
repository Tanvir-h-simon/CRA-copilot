from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.knowledge.models import Document


async def list_documents(db: AsyncSession) -> list[Document]:
    result = await db.scalars(select(Document).order_by(Document.id))
    return list(result)


async def delete_all_documents(db: AsyncSession) -> None:
    await db.execute(delete(Document))
    await db.commit()


async def create_document(
    db: AsyncSession, file_name: str, source_name: str, chunks: int
) -> Document:
    document = Document(file_name=file_name, source_name=source_name, chunks=chunks)
    db.add(document)
    await db.commit()
    await db.refresh(document)
    return document
