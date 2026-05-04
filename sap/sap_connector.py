"""
Подключение к SAP GUI 7.60 через COM-интерфейс (sapfront.dll).

Требования:
  - SAP GUI 7.60 установлен и запущен
  - В SAP GUI включён скриптинг:
      SAP GUI → Extras → Settings → Accessibility & Scripting → Scripting
      ✓ Enable Scripting
      ✓ Notify when a script attaches to SAP GUI (опционально)
  - pip install pywin32
"""
from __future__ import annotations

import time


def _импортировать_win32():
    try:
        import win32com.client
        return win32com.client
    except ImportError:
        raise ImportError(
            "Не установлен пакет pywin32. Выполните: pip install pywin32"
        )


class SAPСессия:
    """
    Обёртка над сессией SAP GUI Scripting.

    Пример использования:
        with SAPСессия() as сессия:
            сессия.запустить_транзакцию("MM01")
    """

    def __init__(self, индекс_соединения: int = 0, индекс_сессии: int = 0):
        self._win32 = _импортировать_win32()
        self._соединение_idx = индекс_соединения
        self._сессия_idx = индекс_сессии
        self._сессия = None

    # ------------------------------------------------------------------
    # Контекстный менеджер
    # ------------------------------------------------------------------

    def __enter__(self) -> "SAPСессия":
        self.подключиться()
        return self

    def __exit__(self, *_):
        pass  # сессия SAP GUI не закрывается — пользователь работает в ней

    # ------------------------------------------------------------------
    # Подключение
    # ------------------------------------------------------------------

    def подключиться(self) -> None:
        """Захватывает уже открытую сессию SAP GUI."""
        try:
            sap_gui_auto = self._win32.GetObject("SAPGUI")
        except Exception:
            raise ConnectionError(
                "SAP GUI не найден. Убедитесь, что SAP Logon запущен "
                "и вы вошли в систему."
            )

        движок = sap_gui_auto.GetScriptingEngine

        if движок.Children.Count == 0:
            raise ConnectionError("Нет активных соединений SAP GUI.")

        соединение = движок.Children(self._соединение_idx)

        if соединение.Children.Count == 0:
            raise ConnectionError("Нет открытых сессий в соединении SAP GUI.")

        self._сессия = соединение.Children(self._сессия_idx)

    @property
    def сессия(self):
        if self._сессия is None:
            raise RuntimeError("Сессия не открыта. Вызовите подключиться().")
        return self._сессия

    # ------------------------------------------------------------------
    # Вспомогательные методы управления SAP GUI
    # ------------------------------------------------------------------

    def запустить_транзакцию(self, код: str) -> None:
        self.сессия.StartTransaction(код)

    def нажать_enter(self) -> None:
        self.сессия.findById("wnd[0]").sendVKey(0)

    def нажать_f3(self) -> None:
        """F3 — Назад."""
        self.сессия.findById("wnd[0]").sendVKey(3)

    def нажать_сохранить(self) -> None:
        """Ctrl+S / кнопка Сохранить."""
        self.сессия.findById("wnd[0]").sendVKey(11)

    def прочитать_статусбар(self) -> tuple[str, str]:
        """
        Возвращает (тип, текст) из строки статуса SAP GUI.
        Тип: 'S'=успех, 'E'=ошибка, 'W'=предупреждение, ''=нейтрально.
        """
        бар = self.сессия.findById("wnd[0]/sbar")
        return бар.messageType, бар.Text

    def установить_текст(self, путь: str, значение: str) -> None:
        self.сессия.findById(путь).text = значение

    def установить_чекбокс(self, путь: str, значение: bool) -> None:
        self.сессия.findById(путь).selected = значение

    def нажать_кнопку(self, путь: str) -> None:
        self.сессия.findById(путь).press()

    def выбрать_пункт_меню(self, *пункты: str) -> None:
        self.сессия.findById("wnd[0]").selectContextMenuItem(*пункты)

    def пауза(self, секунды: float = 0.3) -> None:
        time.sleep(секунды)
