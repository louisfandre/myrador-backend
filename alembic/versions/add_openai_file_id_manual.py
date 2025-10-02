"""Add openai_file_id to documents

Revision ID: add_openai_file_id_manual
Revises: 73fe06d834e8
Create Date: 2025-09-25 14:45:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_openai_file_id_manual'
down_revision = '73fe06d834e8'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add openai_file_id column to documents table
    op.add_column('documents', sa.Column('openai_file_id', sa.String(255), nullable=True))


def downgrade() -> None:
    # Remove openai_file_id column from documents table
    op.drop_column('documents', 'openai_file_id')
