"""Fix AgentType enum values

Revision ID: fix_agent_type_enum
Revises: add_agent_models
Create Date: 2025-09-25 11:40:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fix_agent_type_enum'
down_revision = 'add_agent_models'
branch_labels = None
depends_on = None


def upgrade():
    # Drop and recreate the enum type with correct values
    op.execute('ALTER TYPE agenttype RENAME TO agenttype_old')
    op.execute("CREATE TYPE agenttype AS ENUM ('market_analyst', 'valuation_analyst', 'financial_analyst', 'conversation_agent')")
    op.execute('ALTER TABLE agents ALTER COLUMN agent_type TYPE agenttype USING agent_type::text::agenttype')
    op.execute('ALTER TABLE agent_analyses ALTER COLUMN agent_type TYPE agenttype USING agent_type::text::agenttype')
    op.execute('DROP TYPE agenttype_old CASCADE')


def downgrade():
    # Revert to old enum values
    op.execute('ALTER TYPE agenttype RENAME TO agenttype_old')
    op.execute("CREATE TYPE agenttype AS ENUM ('MARKET_ANALYST', 'VALUATION_ANALYST', 'FINANCIAL_ANALYST', 'CONVERSATION_AGENT')")
    op.execute('ALTER TABLE agents ALTER COLUMN agent_type TYPE agenttype USING agent_type::text::agenttype')
    op.execute('ALTER TABLE agent_analyses ALTER COLUMN agent_type TYPE agenttype USING agent_type::text::agenttype')
    op.execute('DROP TYPE agenttype_old CASCADE')
