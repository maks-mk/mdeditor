import sys
import re
import qtawesome as qta
from PySide6.QtWidgets import (
    QMainWindow, QSplitter, QWidget, QVBoxLayout, QToolBar, 
    QFileDialog, QMessageBox, QApplication, QMenu, QWidgetAction, QToolButton
)
from PySide6.QtCore import Qt, QUrl, QTimer, QSize
from PySide6.QtGui import QAction, QIcon, QFont, QTextCursor
from widgets.editor import Editor
from widgets.preview import Preview
from widgets.search_panel import SearchPanel
from utils.themes import Themes
from utils.renderer import Renderer
from utils.format_analyzer import FormatStateAnalyzer
from utils.exporter import ExportService
from utils.search_controller import SearchController

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setup_ui()
        self.setup_helpers()
        self.setup_connections()
        
        # Initial Render
        self.apply_theme(self.current_theme)
        self.render_markdown()

    def setup_ui(self):
        # --- УСТАНОВКА ИКОНКИ ПРИЛОЖЕНИЯ ---
        app_icon = qta.icon('fa5b.markdown', color='#2b5b84') 
        self.setWindowIcon(app_icon)
        # -----------------------------------
        
        self.setWindowTitle("MD Editor (Stable)")
        self.resize(1200, 800)
        
        self.current_file = None
        self.is_dirty = False
        self.loading_file = False
        self.current_theme = Themes.LIGHT

        # Central Widget and Layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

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

        # Search Panel (Overlay on top of editor)
        self.search_panel = SearchPanel(self.editor) 

    def setup_helpers(self):
        # Initialize Renderer
        self.renderer = Renderer()
        
        # Timer for Debouncing
        self.render_timer = QTimer()
        self.render_timer.setSingleShot(True)
        self.render_timer.setInterval(200)
        self.render_timer.timeout.connect(self.render_markdown)

        # Helpers
        self.analyzer = FormatStateAnalyzer(self.editor)
        self.exporter = ExportService(self, self.editor, self.preview, self.renderer, lambda: self.current_theme)
        self.search_controller = SearchController(self.editor)

    def setup_connections(self):
        # Search Connections
        self.search_panel.text_changed.connect(self.search_controller.set_search_text)
        self.search_panel.text_changed.connect(self.search_controller.find_next) # Auto-find first match
        self.search_panel.search_next.connect(self.search_controller.find_next)
        self.search_panel.search_prev.connect(self.search_controller.find_previous)
        self.search_panel.search_closed.connect(self.search_controller.clear)
        self.search_panel.search_closed.connect(lambda: self.editor.setFocus()) # Вернуть фокус в редактор

        # Connect match info
        self.search_controller.match_found.connect(self.search_panel.update_count)

        # Setup Search Shortcuts
        self.setup_search_shortcuts()

        # Connections
        self.editor.textChanged.connect(self.start_render_timer)
        
        self.editor.scroll_changed.connect(self.preview.sync_scroll)
        self.preview.loadFinished.connect(self.on_preview_loaded)
        self.editor.cursor_position_changed.connect(self.update_format_toolbar)

    def start_render_timer(self):
        """Запускает таймер рендеринга при изменении текста"""
        self.render_timer.start()

    def setup_search_shortcuts(self):
        # Ctrl+F
        self.find_action = QAction("Find", self)
        self.find_action.setShortcut("Ctrl+F")
        self.find_action.triggered.connect(self.show_search)
        self.addAction(self.find_action)

    def show_search(self):
        if self.search_panel.isVisible():
            # Если уже открыт - фокусируем и выделяем текст
            self.search_panel.focus_input()
            
            # Если есть выделенный текст в редакторе, копируем его в поиск
            cursor = self.editor.textCursor()
            if cursor.hasSelection():
                text = cursor.selectedText()
                self.search_panel.set_text(text)
        else:
            # Открываем
            self.search_panel.show_search()
            
            # Копируем выделенный текст
            cursor = self.editor.textCursor()
            if cursor.hasSelection():
                text = cursor.selectedText()
                self.search_panel.set_text(text)

    def apply_theme(self, theme):
        self.current_theme = theme
        self.setStyleSheet(theme["qss"])
        self.editor.set_theme(theme["highlight_colors"])
        
        is_dark = theme['name'] == 'Dark'
        self.search_panel.set_theme(is_dark) # Обновляем тему поиска
        
        icon_color = 'white' if is_dark else 'black'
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
        Обновляет кнопки тулбара на основе анализа текста (используя FormatStateAnalyzer).
        """
        state = self.analyzer.analyze()
        
        if hasattr(self, 'h1_action'): self.h1_action.setChecked(state["h1"])
        if hasattr(self, 'h2_action'): self.h2_action.setChecked(state["h2"])
        if hasattr(self, 'h3_action'): self.h3_action.setChecked(state["h3"])
        
        if hasattr(self, 'bold_action'): self.bold_action.setChecked(state["bold"])
        if hasattr(self, 'italic_action'): self.italic_action.setChecked(state["italic"])
        if hasattr(self, 'strikethrough_action'): self.strikethrough_action.setChecked(state["strike"])
        if hasattr(self, 'code_action'): self.code_action.setChecked(state["code"])
        
        if hasattr(self, 'quote_action'): self.quote_action.setChecked(state["quote"])
        
        if hasattr(self, 'ul_action'): self.ul_action.setChecked(state["ul"])
        if hasattr(self, 'ol_action'): self.ol_action.setChecked(state["ol"])
            
    def closeEvent(self, event):
        if self.maybe_save():
            event.accept()
        else:
            event.ignore()

    def setup_toolbar(self):
        self.toolbar = QToolBar("Main Toolbar")
        # Устанавливаем компактный размер иконок
        self.toolbar.setIconSize(QSize(16, 16))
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
        self.format_toolbar.setIconSize(QSize(16, 16))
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
            
            # Select Pygments style based on theme
            pygments_style = 'monokai' if self.current_theme['name'] == 'Dark' else 'friendly'
            pygments_css = self.renderer.get_pygments_css(pygments_style)
            
            extra_css = self.current_theme.get("preview_css", "")
            
            # Combine CSS
            full_css = pygments_css + "\n" + extra_css
            
            theme_config = {
                "css": full_css,
                "mermaid_theme": 'dark' if self.current_theme['name'] == 'Dark' else 'default'
            }
            
            # Render parts for optimized update
            parts = self.renderer.render_parts(text, theme_config)
            
            # Construct full HTML for fallback
            full_html = self.renderer.render_markdown(text, theme_config)
            
            self.preview.update_content(full_html, parts, force_reload=force_reload)
            
            if not self.loading_file:
                self.set_dirty(True)
        except Exception as e:
            print(f"Render error: {e}")
            import traceback
            traceback.print_exc()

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
        self.exporter.export_html()

    def export_pdf(self):
        self.exporter.export_pdf()