"""
DocGen AI — Аналізатор вихідного коду.

Цей модуль відповідає за парсинг та аналіз файлів вихідного коду.
Для Python використовується глибокий аналіз через AST (Abstract Syntax Tree),
для інших мов програмування — аналіз через регулярні вирази (regex).

Підтримувані мови: Python, JavaScript, TypeScript, Java, C#, C/C++,
Go, Rust, Ruby, PHP, Swift, Kotlin, Scala, R, SQL, HTML, CSS, JSON, YAML та інші.
"""
import ast
import re
import os
from dataclasses import dataclass, field
from typing import Optional


# ─────────────────────────────────────────────
# Структури даних (dataclass) для зберігання
# результатів аналізу коду
# ─────────────────────────────────────────────

@dataclass
class FunctionInfo:
    """
    Інформація про функцію або метод.

    Зберігає назву, параметри, тип повернення, документацію,
    декоратори та інші метадані функції.
    """
    name: str                                        # Назва функції
    args: list[str] = field(default_factory=list)     # Список аргументів (з анотаціями типів)
    return_type: Optional[str] = None                 # Тип повернення (якщо вказано)
    docstring: Optional[str] = None                   # Рядок документації (docstring)
    decorators: list[str] = field(default_factory=list)  # Список декораторів
    is_method: bool = False                           # Чи є це методом класу
    is_async: bool = False                            # Чи є це асинхронною функцією
    line_number: int = 0                              # Номер рядка у файлі
    body_lines: int = 0                               # Кількість рядків у тілі функції


@dataclass
class ClassInfo:
    """
    Інформація про клас.

    Зберігає назву класу, базові класи, документацію,
    методи та декоратори.
    """
    name: str                                         # Назва класу
    bases: list[str] = field(default_factory=list)     # Список базових (батьківських) класів
    docstring: Optional[str] = None                    # Рядок документації класу
    methods: list[FunctionInfo] = field(default_factory=list)  # Список методів класу
    decorators: list[str] = field(default_factory=list)  # Список декораторів класу
    line_number: int = 0                               # Номер рядка у файлі


@dataclass
class ImportInfo:
    """
    Інформація про імпорт модуля.

    Зберігає назву модуля, імпортовані імена та тип імпорту
    (звичайний import чи from ... import).
    """
    module: str                                        # Назва модуля
    names: list[str] = field(default_factory=list)      # Список імпортованих імен
    is_from: bool = False                               # True якщо це "from X import Y"


@dataclass
class FileAnalysis:
    """
    Повний результат аналізу одного файлу.

    Містить всю витягнуту інформацію: мову програмування,
    документацію модуля, імпорти, класи, функції, змінні
    та статистику рядків коду.
    """
    filename: str                                       # Назва файлу
    language: str                                       # Мова програмування
    module_docstring: Optional[str] = None              # Документація модуля (верхній docstring)
    imports: list[ImportInfo] = field(default_factory=list)      # Список імпортів
    classes: list[ClassInfo] = field(default_factory=list)       # Список класів
    functions: list[FunctionInfo] = field(default_factory=list)  # Список функцій верхнього рівня
    global_variables: list[str] = field(default_factory=list)    # Глобальні змінні
    total_lines: int = 0                                # Загальна кількість рядків
    code_lines: int = 0                                 # Кількість рядків коду
    comment_lines: int = 0                              # Кількість рядків коментарів
    raw_content: str = ""                               # Оригінальний вміст файлу


# ─────────────────────────────────────────────
# Головний клас аналізатора коду
# ─────────────────────────────────────────────

