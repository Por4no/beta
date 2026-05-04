"""
Сканирование папки с исходными файлами S1000D.
Возвращает только XML-файлы иллюстрированного каталога деталей (infoCode=941).
"""
import os
import re
from typing import Iterator

# Шаблон имени файла DMC по стандарту S1000D 4.x:
# DMC-<модель>-<diffCode>-<sys(3)>-<subSys+subSubSys(2)>-<assy(2)>-<disassy(2)><disVar(1)>-<infoCode(3)><infoVar(1)>-<loc(1)>_<выпуск>_<язык>.xml
# Пример: DMC-ANSAT-A-021-21-00-00A-941A-A_002_ru-RU.xml
_ШАБЛОН_DMC = re.compile(
    r"DMC-(?P<модель>[^-]+)-(?P<diff_code>[A-Z])-"
    r"(?P<система>\d{3})-(?P<пс_ппс>\d{2})-"
    r"(?P<узел>\d{2})-(?P<разузел>\d{2})(?P<вар_разузла>[A-Z])-"
    r"(?P<infoCode>\d{3})(?P<infoCodeVariant>[A-Z])-"
    r"(?P<itemLocation>[A-Z])_"
    r"(?P<выпуск>\d+)_"
    r"(?P<язык>[a-zA-Z]{2}-[a-zA-Z]{2})\.xml$",
)


def _разобрать_имя_файла(имя: str) -> dict | None:
    """Разбирает имя файла DMC и возвращает словарь атрибутов или None."""
    совпадение = _ШАБЛОН_DMC.match(имя)
    if not совпадение:
        return None
    return совпадение.groupdict()


def найти_ipc_файлы(
    папка: str,
    ipc_info_code: str = "941",
    код_модели: str | None = None,
) -> Iterator[tuple[str, dict]]:
    """
    Рекурсивно обходит ``папка`` и возвращает пары
    (полный_путь, атрибуты_имени_файла) для каждого IPC XML-файла.

    Фильтрует:
    - только .xml файлы
    - только файлы с именем по шаблону DMC
    - только infoCode == ipc_info_code (по умолчанию «941»)
    - если задан код_модели — только файлы этой модели
    """
    if not os.path.isdir(папка):
        raise FileNotFoundError(f"Папка не найдена: {папка}")

    for корень, _, файлы in os.walk(папка):
        for файл in sorted(файлы):
            if not файл.lower().endswith(".xml"):
                continue

            атрибуты = _разобрать_имя_файла(файл)
            if атрибуты is None:
                continue

            if атрибуты["infoCode"] != ipc_info_code:
                continue

            if код_модели and атрибуты["модель"].upper() != код_модели.upper():
                continue

            полный_путь = os.path.join(корень, файл)
            yield полный_путь, атрибуты


def подсчитать_ipc_файлы(папка: str, ipc_info_code: str = "941") -> int:
    """Возвращает количество IPC-файлов в папке (для отображения прогресса)."""
    return sum(1 for _ in найти_ipc_файлы(папка, ipc_info_code))
