"""
SQLAlchemy-модели промежуточной базы данных.
Имена таблиц и столбцов — на русском языке.
"""
from datetime import datetime

from sqlalchemy import (
    Column, Date, DateTime, ForeignKey,
    Integer, String, Text, create_engine,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class МодульДанных(Base):
    """Метаданные одного IPC XML-файла (источник материалов)."""

    __tablename__ = "модули_данных"

    id                      = Column("id",                      Integer, primary_key=True, autoincrement=True)
    код_модели              = Column("код_модели",              String(20),  nullable=False)
    системный_код           = Column("системный_код",           String(5),   nullable=False)
    код_подсистемы          = Column("код_подсистемы",          String(5),   nullable=False, default="")
    узловой_код             = Column("узловой_код",             String(5),   nullable=False, default="")
    наименование_системы    = Column("наименование_системы",    String(300), nullable=False, default="")
    тип_информации          = Column("тип_информации",          String(100), nullable=False, default="")
    дата_выпуска            = Column("дата_выпуска",            Date,        nullable=True)
    номер_выпуска           = Column("номер_выпуска",           String(5),   nullable=False, default="")
    код_предприятия         = Column("код_предприятия",         String(10),  nullable=False, default="")
    наименование_предприятия = Column("наименование_предприятия", String(200), nullable=False, default="")
    файл_источник           = Column("файл_источник",           Text,        nullable=False)
    дата_парсинга           = Column("дата_парсинга",           DateTime,    nullable=False, default=datetime.now)

    материалы = relationship("Материал", back_populates="модуль", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<МодульДанных id={self.id} система={self.системный_код} '{self.наименование_системы}'>"


class Материал(Base):
    """Одна позиция каталога деталей (строка из catalogSeqNumber)."""

    __tablename__ = "материалы"

    id                      = Column("id",                      Integer, primary_key=True, autoincrement=True)
    номер_детали            = Column("номер_детали",            String(40),  nullable=False, index=True)
    код_производителя       = Column("код_производителя",       String(10),  nullable=False, default="")
    наименование            = Column("наименование",            String(500), nullable=False, default="")
    количество_на_сборку    = Column("количество_на_сборку",    String(10),  nullable=False, default="")
    единица_измерения       = Column("единица_измерения",       String(5),   nullable=False, default="")
    уровень_иерархии        = Column("уровень_иерархии",        Integer,     nullable=False, default=0)
    номер_позиции_на_рисунке = Column("номер_позиции_на_рисунке", String(10), nullable=False, default="")
    номер_рисунка           = Column("номер_рисунка",           String(10),  nullable=False, default="")
    вариант_позиции         = Column("вариант_позиции",         String(5),   nullable=False, default="")
    причина_выбора          = Column("причина_выбора",          String(5),   nullable=False, default="")
    статус_загрузки         = Column("статус_загрузки",         String(20),  nullable=False, default="новый",  index=True)
    номер_материала_sap     = Column("номер_материала_sap",     String(18),  nullable=True)
    дата_создания           = Column("дата_создания",           DateTime,    nullable=False, default=datetime.now)

    id_модуля = Column("id_модуля", Integer, ForeignKey("модули_данных.id"), nullable=False, index=True)
    модуль    = relationship("МодульДанных", back_populates="материалы")

    записи_журнала = relationship("ЗаписьЖурнала", back_populates="материал", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Материал id={self.id} '{self.номер_детали}' '{self.наименование[:30]}'>"


class ЗаписьЖурнала(Base):
    """Журнал операций загрузки в SAP."""

    __tablename__ = "журнал_загрузки"

    id              = Column("id",              Integer,  primary_key=True, autoincrement=True)
    дата_операции   = Column("дата_операции",   DateTime, nullable=False, default=datetime.now)
    результат       = Column("результат",       String(20), nullable=False)   # успех / ошибка
    сообщение_sap   = Column("сообщение_sap",   Text,     nullable=True)
    пользователь_sap = Column("пользователь_sap", String(12), nullable=True)

    id_материала = Column("id_материала", Integer, ForeignKey("материалы.id"), nullable=False, index=True)
    материал     = relationship("Материал", back_populates="записи_журнала")

    def __repr__(self) -> str:
        return f"<ЗаписьЖурнала id={self.id} результат={self.результат}>"


def создать_движок(путь_к_бд: str):
    """Создаёт SQLAlchemy-движок и все таблицы (если не существуют)."""
    движок = create_engine(f"sqlite:///{путь_к_бд}", echo=False)
    Base.metadata.create_all(движок)
    return движок
