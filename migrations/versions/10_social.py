from alembic import op
import sqlalchemy as sa
revision='10_social'
down_revision='08db383e5fa7'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('users',sa.Column('role',sa.String(20),nullable=False,server_default='user'))
    op.add_column('users',sa.Column('bio',sa.Text(),nullable=False,server_default=''))
    op.add_column('users',sa.Column('avatar',sa.String(100)))
    op.add_column('posts',sa.Column('image',sa.String(100)))
    op.create_table('comments',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('post_id',sa.Integer(),sa.ForeignKey('posts.id'),nullable=False),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),nullable=False),sa.Column('content',sa.Text(),nullable=False),sa.Column('created_at',sa.DateTime(),nullable=False))
    op.create_table('likes',sa.Column('post_id',sa.Integer(),sa.ForeignKey('posts.id'),primary_key=True),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),primary_key=True))
    op.create_table('follows',sa.Column('follower_id',sa.Integer(),sa.ForeignKey('users.id'),primary_key=True),sa.Column('followed_id',sa.Integer(),sa.ForeignKey('users.id'),primary_key=True),sa.CheckConstraint('follower_id != followed_id',name='ck_follows_no_self_follow'))

def downgrade():
    for table in ('follows','likes','comments'): op.drop_table(table)
    with op.batch_alter_table('posts') as batch: batch.drop_column('image')
    with op.batch_alter_table('users') as batch:
        for col in ('avatar','bio','role'): batch.drop_column(col)
