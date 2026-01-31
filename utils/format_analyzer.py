import re

class FormatStateAnalyzer:
    """
    Анализирует текст и положение курсора для определения текущего состояния форматирования.
    Используется для обновления состояния кнопок тулбара (Bold, Italic, H1 и т.д.).
    """
    
    def __init__(self, editor):
        self.editor = editor

    def analyze(self):
        """
        Возвращает словарь с состоянием форматирования для текущей позиции курсора.
        """
        state = {
            "h1": False,
            "h2": False,
            "h3": False,
            "bold": False,
            "italic": False,
            "strike": False,
            "code": False,
            "quote": False,
            "ul": False,
            "ol": False
        }

        try:
            cursor = self.editor.textCursor()
            block = cursor.block()
            if not block.isValid():
                return state
            
            # 1. Получаем текст текущей строки и позицию курсора внутри нее
            line_text = block.text()
            pos = cursor.positionInBlock()
            
            # 2. Проверка заголовков (H1-H3)
            # Если строка начинается с #, и курсор на этой строке
            match = re.match(r"^(#+)\s", line_text)
            header_level = len(match.group(1)) if match else 0
            
            if header_level == 1: state["h1"] = True
            elif header_level == 2: state["h2"] = True
            elif header_level == 3: state["h3"] = True
            
            # 3. Проверка форматирования (Bold, Italic, Code, Strike) через Regex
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
                state["bold"] = True
                
            # ITALIC: *text* или _text_
            # Улучшенный regex, чтобы не ловить bold
            if not state["bold"]:
                if check_cursor_in_regex(r"(?<!\*)\*(?![*]).*?(?<!\*)\*(?![*])") or \
                   check_cursor_in_regex(r"(?<!_)(?<!\w)_(?![_]).*?(?<!_)(?<!\w)_(?![_])"):
                    # Для подчеркивания _text_ чуть сложнее из-за snake_case, но пока оставим простую версию
                    # или используем ту же логику что и в highlighter
                     state["italic"] = True
            
            # STRIKE: ~~text~~
            if check_cursor_in_regex(r"~~.*?~~"):
                state["strike"] = True
                
            # CODE: `text`
            if check_cursor_in_regex(r"`.*?`"):
                state["code"] = True

            # 4. Проверка списков и цитат
            state["quote"] = line_text.startswith("> ")
            state["ul"] = bool(re.match(r"^(\*|\-|\+)\s", line_text))
            state["ol"] = bool(re.match(r"^\d+\.\s", line_text))
            
        except Exception:
            pass
            
        return state
