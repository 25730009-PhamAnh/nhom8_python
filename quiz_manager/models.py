"""Nối các bảng dùng chung trong database/models.py với Flask."""

from flask_sqlalchemy import SQLAlchemy

from database.models import Base, Level, Question, Topic

__all__ = ["Level", "Question", "Topic", "db"]

db = SQLAlchemy()
Base.query = db.session.query_property()  # để viết được Question.query, Level.query, Topic.query
