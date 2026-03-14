from sqlalchemy import Column, Integer, String, Text
from app.db import Base

class Game(Base):
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, index=True)
    event = Column(String)
    white = Column(String)
    black = Column(String)
    result = Column(String)
    pgn = Column(Text)