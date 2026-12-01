from flask import Blueprint, render_template, request, redirect, url_for, abort, flash, current_app, send_from_directory
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length
from app.extensions import db, bcrypt
from app.users.models import User
from app.post.models import Post, Comment, Like, Follow
from app.post.views import listing, visible_posts, can_manage
from app.social_utils import save_image, notify
from pathlib import Path
import click

bp = Blueprint('social', __name__, url_prefix='/social')

class ProfileForm(FlaskForm):
    bio = TextAreaField('Про себе', validators=[Length(max=1000)])
    avatar = FileField('Аватар', validators=[FileAllowed(['jpg','jpeg','png','webp'])])
    submit = SubmitField('Зберегти')

class CommentForm(FlaskForm):
    content = TextAreaField('Коментар', validators=[DataRequired(), Length(max=2000)])
    submit = SubmitField('Зберегти')

def require_form():
    if not FlaskForm().validate_on_submit(): abort(400)

def get_post(pid):
    post = db.get_or_404(Post,pid)
    if not post.is_active and not can_manage(post): abort(404)
    return post

@bp.route('/media/<name>')
def media(name):
    return send_from_directory(Path(current_app.instance_path)/'social_uploads', name)

@bp.route('/feed')
@login_required
def feed():
    followed = db.select(Follow.followed_id).where(Follow.follower_id == current_user.id)
    return listing(visible_posts().where(db.or_(Post.user_id.in_(followed), Post.user_id == current_user.id)), 'Моя стрічка')

@bp.route('/people')
def people():
    q = request.args.get('q','').strip()[:100]
    query = db.select(User).where(User.username.contains(q,autoescape=True)).order_by(User.username)
    pagination = db.paginate(query, page=max(1,request.args.get('page',1,type=int)),per_page=10,error_out=False)
    return render_template('social_people.html', pagination=pagination,q=q)

@bp.route('/profile/<int:uid>')
def profile(uid):
    user = db.get_or_404(User,uid)
    following = current_user.is_authenticated and db.session.get(Follow,(current_user.id,uid)) is not None
    followers = db.session.scalars(db.select(User).join(Follow,Follow.follower_id==User.id).where(Follow.followed_id==uid)).all()
    follows = db.session.scalars(db.select(User).join(Follow,Follow.followed_id==User.id).where(Follow.follower_id==uid)).all()
    posts = db.session.scalars(visible_posts().where(Post.user_id==uid).order_by(Post.posted.desc()).limit(20)).all()
    return render_template('social_profile.html', user=user, following=following, followers=followers, follows=follows, posts=posts, form=FlaskForm())

@bp.route('/profile/edit', methods=['GET','POST'])
@login_required
def edit_profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        try: image = save_image(form.avatar.data)
        except ValueError as exc: form.avatar.errors.append(str(exc))
        else:
            current_user.bio = form.bio.data or ''
            if image: current_user.avatar = image
            db.session.commit()
            return redirect(url_for('social.profile',uid=current_user.id))
    return render_template('social_form.html', form=form,title='Редагування профілю')

@bp.post('/follow/<int:uid>')
@login_required
def follow(uid):
    require_form(); user = db.get_or_404(User,uid)
    if uid == current_user.id: abort(400)
    item = db.session.get(Follow,(current_user.id,uid))
    if item: db.session.delete(item)
    else: db.session.add(Follow(follower_id=current_user.id,followed_id=uid))
    db.session.commit()
    if not item: notify(user,'Нова підписка',f'{current_user.username} підписався на вас.')
    return redirect(url_for('social.profile',uid=uid))

@bp.post('/like/<int:pid>')
@login_required
def like(pid):
    require_form(); post = get_post(pid)
    item = db.session.get(Like,(pid,current_user.id))
    if item: db.session.delete(item)
    else: db.session.add(Like(post_id=pid,user_id=current_user.id))
    db.session.commit()
    return redirect(url_for('posts.detail_post',post_id=pid))

@bp.post('/comment/<int:pid>')
@login_required
def comment(pid):
    post = get_post(pid); form = CommentForm()
    if not form.validate_on_submit(): abort(400)
    db.session.add(Comment(post_id=pid,user_id=current_user.id,content=form.content.data)); db.session.commit()
    if post.user and post.user_id != current_user.id: notify(post.user,'Новий коментар',f'{current_user.username} прокоментував вашу публікацію.')
    return redirect(url_for('posts.detail_post',post_id=pid))

def managed_comment(cid):
    item = db.get_or_404(Comment,cid)
    if item.user_id != current_user.id and current_user.role != 'admin': abort(403)
    return item

@bp.route('/comment/<int:cid>/edit',methods=['GET','POST'])
@login_required
def edit_comment(cid):
    item = managed_comment(cid); form = CommentForm(obj=item)
    if form.validate_on_submit():
        item.content = form.content.data; db.session.commit()
        return redirect(url_for('posts.detail_post',post_id=item.post_id))
    return render_template('social_form.html',form=form,title='Редагування коментаря')

@bp.post('/comment/<int:cid>/delete')
@login_required
def delete_comment(cid):
    require_form(); item = managed_comment(cid); pid = item.post_id
    db.session.delete(item); db.session.commit()
    return redirect(url_for('posts.detail_post',post_id=pid))

def require_admin():
    if current_user.role != 'admin': abort(403)

@bp.route('/admin')
@login_required
def admin():
    require_admin()
    return render_template('social_admin.html', users=db.session.scalars(db.select(User).order_by(User.id)).all(), posts=db.session.scalars(db.select(Post)).all(), comments=db.session.scalars(db.select(Comment)).all(),form=FlaskForm())

@bp.post('/admin/user/<int:uid>/role')
@login_required
def role(uid):
    require_admin(); require_form(); user=db.get_or_404(User,uid)
    if uid==current_user.id: abort(400)
    user.role='user' if user.role=='admin' else 'admin'; db.session.commit()
    return redirect(url_for('social.admin'))

@bp.post('/admin/user/<int:uid>/delete')
@login_required
def delete_user(uid):
    require_admin(); require_form(); user=db.get_or_404(User,uid)
    if uid==current_user.id: abort(400)
    db.session.execute(db.delete(Follow).where(db.or_(Follow.follower_id==uid,Follow.followed_id==uid)))
    db.session.execute(db.delete(Like).where(Like.user_id==uid))
    db.session.execute(db.delete(Comment).where(Comment.user_id==uid))
    db.session.delete(user); db.session.commit()
    return redirect(url_for('social.admin'))

def register_cli(app):
    @app.cli.command('make-admin')
    @click.argument('username')
    def make_admin(username):
        user=db.session.scalar(db.select(User).where(User.username==username))
        if not user: raise click.ClickException('Користувача не знайдено')
        user.role='admin'; db.session.commit(); click.echo('Роль адміністратора встановлено')
    @app.cli.command('reset-password')
    @click.argument('username')
    @click.password_option()
    def reset_password(username,password):
        user=db.session.scalar(db.select(User).where(User.username==username))
        if not user or len(password)<8 or len(password.encode())>72: raise click.ClickException('Перевірте ім’я та пароль (8 символів мінімум, 72 байти максимум)')
        user.password=bcrypt.generate_password_hash(password).decode(); db.session.commit()
