from PySide6.QtGui import QTextCursor, QTextDocument, QTextCharFormat, QColor
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QTextEdit


class SearchController(QObject):
    """
    Управляет поиском текста внутри Editor.

    Ответственность:
    - хранение строки поиска
    - поиск вперёд / назад
    - перенос (wrap) по документу
    - подсветка найденных совпадений
    - подсчет совпадений
    """
    
    match_found = Signal(int, int) # current_index, total_count

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.document: QTextDocument = editor.document()

        self.search_text: str = ""
        self.last_cursor: QTextCursor | None = None

        # Формат подсветки найденного текста
        self.highlight_format = QTextCharFormat()
        self.highlight_format.setBackground(QColor("#fff59d"))  # мягкий жёлтый
        self.highlight_format.setForeground(QColor("#000000"))

    # ---------- public API ----------

    def set_search_text(self, text: str):
        """
        Устанавливает новый поисковый запрос.
        Сбрасывает состояние и подсветку.
        """
        self.search_text = text or ""
        self.last_cursor = None
        self.clear_highlight()
        # Если текст пустой, сбрасываем счетчик
        if not self.search_text:
            self.match_found.emit(0, 0)

    def find_next(self) -> bool:
        """
        Ищет следующее совпадение.
        Возвращает True, если найдено.
        """
        return self._find(direction="next")

    def find_previous(self) -> bool:
        """
        Ищет предыдущее совпадение.
        Возвращает True, если найдено.
        """
        return self._find(direction="prev")

    def clear(self):
        """
        Полный сброс состояния поиска.
        """
        self.search_text = ""
        self.last_cursor = None
        self.clear_highlight()
        self.match_found.emit(0, 0)

    # ---------- internal logic ----------

    def _find(self, direction: str) -> bool:
        if not self.search_text:
            self.match_found.emit(0, 0)
            return False

        flags = QTextDocument.FindFlags()
        if direction == "prev":
            flags |= QTextDocument.FindBackward

        # Стартовый курсор
        if self.last_cursor and not self.last_cursor.isNull():
            start_cursor = QTextCursor(self.last_cursor)
        else:
            start_cursor = self.editor.textCursor()

        cursor = self.document.find(self.search_text, start_cursor, flags)

        # Wrap around (если не найдено)
        if cursor.isNull():
            if direction == "next":
                cursor = self.document.find(self.search_text, QTextCursor(self.document), flags)
            else:
                end_cursor = QTextCursor(self.document)
                end_cursor.movePosition(QTextCursor.End)
                cursor = self.document.find(self.search_text, end_cursor, flags)

        if cursor.isNull():
            self.match_found.emit(0, 0)
            return False

        self._apply_cursor(cursor)
        self.last_cursor = cursor
        
        self._update_match_info(cursor)
        
        return True

    def _apply_cursor(self, cursor: QTextCursor):
        """
        Устанавливает курсор и подсветку.
        """
        # 1. Перемещаем курсор редактора
        cursor.setKeepPositionOnInsert(True)
        self.editor.setTextCursor(cursor)
        self.editor.ensureCursorVisible()

        # 2. Создаем подсветку через ExtraSelection
        selection = QTextEdit.ExtraSelection()
        selection.format = self.highlight_format
        selection.cursor = cursor
        
        self.editor.set_search_highlights([selection])

    def clear_highlight(self):
        """
        Очищает кастомную подсветку поиска.
        """
        self.editor.set_search_highlights([])

    def _update_match_info(self, current_cursor: QTextCursor):
        """
        Считает общее количество совпадений и индекс текущего.
        """
        if not self.search_text:
            self.match_found.emit(0, 0)
            return

        count = 0
        index = 0
        
        # Ищем с начала документа
        start = QTextCursor(self.document)
        start.movePosition(QTextCursor.Start)
        
        while True:
            c = self.document.find(self.search_text, start)
            if c.isNull():
                break
            
            count += 1
            # Проверяем совпадение позиций (по началу выделения)
            if c.selectionStart() == current_cursor.selectionStart():
                index = count
                
            start = c
            
        self.match_found.emit(index, count)
