"""enable pgvector

Revision ID: 43d77a489a90
Revises: 
Create Date: 2026-12-12 22:53:53.583349

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '43d77a489a90'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Go forward
def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

# Downgrade
def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS vector")