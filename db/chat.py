from db.connection import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, ForeignKey, String, Text


class Chat(Base):
    __tablename__ = "chats"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    thread_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("threads.id"),
        nullable=False
    )

    role: Mapped[str] = mapped_column(String(100))
    
    message: Mapped[str] = mapped_column(Text)