"""Compteurs journaliers agrégés facultatifs, pas de session, IP, texte ou GPS."""
from datetime import date
from sqlalchemy import Date, String, Integer, text, delete
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import insert
from datetime import timedelta

EVENTS = {"opened", "clarify", "blocked", "guidance", "complete"}

class Base(DeclarativeBase):
    pass

class DailyMetric(Base):
    __tablename__ = "medai_daily_metrics"
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    event: Mapped[str] = mapped_column(String(20), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, nullable=False)

def init():
    from app.database import engine
    Base.metadata.create_all(engine)

def record(event: str):
    if event not in EVENTS:
        return
    from app.database import engine
    table = DailyMetric.__table__
    stmt = insert(table).values(day=date.today(), event=event, count=1)
    stmt = stmt.on_conflict_do_update(index_elements=[table.c.day, table.c.event],
                                     set_={"count": table.c.count + 1})
    with engine.begin() as conn:
        conn.execute(stmt)
        conn.execute(delete(table).where(table.c.day < date.today() - timedelta(days=30)))

if __name__ == "__main__":
    init()
    print("Table de compteurs agrégés prête.")
