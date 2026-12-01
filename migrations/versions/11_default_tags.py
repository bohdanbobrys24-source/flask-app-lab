"""Add initial tags without replacing existing data."""
from alembic import op
import sqlalchemy as sa
revision = '11_default_tags'
down_revision = '10_social'
branch_labels = None
depends_on = None
NAMES = ('Технології','Навчання','Програмування','Ігри','Музика','Подорожі','Новини','Життя','Спорт','Ідеї')
def upgrade():
    tags = sa.table('tags', sa.column('name', sa.String))
    conn = op.get_bind()
    for name in NAMES:
        if conn.execute(sa.select(tags.c.name).where(tags.c.name == name)).first() is None:
            conn.execute(tags.insert().values(name=name))
def downgrade():
    # Preserve tags and their post associations on downgrade.
    pass
