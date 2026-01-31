from PySide6.QtWidgets import QFileDialog, QMessageBox

class ExportService:
    """
    Отвечает за экспорт документа в различные форматы (HTML, PDF).
    """
    
    def __init__(self, parent, editor, preview, renderer, current_theme_getter):
        """
        :param parent: Родительский виджет (для диалогов)
        :param editor: Компонент редактора (источник текста)
        :param preview: Компонент превью (для PDF)
        :param renderer: Экземпляр Renderer
        :param current_theme_getter: Функция, возвращающая текущую тему (dict)
        """
        self.parent = parent
        self.editor = editor
        self.preview = preview
        self.renderer = renderer
        self.get_current_theme = current_theme_getter

    def export_html(self):
        file_path, _ = QFileDialog.getSaveFileName(self.parent, "Export HTML", "", "HTML Files (*.html)")
        if file_path:
            try:
                text = self.editor.toPlainText()
                current_theme = self.get_current_theme()
                
                pygments_style = 'monokai' if current_theme['name'] == 'Dark' else 'friendly'
                pygments_css = self.renderer.get_pygments_css(pygments_style)
                extra_css = current_theme.get("preview_css", "")
                
                theme_config = {
                    "css": pygments_css + "\n" + extra_css,
                    "mermaid_theme": 'dark' if current_theme['name'] == 'Dark' else 'default'
                }
                
                full_html = self.renderer.render_markdown(text, theme_config, for_export=True)
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(full_html)
                QMessageBox.information(self.parent, "Export", "Exported to HTML successfully!")
            except Exception as e:
                QMessageBox.warning(self.parent, "Error", f"Export failed: {e}")

    def export_pdf(self):
        file_path, _ = QFileDialog.getSaveFileName(self.parent, "Export PDF", "", "PDF Files (*.pdf)")
        if file_path:
            # Define callback for async operation
            def on_finished(path, success):
                try:
                    # Disconnect to prevent multiple calls if reused
                    self.preview.page().pdfPrintingFinished.disconnect(on_finished)
                except RuntimeError:
                    # Signal might be already disconnected or object deleted
                    pass
                
                if success:
                    QMessageBox.information(self.parent, "Export PDF", f"Successfully exported to:\n{path}")
                else:
                    QMessageBox.warning(self.parent, "Export PDF", "Failed to export PDF.")

            # Connect signal
            self.preview.page().pdfPrintingFinished.connect(on_finished)
            
            # Start export
            self.preview.page().printToPdf(file_path)
