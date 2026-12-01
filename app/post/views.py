from datetime import datetime, timezone
from flask import render_template, redirect, url_for, flash, abort, request
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from sqlalchemy.orm import selectinload, joinedload
from app.extensions import db
from app.social_utils import save_image
from . import post_bp
from .models import Post, Tag
from .forms import PostForm

def can_manage(post):
    return current_user.is_authenticated and (current_user.id == post.user_id or current_user.role == 'admin')

def visible_posts():
    q = db.select(Post)
    if current_user.is_authenticated:
        if current_user.role != 'admin':
            q = q.where(db.or_(Post.is_active.is_(True), Post.user_id == current_user.id))
    else:
        q = q.where(Post.is_active.is_(True))
    return q

def listing(q, title):
    search = request.args.get('q','').strip()[:150]
    if search:
        q = q.where(db.or_(Post.title.contains(search, autoescape=True), Post.content.contains(search, autoescape=True)))
    q = q.options(joinedload(Post.user), selectinload(Post.tags), selectinload(Post.likes), selectinload(Post.comments)).order_by(Post.posted.desc(), Post.id.desc())
    pagination = db.paginate(q, page=max(1,request.args.get('page',1,type=int)), per_page=6, error_out=False)
    return render_template('all_posts.html', posts=pagination.items, pagination=pagination, q=search, title=title, delete_form=FlaskForm())

@post_bp.route('/')
def all_posts():
    return listing(visible_posts(), 'Усі публікації')

def post_form(post=None):
    form = PostForm(obj=post)
    form.tags.choices = [(t.id,t.name) for t in db.session.scalars(db.select(Tag).order_by(Tag.name))]
    if request.method == 'GET':
        form.publish_date.data = post.posted.date() if post else datetime.now(timezone.utc).date()
        if post:
            form.enabled.data = post.is_active
            form.tags.data = [t.id for t in post.tags]
    if form.validate_on_submit():
        try:
            image = save_image(form.image.data)
        except ValueError as exc:
            form.image.errors.append(str(exc))
        else:
            if post is None:
                post = Post(user_id=current_user.id)
                db.session.add(post)
            post.title = form.title.data; post.content = form.content.data; post.category = form.category.data
            post.is_active = form.enabled.data; post.posted = datetime.combine(form.publish_date.data, datetime.min.time())
            post.tags = list(db.session.scalars(db.select(Tag).where(Tag.id.in_(form.tags.data))))
            if image: post.image = image
            db.session.commit()
            flash('Публікацію збережено!', 'success')
            return redirect(url_for('posts.detail_post', post_id=post.id))
    return render_template('add_post.html', form=form, title='Редагування' if post else 'Нова публікація')

@post_bp.route('/create', methods=['GET','POST'])
@login_required
def create_post():
    return post_form()

@post_bp.route('/<int:post_id>/edit', methods=['GET','POST'])
@login_required
def edit_post(post_id):
    post = db.get_or_404(Post,post_id)
    if not can_manage(post): abort(403)
    return post_form(post)

@post_bp.route('/<int:post_id>/delete', methods=['POST'])
@login_required
def delete_post(post_id):
    post = db.get_or_404(Post,post_id)
    if not can_manage(post): abort(403)
    if not FlaskForm().validate_on_submit(): abort(400)
    db.session.delete(post); db.session.commit()
    return redirect(url_for('posts.all_posts'))

@post_bp.route('/<int:post_id>')
def detail_post(post_id):
    post = db.get_or_404(Post,post_id)
    if not post.is_active and not can_manage(post): abort(404)
    return render_template('detail_post.html', post=post, title=post.title, action_form=FlaskForm(), can_manage=can_manage(post))
