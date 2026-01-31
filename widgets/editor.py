from PySide6.QtWidgets import QPlainTextEdit, QWidget, QTextEdit
from PySide6.QtGui import QFont, QColor, QSyntaxHighlighter, QTextCharFormat, QPainter, QTextFormat
from PySide6.QtCore import Qt, Signal, QRect, QSize
import re

class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.editor.lineNumberAreaPaintEvent(event)

class MarkdownHighlighter(QSyntaxHighlighter):
    def __init__(self, document, colors=None):
        super().__init__(document)
        self.rules = []
        self.colors = colors or {
            "header": "#569CD6",
            "bold": None,
            "italic": None,
            "code": "#CE9178"
        }
        self.update_rules()

    def update_rules(self):
        self.rules = []
        
        # Headers
        header_format = QTextCharFormat()
        header_format.setForeground(QColor(self.colors["header"]))
        header_format.setFontWeight(QFont.Bold)
        self.rules.append((re.compile(r"^#.*"), header_format))

        # Bold
        bold_format = QTextCharFormat()
        bold_format.setFontWeight(QFont.Bold)
        if self.colors.get("bold"):
             bold_format.setForeground(QColor(self.colors["bold"]))
        self.rules.append((re.compile(r"\*\*.*?\*\*"), bold_format))
        self.rules.append((re.compile(r"__.*?__"), bold_format))

        # Italic
        italic_format = QTextCharFormat()
        italic_format.setFontItalic(True)
        if self.colors.get("italic"):
             italic_format.setForeground(QColor(self.colors["italic"]))
        
        # Используем negative lookahead/lookbehind, чтобы не захватывать **bold** как italic
        self.rules.append((re.compile(r"(?<!\*)\*(?![*]).*?(?<!\*)\*(?![*])"), italic_format))
        self.rules.append((re.compile(r"(?<!_)_(?![_]).*?(?<!_)_(?![_])"), italic_format))

        # Strikethrough
        strike_format = QTextCharFormat()
        strike_format.setFontStrikeOut(True)
        self.rules.append((re.compile(r"~~.*?~~"), strike_format))

        # Code blocks
        code_format = QTextCharFormat()
        code_format.setForeground(QColor(self.colors["code"]))
        code_format.setFontFamily("Consolas")
        self.rules.append((re.compile(r"`.*?`"), code_format))
    
    def set_colors(self, colors):
        self.colors = colors
        self.update_rules()
        self.rehighlight()

    def highlightBlock(self, text):
        for pattern, fmt in self.rules:
            expression = pattern
            match_iter = expression.finditer(text)
            for match in match_iter:
                self.setFormat(match.start(), match.end() - match.start(), fmt)

class Editor(QPlainTextEdit):
    scroll_changed = Signal(int, int)
    cursor_position_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFont(QFont("Consolas", 12))
        self.highlighter = MarkdownHighlighter(self.document())
        
        self.line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)
        self.update_line_number_area_width(0)
        
        self.verticalScrollBar().valueChanged.connect(self.on_scroll)
        self.cursorPositionChanged.connect(self.on_cursor_changed)
        
        self.search_extra_selections = [] # Хранение подсветок поиска
        self.highlight_current_line()
    
    def line_number_area_width(self):
        digits = 1
        max_num = max(1, self.blockCount())
        while max_num >= 10:
            max_num //= 10
            digits += 1
        space = 3 + self.fontMetrics().horizontalAdvance('9') * digits
        return space

    def update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def set_theme(self, colors):
        self.highlighter.set_colors(colors)
        self.theme_colors = colors
        self.line_number_area.update()
        
        if colors.get("background") == "#1e1e1e": # Dark mode
             self.current_line_color = QColor("#2d2d2d")
        else:
             self.current_line_color = QColor("#e8f2ff")
        self.highlight_current_line()

    def highlight_current_line(self):
        """
        Обновляет все ExtraSelections:
        1. Подсветка текущей строки
        2. Подсветка результатов поиска
        """
        extra_selections = []

        # 1. Current Line Highlight
        if not self.isReadOnly():
            selection = QTextEdit.ExtraSelection()
            line_color = getattr(self, 'current_line_color', QColor("#e8f2ff"))
            selection.format.setBackground(line_color)
            selection.format.setProperty(QTextFormat.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()
            extra_selections.append(selection)
        
        # 2. Add Search Highlights
        extra_selections.extend(self.search_extra_selections)

        self.setExtraSelections(extra_selections)

    def set_search_highlights(self, selections: list[QTextEdit.ExtraSelection]):
        """
        Устанавливает подсветку для поиска и обновляет отображение.
        """
        self.search_extra_selections = selections
        self.highlight_current_line() # Re-apply all selections
    
    def lineNumberAreaPaintEvent(self, event):
        painter = QPainter(self.line_number_area)
        bg_color = QColor("#f0f0f0")
        text_color = Qt.black
        
        if hasattr(self, 'theme_colors'):
            if self.theme_colors.get("background") == "#1e1e1e": # Dark
                bg_color = QColor("#252526")
                text_color = QColor("#858585")
            else:
                bg_color = QColor("#f0f0f0")
                text_color = QColor("#586069")
                
        painter.fillRect(event.rect(), bg_color)

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(text_color)
                painter.drawText(0, int(top), self.line_number_area.width() - 5, self.fontMetrics().height(),
                                 Qt.AlignRight, number)
            
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1

    def on_cursor_changed(self):
        self.cursor_position_changed.emit()

    def on_scroll(self, value):
        self.scroll_changed.emit(value, self.verticalScrollBar().maximum())

    def insert_formatting(self, prefix, suffix):
        cursor = self.textCursor()
        if cursor.hasSelection():
            text = cursor.selectedText()
            if text.startswith(prefix) and text.endswith(suffix) and len(text) >= len(prefix) + len(suffix):
                new_text = text[len(prefix):-len(suffix)]
                cursor.insertText(new_text)
            else:
                cursor.insertText(f"{prefix}{text}{suffix}")
        else:
            cursor.insertText(f"{prefix}{suffix}")
            cursor.movePosition(cursor.MoveOperation.Left, cursor.MoveMode.MoveAnchor, len(suffix))
            self.setTextCursor(cursor)
        self.setFocus()

    def toggle_header(self, level):
        cursor = self.textCursor()
        cursor.beginEditBlock()
        
        pos_in_block = cursor.positionInBlock()
        cursor.movePosition(cursor.MoveOperation.StartOfBlock)
        cursor.movePosition(cursor.MoveOperation.EndOfBlock, cursor.MoveMode.KeepAnchor)
        text = cursor.selectedText()
        
        match = re.match(r"^(#+)\s(.*)", text)
        if match:
            current_level = len(match.group(1))
            content = match.group(2)
            if current_level == level:
                new_text = content
                offset = -(level + 1)
            else:
                new_text = f"{'#' * level} {content}"
                offset = level - current_level
        else:
            new_text = f"{'#' * level} {text}"
            offset = level + 1
            
        cursor.insertText(new_text)
        
        cursor.movePosition(cursor.MoveOperation.StartOfBlock)
        target_pos = max(0, min(len(new_text), pos_in_block + offset))
        cursor.movePosition(cursor.MoveOperation.Right, cursor.MoveMode.MoveAnchor, target_pos)
        
        self.setTextCursor(cursor)
        cursor.endEditBlock()
        self.setFocus()
    
    def insert_list(self, ordered=False):
        cursor = self.textCursor()
        cursor.movePosition(cursor.MoveOperation.StartOfBlock)
        prefix = "1. " if ordered else "- "
        cursor.insertText(prefix)
        self.setFocus()