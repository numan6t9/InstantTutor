from pathlib import Path

from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.get_bind().connection.driver_connection.execute(
        Path(__file__).with_name("schema.sql").read_text()
    )


def downgrade():
    raise RuntimeError("Restore a verified snapshot into an isolated database")
