from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '28c481aca37b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column('sessions', sa.Column('intro_narrative', sa.String(length=500), nullable=True))
    op.add_column('sessions', sa.Column('final_scene', sa.String(length=600), nullable=True))

def downgrade() -> None:
    op.drop_column('sessions', 'final_scene')
    op.drop_column('sessions', 'intro_narrative')
