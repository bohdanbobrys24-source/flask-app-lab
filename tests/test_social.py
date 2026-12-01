import unittest
from io import BytesIO
from PIL import Image
from app import create_app
from app.extensions import db,bcrypt
from app.users.models import User
from app.post.models import Post,Follow,Like,Comment

class SocialTests(unittest.TestCase):
    def setUp(self):
        self.app=create_app('testing'); self.ctx=self.app.app_context(); self.ctx.push(); db.create_all()
        self.client=self.app.test_client()
        self.a=User(username='Alice',email='alice@example.com',password=bcrypt.generate_password_hash('Password123').decode())
        self.b=User(username='Bob',email='bob@example.com',password=bcrypt.generate_password_hash('Password123').decode())
        db.session.add_all([self.a,self.b]); db.session.commit()
        self.p=Post(title='Bob unique post',content='**Hello**',user_id=self.b.id); db.session.add(self.p); db.session.commit()
    def tearDown(self):
        db.session.remove(); db.drop_all(); self.ctx.pop()
    def login(self):
        self.client.post('/users/login',data={'name':'Alice','password':'Password123'})
    def test_permissions(self):
        self.assertEqual(self.client.get('/post/create').status_code,302); self.login()
        self.assertEqual(self.client.get(f'/post/{self.p.id}/edit').status_code,403)
        self.assertEqual(self.client.post(f'/post/{self.p.id}/delete').status_code,403)
        self.assertEqual(self.client.get('/social/admin').status_code,403)
    def test_follow_feed(self):
        self.login(); self.assertNotIn(b'Bob unique post',self.client.get('/social/feed').data)
        self.client.post(f'/social/follow/{self.b.id}'); self.assertIsNotNone(db.session.get(Follow,(self.a.id,self.b.id)))
        self.assertIn(b'Bob unique post',self.client.get('/social/feed').data)
        self.client.post(f'/social/follow/{self.b.id}'); self.assertIsNone(db.session.get(Follow,(self.a.id,self.b.id)))
    def test_like_comment(self):
        self.login(); pid=self.p.id
        self.assertEqual(self.client.post(f'/social/like/{pid}').status_code,302)
        self.assertIsNotNone(db.session.get(Like,(pid,self.a.id)))
        self.client.post(f'/social/like/{pid}'); self.assertIsNone(db.session.get(Like,(pid,self.a.id)))
        self.client.post(f'/social/comment/{pid}',data={'content':'hello'})
        c=db.session.scalar(db.select(Comment)); self.assertIsNotNone(c)
        self.client.post(f'/social/comment/{c.id}/edit',data={'content':'edited'}); self.assertEqual(c.content,'edited')
        self.assertIn(b'<strong>Hello</strong>',self.client.get(f'/post/{pid}').data)
        self.client.post(f'/social/comment/{c.id}/delete'); self.assertIsNone(db.session.get(Comment,c.id))
    def test_create_search_profile_admin(self):
        self.login(); self.assertEqual(self.client.get('/post/create').status_code,200)
        r=self.client.post('/post/create',data={'title':'My new post','content':'text','category':'news','enabled':'y','publish_date':'2026-11-28','author_id':self.b.id}); self.assertEqual(r.status_code,302)
        p=db.session.scalar(db.select(Post).where(Post.title=='My new post')); self.assertEqual(p.user_id,self.a.id)
        self.assertIn(b'My new post',self.client.get('/post/?q=My+new').data)
        self.assertEqual(self.client.post('/social/profile/edit',data={'bio':'My bio'}).status_code,302)
        self.assertIn(b'My bio',self.client.get(f'/social/profile/{self.a.id}').data)
        self.a.role='admin'; db.session.commit(); self.assertEqual(self.client.get('/social/admin').status_code,200)
