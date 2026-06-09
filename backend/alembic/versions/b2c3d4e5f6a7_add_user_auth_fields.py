from typing import Sequence, Union

revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, None] = 'c4d2e1f8b9a0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    pass

def downgrade() -> None:
    pass
