"""
Парсер XML-файлов иллюстрированного каталога деталей (S1000D, infoCode=941).

Извлекает:
  - метаданные модуля данных (система, наименование, дата выпуска)
  - позиции каталога деталей (каждый catalogSeqNumber → одна запись материала)
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from lxml import etree

# Пространства имён, встречающиеся в файлах S1000D 4.x
_NS = {
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
    "xlink": "http://www.w3.org/1999/xlink",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "dc": "http://www.purl.org/dc/elements/1.1/",
}


# ---------------------------------------------------------------------------
# Структуры данных
# ---------------------------------------------------------------------------

@dataclass
class МодульДанных:
    """Метаданные одного XML-файла (dmodule)."""
    код_модели: str = ""
    системный_код: str = ""
    код_подсистемы: str = ""
    код_подподсистемы: str = ""
    узловой_код: str = ""
    наименование_системы: str = ""
    тип_информации: str = ""
    дата_выпуска: Optional[date] = None
    номер_выпуска: str = ""
    код_предприятия: str = ""
    наименование_предприятия: str = ""
    файл_источник: str = ""


@dataclass
class ПозицияКаталога:
    """Одна строка каталога деталей (catalogSeqNumber / itemSeqNumber)."""
    номер_детали: str = ""
    код_производителя: str = ""
    наименование: str = ""
    количество_на_сборку: str = ""
    единица_измерения: str = ""
    уровень_иерархии: int = 0
    номер_позиции_на_рисунке: str = ""
    номер_рисунка: str = ""
    вариант_позиции: str = ""
    причина_выбора: str = ""
    # Ссылки на другие модули (для сборок)
    ссылки_на_модули: list[str] = field(default_factory=list)


@dataclass
class РезультатПарсинга:
    модуль: МодульДанных
    позиции: list[ПозицияКаталога]
    ошибки: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------

def _текст(элемент, xpath: str, default: str = "") -> str:
    """Возвращает текст первого найденного элемента или default."""
    найденные = элемент.xpath(xpath)
    if not найденные:
        return default
    узел = найденные[0]
    текст = узел.text if hasattr(узел, "text") else str(узел)
    return (текст or "").strip()


def _атрибут(элемент, xpath: str, атр: str, default: str = "") -> str:
    """Возвращает значение атрибута первого найденного элемента."""
    найденные = элемент.xpath(xpath)
    if not найденные:
        return default
    return (найденные[0].get(атр) or "").strip()


def _разобрать_дату(элемент) -> Optional[date]:
    """Разбирает <issueDate year=... month=... day=...>."""
    узлы = элемент.xpath(".//issueDate")
    if not узлы:
        return None
    у = узлы[0]
    try:
        return date(int(у.get("year")), int(у.get("month")), int(у.get("day")))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Парсинг секции идентификации
# ---------------------------------------------------------------------------

def _разобрать_метаданные(корень: etree._Element, путь_к_файлу: str) -> МодульДанных:
    модуль = МодульДанных(файл_источник=путь_к_файлу)

    секция = корень.find(".//identAndStatusSection")
    if секция is None:
        return модуль

    # Код модуля данных
    dm_code = секция.find(".//dmCode")
    if dm_code is not None:
        модуль.код_модели = dm_code.get("modelIdentCode", "")
        модуль.системный_код = dm_code.get("systemCode", "")
        модуль.код_подсистемы = dm_code.get("subSystemCode", "")
        модуль.код_подподсистемы = dm_code.get("subSubSystemCode", "")
        модуль.узловой_код = dm_code.get("assyCode", "")

    # Наименование системы и тип информации
    dm_title = секция.find(".//dmTitle")
    if dm_title is not None:
        tech = dm_title.find("techName")
        info = dm_title.find("infoName")
        модуль.наименование_системы = (tech.text or "").strip() if tech is not None else ""
        модуль.тип_информации = (info.text or "").strip() if info is not None else ""

    # Дата и номер выпуска
    модуль.дата_выпуска = _разобрать_дату(секция)
    issue_info = секция.find(".//issueInfo")
    if issue_info is not None:
        модуль.номер_выпуска = issue_info.get("issueNumber", "")

    # Предприятие-ответственный
    rpc = секция.find(".//responsiblePartnerCompany")
    if rpc is not None:
        модуль.код_предприятия = rpc.get("enterpriseCode", "")
        ename = rpc.find("enterpriseName")
        модуль.наименование_предприятия = (ename.text or "").strip() if ename is not None else ""

    return модуль


# ---------------------------------------------------------------------------
# Парсинг одной позиции каталога
# ---------------------------------------------------------------------------

def _разобрать_позицию(csn: etree._Element) -> ПозицияКаталога:
    """Разбирает один элемент <catalogSeqNumber>."""
    позиция = ПозицияКаталога(
        уровень_иерархии=int(csn.get("indenture", 0)),
        номер_позиции_на_рисунке=csn.get("item", ""),
        номер_рисунка=csn.get("figureNumber", ""),
    )

    isn = csn.find("itemSeqNumber")
    if isn is None:
        return позиция

    позиция.вариант_позиции = isn.get("itemSeqNumberValue", "")

    # Причина выбора (0=сборка-заголовок, 8=обычная деталь, и др.)
    rfs = isn.find("reasonForSelection")
    if rfs is not None:
        позиция.причина_выбора = rfs.get("reasonForSelectionValue", "")

    # Количество
    qty = isn.find("quantityPerNextHigherAssy")
    позиция.количество_на_сборку = (qty.text or "").strip() if qty is not None else ""

    # Номер детали и код производителя
    part_ref = isn.find("partRef")
    if part_ref is not None:
        позиция.номер_детали = part_ref.get("partNumberValue", "")
        позиция.код_производителя = part_ref.get("manufacturerCodeValue", "")

    # Наименование детали
    desc = isn.find(".//descrForPart")
    if desc is not None:
        позиция.наименование = (desc.text or "").strip()

    # Единица измерения
    uiq = isn.find(".//unitOfIssueQualificationSegment")
    if uiq is not None:
        позиция.единица_измерения = uiq.get("unitOfMeasure", "")

    # Ссылки на дочерние модули данных (для узлов-сборок)
    for dm_ref in isn.findall(".//partLocationSegment//dmCode"):
        код = (
            f"{dm_ref.get('modelIdentCode', '')}-"
            f"{dm_ref.get('systemDiffCode', '')}-"
            f"{dm_ref.get('systemCode', '')}-"
            f"{dm_ref.get('subSystemCode', '')}-"
            f"{dm_ref.get('subSubSystemCode', '')}-"
            f"{dm_ref.get('assyCode', '')}-"
            f"{dm_ref.get('disassyCode', '')}"
            f"{dm_ref.get('disassyCodeVariant', '')}-"
            f"{dm_ref.get('infoCode', '')}"
            f"{dm_ref.get('infoCodeVariant', '')}-"
            f"{dm_ref.get('itemLocationCode', '')}"
        )
        позиция.ссылки_на_модули.append(код)

    return позиция


# ---------------------------------------------------------------------------
# Основная функция парсинга файла
# ---------------------------------------------------------------------------

def разобрать_ipc_файл(
    путь_к_файлу: str,
    пропускать_без_номера: bool = True,
) -> РезультатПарсинга:
    """
    Разбирает один IPC XML-файл (S1000D, infoCode=941).

    Параметры
    ---------
    путь_к_файлу : str
        Абсолютный путь к XML-файлу.
    пропускать_без_номера : bool
        Если True, пропускает позиции, где номер детали равен «NA».

    Возвращает
    ----------
    РезультатПарсинга
    """
    ошибки: list[str] = []

    if not os.path.isfile(путь_к_файлу):
        return РезультатПарсинга(
            модуль=МодульДанных(файл_источник=путь_к_файлу),
            позиции=[],
            ошибки=[f"Файл не найден: {путь_к_файлу}"],
        )

    try:
        # recover=True позволяет парсить «грязные» XML с DTD-ссылками на PNG
        парсер = etree.XMLParser(recover=True, resolve_entities=False, load_dtd=False)
        дерево = etree.parse(путь_к_файлу, парсер)
        корень = дерево.getroot()
    except etree.XMLSyntaxError as exc:
        return РезультатПарсинга(
            модуль=МодульДанных(файл_источник=путь_к_файлу),
            позиции=[],
            ошибки=[f"Ошибка разбора XML: {exc}"],
        )

    модуль = _разобрать_метаданные(корень, путь_к_файлу)

    позиции: list[ПозицияКаталога] = []
    for csn in корень.iter("catalogSeqNumber"):
        try:
            позиция = _разобрать_позицию(csn)
        except Exception as exc:
            ошибки.append(f"Ошибка позиции {csn.get('item', '?')}: {exc}")
            continue

        # Пропускаем заголовки сборок (partNumberValue="NA") если нужно
        if пропускать_без_номера and позиция.номер_детали.upper() == "NA":
            continue

        позиции.append(позиция)

    return РезультатПарсинга(модуль=модуль, позиции=позиции, ошибки=ошибки)
