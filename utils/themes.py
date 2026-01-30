class Themes:
    LIGHT = {
        "name": "Light",
        "qss": """
            QMainWindow {
                background-color: #f0f0f0;
            }
            QPlainTextEdit {
                background-color: #ffffff;
                color: #24292e;
                border: 1px solid #e1e4e8;
                selection-background-color: #b3d7ff;
                selection-color: #000000;
            }
            QToolBar {
                background-color: #f8f9fa;
                border-bottom: 1px solid #e1e4e8;
                spacing: 5px;
            }
            QToolButton {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 2px;
                margin: 1px;
            }
            QToolButton:hover {
                background-color: #e1e4e8;
            }
            QToolButton:checked {
                background-color: #d1d5da;
                border: 1px solid #c8c9cb;
            }
            QSplitter::handle {
                background-color: #e1e4e8;
            }
            QStatusBar {
                background-color: #f8f9fa;
                color: #586069;
            }
        """,
        "highlight_colors": {
            "header": "#005cc5",
            "bold": "#24292e", # default but bold
            "italic": "#24292e", # default but italic
            "code": "#d73a49",
            "background": "#ffffff",
            "text": "#24292e"
        },
        "preview_css": """
            body { background-color: #ffffff; color: #24292e; }
            a { color: #0366d6; }
            code { background-color: #f6f8fa; color: #24292e; }
            pre { background-color: #f6f8fa; }
            blockquote { border-left-color: #dfe2e5; color: #6a737d; }
            table th, table td { border-color: #dfe2e5; }
            tr:nth-child(even) { background-color: #f6f8fa; }
        """
    }

    DARK = {
        "name": "Dark",
        "qss": """
            QMainWindow {
                background-color: #1e1e1e;
            }
            QPlainTextEdit {
                background-color: #ffffff; /* Editor stays light like GitHub */
                color: #24292e;
                border: 1px solid #333333;
                selection-background-color: #b3d7ff;
                selection-color: #000000;
            }
            QToolBar {
                background-color: #252526;
                border-bottom: 1px solid #333333;
                spacing: 5px;
            }
            QToolButton {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 2px;
                margin: 1px;
                color: #d4d4d4; /* Text color for buttons with text */
            }
            QToolButton:hover {
                background-color: #3e3e42;
            }
            QToolButton:checked {
                background-color: #3e3e42;
                border: 1px solid #555555;
            }
            /* Fix icons being black on dark background by applying a filter or ensuring contrast */
            /* Since we can't easily filter icons in QSS, we rely on icon color override in code or qtawesome options */
            
            QSplitter::handle {
                background-color: #333333;
            }
            QStatusBar {
                background-color: #007acc;
                color: #ffffff;
            }
            QMenu {
                background-color: #252526;
                color: #d4d4d4;
                border: 1px solid #333333;
            }
            QMenu::item {
                padding: 4px 24px;
            }
            QMenu::item:selected {
                background-color: #3e3e42;
            }
        """,
        "highlight_colors": {
            "header": "#005cc5",
            "bold": "#24292e", # default but bold
            "italic": "#24292e", # default but italic
            "code": "#d73a49",
            "background": "#ffffff",
            "text": "#24292e",
            "selection-background-color": "#b3d7ff"
        },
        "preview_css": """
            body { background-color: #0d1117; color: #c9d1d9; }
            a { color: #58a6ff; }
            code { background-color: #161b22; color: #c9d1d9; }
            pre { background-color: #161b22; }
            blockquote { border-left-color: #30363d; color: #8b949e; }
            table th, table td { border-color: #30363d; }
            tr:nth-child(even) { background-color: #161b22; }
            img { opacity: 0.9; }
        """
    }