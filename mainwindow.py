import sys
import markdown
import re
import qtawesome as qta
from pygments.formatters import HtmlFormatter
from PySide6.QtWidgets import (
    QMainWindow, QSplitter, QWidget, QVBoxLayout, QToolBar, 
    QFileDialog, QMessageBox, QApplication, QMenu, QWidgetAction, QToolButton
)
from PySide6.QtCore import Qt, QUrl, QTimer, QSize
from PySide6.QtGui import QAction, QIcon, QFont, QTextCursor
from widgets.editor import Editor
from widgets.preview import Preview
from utils.themes import Themes

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # --- УСТАНОВКА ИКОНКИ ПРИЛОЖЕНИЯ ---
        # Используем логотип Markdown из FontAwesome
        # color='#2b5b84' - классический синий цвет Markdown
        app_icon = qta.icon('fa5b.markdown', color='#2b5b84') 
        self.setWindowIcon(app_icon)
        # -----------------------------------
        
        self.setWindowTitle("MD Editor (Stable)")
        self.resize(1200, 800)
        
        self.current_file = None
        self.is_dirty = False
        self.loading_file = False
        self.current_theme = Themes.LIGHT
        
        # --- FIX 1: Timer for Debouncing (задержка рендеринга) ---
        self.render_timer = QTimer()
        self.render_timer.setSingleShot(True)
        self.render_timer.setInterval(200) # 200 мс задержка
        self.render_timer.timeout.connect(self.render_markdown)
        # ---------------------------------------------------------

        # Generate Pygments CSS
        self.pygments_css = HtmlFormatter(style='friendly').get_style_defs('.codehilite')

        # Central Widget and Layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(0, 0, 0, 0)

        # Toolbar
        self.setup_toolbar()

        # Splitter for Editor and Preview
        self.splitter = QSplitter(Qt.Horizontal)
        self.layout.addWidget(self.splitter)

        # Editor
        self.editor = Editor()
        self.splitter.addWidget(self.editor)

        # Preview
        self.preview = Preview()
        self.splitter.addWidget(self.preview)

        # Initial sizes
        self.splitter.setSizes([600, 600])

        # Connections
        # --- FIX 2: Connect to timer instead of direct render ---
        self.editor.textChanged.connect(self.start_render_timer)
        # ------------------------------------------------------
        
        self.editor.scroll_changed.connect(self.preview.sync_scroll)
        self.preview.loadFinished.connect(self.on_preview_loaded)
        self.editor.cursor_position_changed.connect(self.update_format_toolbar)
        
        # Initial Render
        self.apply_theme(self.current_theme)
        self.render_markdown()

    def start_render_timer(self):
        """Запускает таймер рендеринга при изменении текста"""
        self.render_timer.start()

    def apply_theme(self, theme):
        self.current_theme = theme
        self.setStyleSheet(theme["qss"])
        self.editor.set_theme(theme["highlight_colors"])
        
        icon_color = 'white' if theme['name'] == 'Dark' else 'black'
        self.update_icons(icon_color)
        
        # Force render to update preview CSS
        self.render_markdown(force_reload=True)

    def update_icons(self, color):
        def set_icon(action, name):
             action.setIcon(qta.icon(name, color=color))
             
        if hasattr(self, 'open_action'): set_icon(self.open_action, 'fa5s.folder-open')
        if hasattr(self, 'save_action'): set_icon(self.save_action, 'fa5s.save')
        if hasattr(self, 'toggle_editor_action'): set_icon(self.toggle_editor_action, 'fa5s.edit')
        if hasattr(self, 'toggle_preview_action'): set_icon(self.toggle_preview_action, 'fa5s.eye')
        if hasattr(self, 'export_html_action'): set_icon(self.export_html_action, 'fa5b.html5')
        if hasattr(self, 'export_pdf_action'): set_icon(self.export_pdf_action, 'fa5s.file-pdf')
        
        if hasattr(self, 'bold_action'): set_icon(self.bold_action, 'fa5s.bold')
        if hasattr(self, 'italic_action'): set_icon(self.italic_action, 'fa5s.italic')
        if hasattr(self, 'strikethrough_action'): set_icon(self.strikethrough_action, 'fa5s.strikethrough')
        if hasattr(self, 'h1_action'): set_icon(self.h1_action, 'fa5s.heading')
        if hasattr(self, 'h2_action'): set_icon(self.h2_action, 'fa5s.heading')
        if hasattr(self, 'h3_action'): set_icon(self.h3_action, 'fa5s.heading')
        if hasattr(self, 'code_action'): set_icon(self.code_action, 'fa5s.code')
        if hasattr(self, 'quote_action'): set_icon(self.quote_action, 'fa5s.quote-right')
        if hasattr(self, 'ul_action'): set_icon(self.ul_action, 'fa5s.list-ul')
        if hasattr(self, 'ol_action'): set_icon(self.ol_action, 'fa5s.list-ol')
        if hasattr(self, 'link_action'): set_icon(self.link_action, 'fa5s.link')
        if hasattr(self, 'image_action'): set_icon(self.image_action, 'fa5s.image')
        if hasattr(self, 'theme_toolbtn'): self.theme_toolbtn.setIcon(qta.icon('fa5s.palette', color=color))

    def update_format_toolbar(self):
        """
        Обновляет кнопки тулбара на основе анализа текста (Regex).
        Это безопасный метод, который не вызывает крашей PySide6/C++.
        """
        try:
            cursor = self.editor.textCursor()
            block = cursor.block()
            if not block.isValid():
                return
            
            # 1. Получаем текст текущей строки и позицию курсора внутри нее
            line_text = block.text()
            pos = cursor.positionInBlock()
            
            # 2. Проверка заголовков (H1-H3)
            # Если строка начинается с #, и курсор на этой строке
            match = re.match(r"^(#+)\s", line_text)
            header_level = len(match.group(1)) if match else 0
            
            if hasattr(self, 'h1_action'): self.h1_action.setChecked(header_level == 1)
            if hasattr(self, 'h2_action'): self.h2_action.setChecked(header_level == 2)
            if hasattr(self, 'h3_action'): self.h3_action.setChecked(header_level == 3)
            
            # 3. Проверка форматирования (Bold, Italic, Code, Strike) через Regex
            # Мы ищем все вхождения паттернов в строке и проверяем, попадает ли курсор внутрь
            
            is_bold = False
            is_italic = False
            is_strike = False
            is_code = False
            
            # Функция-хелпер для проверки попадания курсора в Regex
            def check_cursor_in_regex(pattern):
                # pattern должен иметь группу захвата, или просто матчить весь кусок
                for match in re.finditer(pattern, line_text):
                    # Проверяем: start <= cursor <= end
                    # Добавляем +2 к start/end для учета самих маркеров (**, __ и т.д.), 
                    # чтобы кнопка горела, даже если мы стоим вплотную к маркеру.
                    if match.start() <= pos <= match.end():
                        return True
                return False

            # BOLD: **text** или __text__
            if check_cursor_in_regex(r"\*\*.*?\*\*") or check_cursor_in_regex(r"__.*?__"):
                is_bold = True
                
            # ITALIC: *text* или _text_
            # (Упрощенно, чтобы не конфликтовать с bold, проверяем, что это не часть bold)
            # В Markdown парсинг сложный, но для UI кнопок этого достаточно.
            if not is_bold:
                if check_cursor_in_regex(r"\*.*?\*") or check_cursor_in_regex(r"_.*?_"):
                    is_italic = True
            
            # STRIKE: ~~text~~
            if check_cursor_in_regex(r"~~.*?~~"):
                is_strike = True
                
            # CODE: `text`
            if check_cursor_in_regex(r"`.*?`"):
                is_code = True

            # Применяем состояния
            if hasattr(self, 'bold_action'): self.bold_action.setChecked(is_bold)
            if hasattr(self, 'italic_action'): self.italic_action.setChecked(is_italic)
            if hasattr(self, 'strikethrough_action'): self.strikethrough_action.setChecked(is_strike)
            if hasattr(self, 'code_action'): self.code_action.setChecked(is_code)
            
            # 4. Проверка списков и цитат
            is_quote = line_text.startswith("> ")
            if hasattr(self, 'quote_action'): self.quote_action.setChecked(is_quote)
            
            is_ul = bool(re.match(r"^(\*|\-|\+)\s", line_text))
            is_ol = bool(re.match(r"^\d+\.\s", line_text))
            
            if hasattr(self, 'ul_action'): self.ul_action.setChecked(is_ul)
            if hasattr(self, 'ol_action'): self.ol_action.setChecked(is_ol)
            
        except Exception:
            pass
            
    def closeEvent(self, event):
        if self.maybe_save():
            event.accept()
        else:
            event.ignore()

    def setup_toolbar(self):
        self.toolbar = QToolBar("Main Toolbar")
        # Устанавливаем компактный размер иконок
        self.toolbar.setIconSize(QSize(18, 18))
        self.addToolBar(self.toolbar)

        self.open_action = QAction(qta.icon('fa5s.folder-open'), "Open", self)
        self.open_action.triggered.connect(self.open_file)
        self.toolbar.addAction(self.open_action)

        self.save_action = QAction(qta.icon('fa5s.save'), "Save", self)
        self.save_action.triggered.connect(self.save_file)
        self.toolbar.addAction(self.save_action)

        self.toolbar.addSeparator()

        self.toggle_editor_action = QAction(qta.icon('fa5s.edit'), "Toggle Editor", self)
        self.toggle_editor_action.setCheckable(True)
        self.toggle_editor_action.setChecked(True)
        self.toggle_editor_action.triggered.connect(self.toggle_editor)
        self.toolbar.addAction(self.toggle_editor_action)

        self.toggle_preview_action = QAction(qta.icon('fa5s.eye'), "Toggle Preview", self)
        self.toggle_preview_action.setCheckable(True)
        self.toggle_preview_action.setChecked(True)
        self.toggle_preview_action.triggered.connect(self.toggle_preview)
        self.toolbar.addAction(self.toggle_preview_action)

        self.toolbar.addSeparator()

        self.export_html_action = QAction(qta.icon('fa5b.html5'), "Export HTML", self)
        self.export_html_action.triggered.connect(self.export_html)
        self.toolbar.addAction(self.export_html_action)

        self.export_pdf_action = QAction(qta.icon('fa5s.file-pdf'), "Export PDF", self)
        self.export_pdf_action.triggered.connect(self.export_pdf)
        self.toolbar.addAction(self.export_pdf_action)

        self.toolbar.addSeparator()

        theme_menu = QMenu("Themes", self)
        light_theme_action = QAction("Light", self)
        light_theme_action.triggered.connect(lambda: self.apply_theme(Themes.LIGHT))
        theme_menu.addAction(light_theme_action)
        
        dark_theme_action = QAction("Dark", self)
        dark_theme_action.triggered.connect(lambda: self.apply_theme(Themes.DARK))
        theme_menu.addAction(dark_theme_action)
        
        self.theme_toolbtn = QToolButton()
        self.theme_toolbtn.setText("Themes")
        self.theme_toolbtn.setIcon(qta.icon('fa5s.palette'))
        self.theme_toolbtn.setPopupMode(QToolButton.InstantPopup)
        self.theme_toolbtn.setMenu(theme_menu)
        self.toolbar.addWidget(self.theme_toolbtn)

        self.addToolBarBreak()
        self.format_toolbar = QToolBar("Formatting")
        # Устанавливаем компактный размер иконок
        self.format_toolbar.setIconSize(QSize(18, 18))
        self.addToolBar(self.format_toolbar)

        self.bold_action = QAction(qta.icon('fa5s.bold'), "Bold", self)
        self.bold_action.setCheckable(True)
        self.bold_action.triggered.connect(lambda: self.editor.insert_formatting("**", "**"))
        self.format_toolbar.addAction(self.bold_action)

        self.italic_action = QAction(qta.icon('fa5s.italic'), "Italic", self)
        self.italic_action.setCheckable(True)
        self.italic_action.triggered.connect(lambda: self.editor.insert_formatting("*", "*"))
        self.format_toolbar.addAction(self.italic_action)

        self.strikethrough_action = QAction(qta.icon('fa5s.strikethrough'), "Strikethrough", self)
        self.strikethrough_action.setCheckable(True)
        self.strikethrough_action.triggered.connect(lambda: self.editor.insert_formatting("~~", "~~"))
        self.format_toolbar.addAction(self.strikethrough_action)

        self.format_toolbar.addSeparator()

        self.h1_action = QAction(qta.icon('fa5s.heading'), "H1", self)
        self.h1_action.setCheckable(True)
        self.h1_action.triggered.connect(lambda: self.editor.toggle_header(1))
        self.format_toolbar.addAction(self.h1_action)

        self.h2_action = QAction(qta.icon('fa5s.heading'), "H2", self)
        self.h2_action.setCheckable(True)
        self.h2_action.setText("H2") 
        self.h2_action.triggered.connect(lambda: self.editor.toggle_header(2))
        self.format_toolbar.addAction(self.h2_action)

        self.h3_action = QAction(qta.icon('fa5s.heading'), "H3", self)
        self.h3_action.setCheckable(True)
        self.h3_action.setText("H3")
        self.h3_action.triggered.connect(lambda: self.editor.toggle_header(3))
        self.format_toolbar.addAction(self.h3_action)

        self.format_toolbar.addSeparator()

        self.code_action = QAction(qta.icon('fa5s.code'), "Code", self)
        self.code_action.setCheckable(True)
        self.code_action.triggered.connect(lambda: self.editor.insert_formatting("`", "`"))
        self.format_toolbar.addAction(self.code_action)

        self.quote_action = QAction(qta.icon('fa5s.quote-right'), "Quote", self)
        self.quote_action.triggered.connect(lambda: self.editor.insert_formatting("> ", "")) 
        self.format_toolbar.addAction(self.quote_action)

        self.ul_action = QAction(qta.icon('fa5s.list-ul'), "Bulleted List", self)
        self.ul_action.triggered.connect(lambda: self.editor.insert_list(ordered=False))
        self.format_toolbar.addAction(self.ul_action)

        self.ol_action = QAction(qta.icon('fa5s.list-ol'), "Numbered List", self)
        self.ol_action.triggered.connect(lambda: self.editor.insert_list(ordered=True))
        self.format_toolbar.addAction(self.ol_action)
        
        self.link_action = QAction(qta.icon('fa5s.link'), "Link", self)
        self.link_action.triggered.connect(lambda: self.editor.insert_formatting("[", "](url)"))
        self.format_toolbar.addAction(self.link_action)

        self.image_action = QAction(qta.icon('fa5s.image'), "Image", self)
        self.image_action.triggered.connect(lambda: self.editor.insert_formatting("![", "](url)"))
        self.format_toolbar.addAction(self.image_action)

    def render_markdown(self, force_reload=False):
        if self.loading_file:
            return

        try:
            text = self.editor.toPlainText()
            processed_text = self.preprocess_text(text)
            
            # --- MERMAID SUPPORT START ---
            # Функция-форматтер для pymdownx.superfences
            def custom_fence_mermaid(source, language, class_name, options, md, **kwargs):
                return f'<div class="mermaid">{source}</div>'

            # Конфигурация расширений
            extension_configs = {
                'pymdownx.superfences': {
                    'custom_fences': [
                        {
                            'name': 'mermaid',
                            'class': 'mermaid',
                            'format': custom_fence_mermaid
                        }
                    ]
                }
            }
            
            extensions = [
                'fenced_code', 
                'tables', 
                'codehilite', 
                'nl2br', 
                'sane_lists',
                'pymdownx.superfences' # Заменяет стандартный fenced_code для mermaid
            ]
            
            html = markdown.markdown(
                processed_text, 
                extensions=extensions,
                extension_configs=extension_configs
            )
            # --- MERMAID SUPPORT END ---
            
            extra_css = self.current_theme.get("preview_css", "")
            
            # Передаем тему (dark/light) в превью, чтобы Mermaid знал, как рисовать
            is_dark = self.current_theme['name'] == 'Dark'
            self.preview.update_content(html, self.pygments_css + "\n" + extra_css, force_reload=force_reload, is_dark=is_dark)
            
            if not self.loading_file:
                self.set_dirty(True)
        except Exception as e:
            print(f"Render error: {e}")
            
    def preprocess_text(self, text):
        parts = []
        last_pos = 0
        total_len = len(text)
        
        while last_pos < total_len:
            backtick_pos = text.find('```', last_pos)
            tilde_pos = text.find('~~~', last_pos)
            
            if backtick_pos == -1 and tilde_pos == -1:
                parts.append(self.process_newlines(text[last_pos:]))
                break
                
            if backtick_pos == -1:
                start_pos = tilde_pos
                marker = '~~~'
            elif tilde_pos == -1:
                start_pos = backtick_pos
                marker = '```'
            else:
                if backtick_pos < tilde_pos:
                    start_pos = backtick_pos
                    marker = '```'
                else:
                    start_pos = tilde_pos
                    marker = '~~~'
                    
            if start_pos > last_pos:
                parts.append(self.process_newlines(text[last_pos:start_pos]))
            
            search_start = start_pos + 3
            end_pos = text.find(marker, search_start)
            
            if end_pos == -1:
                parts.append(text[start_pos:])
                break
            else:
                end_block = end_pos + 3
                parts.append(text[start_pos:end_block])
                last_pos = end_block
                
        return ''.join(parts)

    def process_newlines(self, text):
        def repl(match):
            n = len(match.group(0))
            extras = n - 2
            if extras > 0:
                 return '\n\n' + ('&nbsp;\n\n' * extras)
            return match.group(0)
        
        return re.sub(r'\n{3,}', repl, text)

    def on_preview_loaded(self, ok):
        if ok:
            val = self.editor.verticalScrollBar().value()
            max_val = self.editor.verticalScrollBar().maximum()
            self.preview.sync_scroll(val, max_val)

    def set_dirty(self, dirty):
        self.is_dirty = dirty
        title = "MD Editor"
        if self.current_file:
            title += f" - {self.current_file}"
        else:
            title += " - Untitled"
            
        if self.is_dirty:
            title += "*"
        self.setWindowTitle(title)

    def maybe_save(self):
        if not self.is_dirty:
            return True
            
        ret = QMessageBox.warning(
            self, 
            "Application",
            "The document has been modified.\nDo you want to save your changes?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel
        )
        
        if ret == QMessageBox.Save:
            return self.save_file()
        elif ret == QMessageBox.Cancel:
            return False
            
        return True

    def open_file(self):
        if not self.maybe_save():
            return

        file_path, _ = QFileDialog.getOpenFileName(self, "Open Markdown", "", "Markdown Files (*.md);;All Files (*)")
        if file_path:
            import os
            try:
                size_mb = os.path.getsize(file_path) / (1024 * 1024)
                if size_mb > 10:
                    ret = QMessageBox.question(self, "Large File", 
                                             f"The file is large ({size_mb:.1f} MB). Opening it may slow down the editor. Continue?",
                                             QMessageBox.Yes | QMessageBox.No)
                    if ret == QMessageBox.No:
                        return
            except OSError:
                pass

            self.loading_file = True
            success = False
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                self.editor.blockSignals(True)
                self.editor.setPlainText(content)
                self.editor.blockSignals(False)
                
                self.editor.update_line_number_area_width(0)
                
                self.current_file = file_path
                self.set_dirty(False)
                success = True
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Could not open file: {e}")
            finally:
                self.loading_file = False
                
            if success:
                self.render_markdown(force_reload=True)

    def save_file(self):
        if self.current_file:
            try:
                with open(self.current_file, 'w', encoding='utf-8') as f:
                    f.write(self.editor.toPlainText())
                self.set_dirty(False)
                return True
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Could not save file: {e}")
                return False
        else:
            return self.save_file_as()

    def save_file_as(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Markdown", "", "Markdown Files (*.md);;All Files (*)")
        if file_path:
            self.current_file = file_path
            return self.save_file()
        return False

    def toggle_editor(self, checked):
        self.editor.setVisible(checked)

    def toggle_preview(self, checked):
        self.preview.setVisible(checked)

    def export_html(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Export HTML", "", "HTML Files (*.html)")
        if file_path:
            text = self.editor.toPlainText()
            body_content = markdown.markdown(text, extensions=['fenced_code', 'tables', 'codehilite'])
            
            full_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{ font-family: sans-serif; padding: 20px; line-height: 1.6; }}
                    code {{ background-color: #f0f0f0; padding: 2px 4px; border-radius: 4px; font-family: Consolas, monospace; }}
                    pre {{ background-color: #f0f0f0; padding: 10px; border-radius: 4px; overflow-x: auto; }}
                    blockquote {{ border-left: 4px solid #ccc; margin: 0; padding-left: 10px; color: #666; }}
                    table {{ border-collapse: collapse; width: 100%; }}
                    th, td {{ border: 1px solid #ddd; padding: 8px; }}
                    tr:nth-child(even) {{ background-color: #f2f2f2; }}
                    img {{ max-width: 100%; }}
                    {self.pygments_css}
                </style>
            </head>
            <body>
                {body_content}
            </body>
            </html>
            """
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(full_html)
            QMessageBox.information(self, "Export", "Exported to HTML successfully!")

    def export_pdf(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Export PDF", "", "PDF Files (*.pdf)")
        if file_path:
            self.preview.page().printToPdf(file_path)