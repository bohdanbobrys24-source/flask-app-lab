import os, uuid, smtplib
from email.message import EmailMessage
from pathlib import Path
from flask import current_app
from PIL import Image, ImageOps
from markupsafe import Markup
import bleach
import mistune
from app.extensions import bcrypt

def verify_password(stored, password):
    try:
        return bcrypt.check_password_hash(stored, password)
    except (ValueError, TypeError):
        return False

def formatted(value):
    return Markup(bleach.clean(mistune.html(value or ''), tags=['p','br','strong','em','ul','ol','li','h1','h2','h3','blockquote','code','pre','a'], attributes={'a':['href','title']}, protocols=['http','https','mailto'], strip=True))

def save_image(file):
    if not file or not file.filename:
        return None
    try:
        with Image.open(file.stream) as img:
            if img.format not in ('JPEG','PNG','WEBP') or img.width * img.height > 16000000:
                raise ValueError('Неприпустиме зображення')
            img = ImageOps.exif_transpose(img).convert('RGB')
            img.thumbnail((1600,1600))
            name = uuid.uuid4().hex + '.jpg'
            folder = Path(current_app.instance_path) / 'social_uploads'
            folder.mkdir(parents=True, exist_ok=True)
            img.save(folder / name, 'JPEG', quality=85)
            return name
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ValueError('Завантажте коректне зображення JPG, PNG або WEBP.') from exc

def notify(user, subject, body):
    host = os.getenv('MAIL_HOST')
    if not host:
        current_app.logger.info('Email notification skipped: SMTP not configured')
        return
    try:
        msg = EmailMessage(); msg['From'] = os.environ['MAIL_FROM']; msg['To'] = user.email; msg['Subject'] = subject; msg.set_content(body)
        with smtplib.SMTP(host, int(os.getenv('MAIL_PORT','587')), timeout=5) as smtp:
            smtp.starttls()
            if os.getenv('MAIL_USERNAME'):
                smtp.login(os.environ['MAIL_USERNAME'], os.environ['MAIL_PASSWORD'])
            smtp.send_message(msg)
    except (OSError, smtplib.SMTPException, ValueError, KeyError):
        current_app.logger.exception('Email delivery failed')
