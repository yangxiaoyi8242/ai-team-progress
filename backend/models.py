from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

# 创建数据库实例
db = SQLAlchemy()

class User(db.Model):
    """用户表"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin/member
    email = db.Column(db.String(100), unique=True, nullable=False)
    wecom_id = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    tasks = db.relationship('Task', backref='creator', lazy=True)
    progresses = db.relationship('Progress', backref='user', lazy=True)
    files = db.relationship('File', backref='file_uploader', lazy=True)

class Task(db.Model):
    """任务表"""
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(200), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # item/result
    leader = db.Column(db.String(50), nullable=False)
    standard = db.Column(db.Text, nullable=False)
    week_start = db.Column(db.Date, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    progresses = db.relationship('Progress', backref='task', lazy=True)
    files = db.relationship('File', backref='task', lazy=True)

class Progress(db.Model):
    """进度表"""
    __tablename__ = 'progress'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False)  # not_started/in_progress/completed
    percentage = db.Column(db.Integer, nullable=True)  # 0-100
    remark = db.Column(db.Text, nullable=True)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

class File(db.Model):
    """文件表"""
    __tablename__ = 'files'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(200), nullable=False)
    version = db.Column(db.String(20), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    wecom_file_id = db.Column(db.String(100), nullable=True)
    uploader = db.Column(db.String(50), nullable=False)
    upload_time = db.Column(db.DateTime, default=datetime.utcnow)
    version_remark = db.Column(db.Text, nullable=True)
