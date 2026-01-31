from PySide6.QtWidgets import QWidget, QHBoxLayout, QLineEdit, QPushButton, QLabel, QFrame, QGraphicsDropShadowEffect
from PySide6.QtCore import Qt, Signal, QEvent
from PySide6.QtGui import QColor
import qtawesome as qta

class SearchPanel(QWidget):
    """
    Панель поиска.
    Floating overlay (плавающая панель) поверх редактора.
    """
    search_next = Signal()
    search_prev = Signal()
    search_closed = Signal()
    text_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Важно: если parent задан, виджет будет позиционироваться относительно него.
        # Если это overlay, он не должен быть в layout'е родителя.
        
        # Убираем фон самого виджета, чтобы видеть только контейнер
        self.setAttribute(Qt.WA_TranslucentBackground)
        # self.setWindowFlags(Qt.SubWindow) # Можно попробовать, но просто child widget проще управлять
        
        # Основной лейаут панели
        self.main_layout = QHBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        # Контейнер для элементов поиска (визуальный блок)
        self.container = QFrame()
        self.container.setObjectName("SearchContainer")
        self.container_layout = QHBoxLayout(self.container)
        self.container_layout.setContentsMargins(8, 4, 8, 4)
        self.container_layout.setSpacing(4)
        
        # Тень для эффекта "парения"
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 50))
        shadow.setOffset(0, 2)
        self.container.setGraphicsEffect(shadow)
        
        self.main_layout.addWidget(self.container)

        # --- Элементы внутри контейнера ---

        # Поле ввода
        self.input = QLineEdit()
        self.input.setPlaceholderText("Find")
        self.input.setFixedWidth(200) # Фиксированная ширина
        self.input.textChanged.connect(self.on_text_changed)
        self.input.returnPressed.connect(self.on_next)
        self.container_layout.addWidget(self.input)

        # Счетчик совпадений
        self.lbl_count = QLabel("")
        self.lbl_count.setObjectName("MatchCount")
        self.lbl_count.setAlignment(Qt.AlignCenter)
        self.lbl_count.setMinimumWidth(50) # Чтобы текст не прыгал
        self.container_layout.addWidget(self.lbl_count)
        
        # Кнопки
        self.btn_prev = QPushButton()
        self.btn_prev.setToolTip("Previous (Shift+Enter)")
        self.btn_prev.clicked.connect(self.on_prev)
        self.btn_prev.setCursor(Qt.PointingHandCursor)
        self.container_layout.addWidget(self.btn_prev)

        self.btn_next = QPushButton()
        self.btn_next.setToolTip("Next (Enter)")
        self.btn_next.clicked.connect(self.on_next)
        self.btn_next.setCursor(Qt.PointingHandCursor)
        self.container_layout.addWidget(self.btn_next)

        self.btn_close = QPushButton()
        self.btn_close.setToolTip("Close (Esc)")
        self.btn_close.clicked.connect(self.close_search)
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.container_layout.addWidget(self.btn_close)
        
        self.hide()
        
        # Фильтр событий для отслеживания ресайза родителя
        if parent:
            parent.installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj == self.parent() and event.type() == QEvent.Resize:
            self.update_position()
        return super().eventFilter(obj, event)

    def update_position(self):
        if not self.parent():
            return
            
        # Позиционируем в правом верхнем углу родителя
        # Отступ сверху и справа
        padding_top = 10
        padding_right = 20 # + ширина скроллбара если есть
        
        parent_width = self.parent().width()
        my_width = self.sizeHint().width()
        my_height = self.sizeHint().height()
        
        # x = parent_width - my_width - padding_right
        # y = padding_top
        
        # Нужно учесть, что self.width() может быть еще не обновлен, если виджет скрыт
        # Поэтому используем sizeHint или фиксируем
        
        self.move(parent_width - my_width - padding_right, padding_top)
        self.raise_()

    def set_text(self, text: str):
        self.input.setText(text)

    def focus_input(self):
        self.input.setFocus()
        self.input.selectAll()

    def get_text(self) -> str:
        return self.input.text()

    def update_count(self, current, total):
        if total == 0:
            if self.input.text():
                self.lbl_count.setText("No results")
                self.lbl_count.setStyleSheet("color: #e53935;") # Red
            else:
                self.lbl_count.setText("")
        else:
            self.lbl_count.setText(f"{current} of {total}")
            self.lbl_count.setStyleSheet("") 

    def on_text_changed(self, text):
        self.text_changed.emit(text)

    def on_next(self):
        self.search_next.emit()

    def on_prev(self):
        self.search_prev.emit()

    def close_search(self):
        self.input.clear()
        self.hide()
        self.search_closed.emit()

    def show_search(self):
        self.show()
        self.adjustSize() # Пересчитать размер
        self.update_position()
        self.input.setFocus()
        self.input.selectAll()
        
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close_search()
        # Shift+Enter для поиска назад
        elif event.key() == Qt.Key_Return and (event.modifiers() & Qt.ShiftModifier):
            self.on_prev()
        else:
            super().keyPressEvent(event)
    
    def set_theme(self, is_dark):
        if is_dark:
            # Dark Theme
            bg_color = "#252526"      # Цвет контейнера
            border_color = "#454545"  # Цвет границы
            text_color = "#cccccc"
            input_bg = "transparent"  # Прозрачный, так как контейнер уже имеет цвет
            hover_color = "#3e3e42"
            
            icon_color = "#cccccc"
            
            # Стиль для всего виджета (прозрачный фон снаружи)
            self.setStyleSheet(f"""
                QFrame#SearchContainer {{
                    background-color: {bg_color};
                    border: 1px solid {border_color};
                    border-radius: 6px;
                }}
                QLineEdit {{
                    background: {input_bg};
                    border: none;
                    color: {text_color};
                    font-size: 13px;
                }}
                QLabel#MatchCount {{
                    color: #888888;
                    font-size: 12px;
                    padding: 0 4px;
                    border: none;
                    background: transparent;
                }}
                QPushButton {{
                    border: none;
                    background: transparent;
                    border-radius: 4px;
                    padding: 4px;
                    min-width: 20px;
                    min-height: 20px;
                }}
                QPushButton:hover {{
                    background-color: {hover_color};
                }}
            """)
        else:
            # Light Theme
            bg_color = "#ffffff"
            border_color = "#e1e4e8" # GitHub-like border
            text_color = "#24292e"
            input_bg = "transparent"
            hover_color = "#f6f8fa"
            
            icon_color = "#586069"
            
            self.setStyleSheet(f"""
                QFrame#SearchContainer {{
                    background-color: {bg_color};
                    border: 1px solid {border_color};
                    border-radius: 6px;
                }}
                QLineEdit {{
                    background: {input_bg};
                    border: none;
                    color: {text_color};
                    font-size: 13px;
                }}
                QLabel#MatchCount {{
                    color: #6a737d;
                    font-size: 12px;
                    padding: 0 4px;
                    border: none;
                    background: transparent;
                }}
                QPushButton {{
                    border: none;
                    background: transparent;
                    border-radius: 4px;
                    padding: 4px;
                    min-width: 20px;
                    min-height: 20px;
                }}
                QPushButton:hover {{
                    background-color: {hover_color};
                }}
            """)

        self.btn_prev.setIcon(qta.icon('fa5s.arrow-up', color=icon_color))
        self.btn_next.setIcon(qta.icon('fa5s.arrow-down', color=icon_color))
        self.btn_close.setIcon(qta.icon('fa5s.times', color=icon_color))
