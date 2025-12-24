# models.py
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    lists = db.relationship('List', backref='category', cascade="all, delete-orphan")

class List(db.Model):
    __tablename__ = 'lists'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    tasks = db.relationship('Task', backref='list', cascade="all, delete-orphan")

class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    priority = db.Column(db.String(20), nullable=False, default="Medium")  # Low, Medium, High
    deadline = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Pending")  # Pending, Completed
    list_id = db.Column(db.Integer, db.ForeignKey('lists.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
