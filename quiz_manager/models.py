"""Các Model SQLAlchemy ánh xạ trực tiếp với bảng MySQL (không dùng cursor)."""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Level(db.Model):
    __tablename__ = "levels"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name}


class Topic(db.Model):
    __tablename__ = "topics"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name}


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    level = db.Column(db.String(20), nullable=False)
    topic = db.Column(db.String(50), nullable=False)
    question_text = db.Column(db.String(200), unique=True, nullable=False)
    option_1 = db.Column(db.String(45), nullable=False)
    option_2 = db.Column(db.String(45), nullable=False)
    option_3 = db.Column(db.String(45), nullable=False)
    option_4 = db.Column(db.String(45), nullable=False)
    correct_index = db.Column(db.Integer, nullable=False)

    @property
    def correct_text(self) -> str:
        options = [self.option_1, self.option_2, self.option_3, self.option_4]
        return options[self.correct_index - 1]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "level": self.level,
            "topic": self.topic,
            "question_text": self.question_text,
            "option_1": self.option_1,
            "option_2": self.option_2,
            "option_3": self.option_3,
            "option_4": self.option_4,
            "correct_index": self.correct_index,
            "correct_text": self.correct_text,
        }
