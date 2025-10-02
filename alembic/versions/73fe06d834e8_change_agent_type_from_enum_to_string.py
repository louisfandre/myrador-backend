"""Change agent_type from enum to string

Revision ID: 73fe06d834e8
Revises: fix_agent_type_enum
Create Date: 2025-09-25 13:43:47.499889

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '73fe06d834e8'
down_revision = 'fix_agent_type_enum'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Change agent_type from enum to string
    op.alter_column('agents', 'agent_type', type_=sa.String(50))
    op.alter_column('agent_analyses', 'agent_type', type_=sa.String(50))


def downgrade() -> None:
    # Revert to enum
    op.alter_column('agents', 'agent_type', type_=sa.Enum('market_analyst', 'valuation_analyst', 'financial_analyst', 'conversation_agent', name='agenttype'))
    op.alter_column('agent_analyses', 'agent_type', type_=sa.Enum('market_analyst', 'valuation_analyst', 'financial_analyst', 'conversation_agent', name='agenttype'))
