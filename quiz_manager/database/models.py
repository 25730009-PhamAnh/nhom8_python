"""Các bảng trong MySQL. Tên cột phải khớp với schema.sql; độ dài và luật không trùng cũng ghi ở file đó."""

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Lớp cha mà SQLAlchemy cần để khai báo bảng."""


class Level(Base):
    """Một cấp độ, ví dụ A1."""

    __tablename__ = "levels"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name}


class Topic(Base):
    """Một chủ đề, ví dụ GRAMMAR."""

    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name}


class Question(Base):
    """Một câu hỏi. `correct_index` là số thứ tự đáp án đúng, từ 1 đến 4."""

    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[str]
    topic: Mapped[str]
    question_text: Mapped[str]
    option_1: Mapped[str]
    option_2: Mapped[str]
    option_3: Mapped[str]
    option_4: Mapped[str]
    correct_index: Mapped[int]

    @property
    def options(self) -> tuple[str, str, str, str]:
        """4 đáp án theo đúng thứ tự."""
        return (self.option_1, self.option_2, self.option_3, self.option_4)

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
            "correct_text": self.options[self.correct_index - 1],
        }