class CodeAnalyzer:
    """
    Аналізатор вихідного коду з підтримкою різних мов програмування.

    Використовує AST для Python та regex для інших мов.
    Витягує класи, функції, імпорти, змінні та статистику коду.
    """

    # Маппінг розширень файлів на назви мов програмування
    LANGUAGE_MAP = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".jsx": "javascript",
        ".tsx": "typescript",
        ".java": "java",
        ".cs": "csharp",
        ".cpp": "cpp",
        ".c": "c",
        ".h": "c",
        ".go": "go",
        ".rs": "rust",
        ".rb": "ruby",
        ".php": "php",
        ".swift": "swift",
        ".kt": "kotlin",
        ".scala": "scala",
        # ".r" — мова R (статистика), вимкнено за запитом
        ".sql": "sql",
        ".html": "html",
        ".css": "css",
        ".json": "json",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".toml": "toml",
        ".xml": "xml",
        ".md": "markdown",
        ".txt": "text",
    }

    def detect_language(self, filename: str) -> str:
        """
        Визначити мову програмування за розширенням файлу.

        Args:
            filename: Ім'я файлу (наприклад, "main.py")

        Returns:
            Назва мови програмування або "unknown"
        """
        ext = os.path.splitext(filename)[1].lower()
        return self.LANGUAGE_MAP.get(ext, "unknown")

    def analyze_file(self, filename: str, content: str) -> FileAnalysis:
        """
        Аналізувати файл і повернути структуровану інформацію.

        Автоматично визначає мову програмування та обирає
        відповідний метод аналізу (AST для Python, regex для інших).

        Args:
            filename: Ім'я файлу
            content: Текстовий вміст файлу

        Returns:
            FileAnalysis з результатами аналізу
        """
        language = self.detect_language(filename)

        # Створити базовий об'єкт результату аналізу
        analysis = FileAnalysis(
            filename=filename,
            language=language,
            raw_content=content,
            total_lines=len(content.splitlines()),
        )

        # Обрати метод аналізу залежно від мови
        if language == "python":
            self._analyze_python(content, analysis)
        else:
            self._analyze_generic(content, analysis, language)

        return analysis

    # ─── Аналіз Python через AST ───

    def _analyze_python(self, content: str, analysis: FileAnalysis):
        """
        Глибокий аналіз Python коду через AST (Abstract Syntax Tree).

        Витягує: docstring модуля, імпорти, класи з методами,
        функції верхнього рівня, глобальні змінні та статистику рядків.

        Args:
            content: Вихідний код Python файлу
            analysis: Об'єкт FileAnalysis для заповнення результатами
        """
        try:
            # Спроба розібрати код через AST
            tree = ast.parse(content)
        except SyntaxError:
            # Якщо є синтаксична помилка — використати загальний regex-аналіз
            self._analyze_generic(content, analysis, "python")
            return

        # Витягнути docstring модуля (перший рядковий літерал у файлі)
        analysis.module_docstring = ast.get_docstring(tree)

        # Підрахунок рядків коду та коментарів
        lines = content.splitlines()
        analysis.code_lines = sum(
            1 for line in lines
            if line.strip() and not line.strip().startswith("#")
        )
        analysis.comment_lines = sum(
            1 for line in lines
            if line.strip().startswith("#")
        )

        # Обхід усього AST дерева для пошуку імпортів
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                # Звичайний import: import os, sys
                for alias in node.names:
                    analysis.imports.append(ImportInfo(
                        module=alias.name,
                        names=[alias.asname or alias.name],
                        is_from=False,
                    ))
            elif isinstance(node, ast.ImportFrom):
                # From-імпорт: from os import path
                analysis.imports.append(ImportInfo(
                    module=node.module or "",
                    names=[alias.name for alias in node.names],
                    is_from=True,
                ))

        # Обробка вузлів верхнього рівня (класи, функції, змінні)
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.ClassDef):
                # Знайдено визначення класу
                class_info = self._extract_class_info(node)
                analysis.classes.append(class_info)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Знайдено визначення функції (звичайної або async)
                func_info = self._extract_function_info(node)
                analysis.functions.append(func_info)
            elif isinstance(node, ast.Assign):
                # Знайдено присвоєння — можлива глобальна змінна
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        analysis.global_variables.append(target.id)

    def _extract_class_info(self, node: ast.ClassDef) -> ClassInfo:
        """
        Витягнути повну інформацію про клас з AST ноди.

        Args:
            node: AST нода визначення класу

        Returns:
            ClassInfo з інформацією про клас та його методи
        """
        class_info = ClassInfo(
            name=node.name,
            bases=[self._get_name(base) for base in node.bases],
            docstring=ast.get_docstring(node),
            decorators=[self._get_name(d) for d in node.decorator_list],
            line_number=node.lineno,
        )

        # Витягнути всі методи класу
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                func_info = self._extract_function_info(item, is_method=True)
                class_info.methods.append(func_info)

        return class_info

    def _extract_function_info(self, node, is_method=False) -> FunctionInfo:
        """
        Витягнути повну інформацію про функцію/метод з AST ноди.

        Args:
            node: AST нода визначення функції
            is_method: True якщо це метод класу

        Returns:
            FunctionInfo з інформацією про функцію
        """
        # Зібрати список аргументів з анотаціями типів
        args = []
        for arg in node.args.args:
            arg_str = arg.arg
            if arg.annotation:
                arg_str += f": {self._get_annotation(arg.annotation)}"
            args.append(arg_str)

        # Витягнути тип повернення (якщо вказано)
        return_type = None
        if node.returns:
            return_type = self._get_annotation(node.returns)

        return FunctionInfo(
            name=node.name,
            args=args,
            return_type=return_type,
            docstring=ast.get_docstring(node),
            decorators=[self._get_name(d) for d in node.decorator_list],
            is_method=is_method,
            is_async=isinstance(node, ast.AsyncFunctionDef),
            line_number=node.lineno,
            body_lines=node.end_lineno - node.lineno + 1 if node.end_lineno else 0,
        )

    # ─── Допоміжні методи для роботи з AST ───

    def _get_name(self, node) -> str:
        """
        Отримати текстове ім'я з AST ноди.

        Підтримує прості імена (Name), атрибути (a.b.c),
        виклики функцій та літерали.

        Args:
            node: Будь-яка AST нода

        Returns:
            Рядкове представлення імені
        """
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_name(node.value)}.{node.attr}"
        elif isinstance(node, ast.Call):
            return self._get_name(node.func)
        elif isinstance(node, ast.Constant):
            return str(node.value)
        return str(node)

    def _get_annotation(self, node) -> str:
        """
        Отримати текстове представлення анотації типу з AST ноди.

        Підтримує: прості типи (int, str), складні типи (List[int]),
        атрибути (module.Type) та кортежі.

        Args:
            node: AST нода анотації типу

        Returns:
            Рядкове представлення типу
        """
        if isinstance(node, ast.Constant):
            return repr(node.value)
        elif isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_name(node.value)}.{node.attr}"
        elif isinstance(node, ast.Subscript):
            # Для типів як List[int], Dict[str, int] тощо
            return f"{self._get_annotation(node.value)}[{self._get_annotation(node.slice)}]"
        elif isinstance(node, ast.Tuple):
            return ", ".join(self._get_annotation(el) for el in node.elts)
        return ast.dump(node)

    # ─── Загальний аналіз через regex (для не-Python мов) ───

    def _analyze_generic(self, content: str, analysis: FileAnalysis, language: str):
        """
        Загальний regex-аналіз для інших мов програмування.

        Використовує регулярні вирази для пошуку функцій, класів
        та підрахунку рядків коду/коментарів.

        Args:
            content: Вихідний код файлу
            analysis: Об'єкт FileAnalysis для заповнення
            language: Назва мови програмування
        """
        lines = content.splitlines()
        analysis.total_lines = len(lines)

        # Патерни для визначення коментарів у різних мовах
        comment_patterns = {
            "javascript": r"^\s*(//|/\*|\*)",
            "typescript": r"^\s*(//|/\*|\*)",
            "java": r"^\s*(//|/\*|\*)",
            "csharp": r"^\s*(//|/\*|\*|///)",
            "cpp": r"^\s*(//|/\*|\*)",
            "c": r"^\s*(//|/\*|\*)",
            "go": r"^\s*(//|/\*|\*)",
            "rust": r"^\s*(//|/\*|\*)",
            "ruby": r"^\s*#",
            "php": r"^\s*(//|/\*|\*|#)",
            "python": r"^\s*#",
        }

        # Підрахувати рядки коментарів та коду
        comment_re = comment_patterns.get(language, r"^\s*(//|#|/\*|\*)")
        analysis.comment_lines = sum(1 for line in lines if re.match(comment_re, line))
        analysis.code_lines = sum(1 for line in lines if line.strip()) - analysis.comment_lines

        # Патерни для пошуку визначень функцій у різних мовах
        func_patterns = {
            "javascript": r"(?:async\s+)?(?:function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(|(\w+)\s*\(.*\)\s*\{)",
            "typescript": r"(?:async\s+)?(?:function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?[\(<]|(\w+)\s*\(.*\)\s*[:{])",
            "java": r"(?:public|private|protected)?\s*(?:static\s+)?(?:\w+\s+)+(\w+)\s*\(",
            "csharp": r"(?:public|private|protected|internal)?\s*(?:static\s+)?(?:async\s+)?(?:\w+\s+)+(\w+)\s*\(",
            "go": r"func\s+(?:\(\w+\s+\*?\w+\)\s+)?(\w+)\s*\(",
            "rust": r"(?:pub\s+)?(?:async\s+)?fn\s+(\w+)",
            "ruby": r"def\s+(\w+)",
            "php": r"(?:public|private|protected)?\s*(?:static\s+)?function\s+(\w+)",
        }

        # Патерни для пошуку визначень класів у різних мовах
        class_patterns = {
            "javascript": r"class\s+(\w+)",
            "typescript": r"(?:export\s+)?(?:abstract\s+)?class\s+(\w+)",
            "java": r"(?:public\s+)?(?:abstract\s+)?class\s+(\w+)",
            "csharp": r"(?:public|internal)?\s*(?:abstract|static|sealed)?\s*class\s+(\w+)",
            "go": r"type\s+(\w+)\s+struct",
            "rust": r"(?:pub\s+)?struct\s+(\w+)",
            "ruby": r"class\s+(\w+)",
            "php": r"class\s+(\w+)",
        }

        # Витягнути функції з коду
        if language in func_patterns:
            for i, line in enumerate(lines, 1):
                match = re.search(func_patterns[language], line)
                if match:
                    # Взяти першу непорожню групу як назву функції
                    name = next((g for g in match.groups() if g), None)
                    # Ігнорувати ключові слова, які можуть потрапити як "функції"
                    if name and name not in ("if", "for", "while", "switch", "catch"):
                        analysis.functions.append(FunctionInfo(
                            name=name,
                            line_number=i,
                        ))

        # Витягнути класи з коду
        if language in class_patterns:
            for i, line in enumerate(lines, 1):
                match = re.search(class_patterns[language], line)
                if match:
                    analysis.classes.append(ClassInfo(
                        name=match.group(1),
                        line_number=i,
                    ))

    # ─── Форматування результатів для LLM ───

    def format_analysis_for_llm(self, analysis: FileAnalysis) -> str:
        """
        Форматувати результат аналізу для передачі в LLM.

        Створює читабельний Markdown-текст з інформацією про файл,
        який використовується як контекст для генерації документації.

        Args:
            analysis: Результат аналізу файлу

        Returns:
            Форматований текст у Markdown для LLM
        """
        parts = []

        # Заголовок файлу та базова статистика
        parts.append(f"# Файл: {analysis.filename}")
        parts.append(f"- Мова: {analysis.language}")
        parts.append(f"- Рядків коду: {analysis.code_lines}, коментарів: {analysis.comment_lines}, всього: {analysis.total_lines}")

        # Документація модуля
        if analysis.module_docstring:
            parts.append(f"\n## Опис модуля\n{analysis.module_docstring}")

        # Список імпортів
        if analysis.imports:
            parts.append("\n## Імпорти")
            for imp in analysis.imports:
                if imp.is_from:
                    parts.append(f"- from {imp.module} import {', '.join(imp.names)}")
                else:
                    parts.append(f"- import {imp.module}")

        # Інформація про класи
        if analysis.classes:
            parts.append("\n## Класи")
            for cls in analysis.classes:
                bases_str = f" ({', '.join(cls.bases)})" if cls.bases else ""
                parts.append(f"\n### class {cls.name}{bases_str}")
                if cls.docstring:
                    parts.append(f"Опис: {cls.docstring}")
                if cls.decorators:
                    parts.append(f"Декоратори: {', '.join(cls.decorators)}")
                if cls.methods:
                    parts.append("Методи:")
                    for method in cls.methods:
                        async_str = "async " if method.is_async else ""
                        ret_str = f" -> {method.return_type}" if method.return_type else ""
                        args_str = ", ".join(method.args)
                        parts.append(f"  - {async_str}{method.name}({args_str}){ret_str}")
                        if method.docstring:
                            parts.append(f"    Опис: {method.docstring}")

        # Інформація про функції верхнього рівня
        if analysis.functions:
            parts.append("\n## Функції")
            for func in analysis.functions:
                async_str = "async " if func.is_async else ""
                ret_str = f" -> {func.return_type}" if func.return_type else ""
                args_str = ", ".join(func.args)
                parts.append(f"\n### {async_str}{func.name}({args_str}){ret_str}")
                if func.docstring:
                    parts.append(f"Опис: {func.docstring}")
                if func.decorators:
                    parts.append(f"Декоратори: {', '.join(func.decorators)}")

        # Глобальні змінні
        if analysis.global_variables:
            parts.append(f"\n## Глобальні змінні\n{', '.join(analysis.global_variables)}")

        return "\n".join(parts)

    def analyze_multiple_files(self, files: list[tuple[str, str]]) -> list[FileAnalysis]:
        """
        Аналізувати кілька файлів одночасно.

        Args:
            files: Список кортежів (filename, content)

        Returns:
            Список результатів аналізу FileAnalysis
        """
        return [self.analyze_file(name, content) for name, content in files]
