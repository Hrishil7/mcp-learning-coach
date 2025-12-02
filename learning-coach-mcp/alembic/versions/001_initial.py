"""Initial schema

Revision ID: 001
Revises:
Create Date: 2024-05-22 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import text
import os

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Read the SQL file
    migration_file = os.path.join(os.path.dirname(__file__), '../../migrations/001_initial_schema.sql')
    with open(migration_file, 'r') as f:
        sql = f.read()

    # Execute the SQL
    # We split by ; to execute statements individually if needed, but op.execute handles blocks usually.
    # However, for things like CREATE EXTENSION or function definitions, it's safer to run as one block or split carefully.
    # The simplest is to just pass the whole thing.
    op.execute(text(sql))


def downgrade() -> None:
    # We could implement a reverse, but for this task, we just focus on up.
    pass
