"""
DocGen AI — Десктопний додаток (PyQt6).
Головне вікно програми з GUI для генерації технічної документації.
"""
import sys
import os
import markdown as md_lib

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QTextBrowser, QComboBox,
    QLineEdit, QDoubleSpinBox, QSpinBox, QListWidget, QListWidgetItem,
    QSplitter, QGroupBox, QDialog, QFormLayout, QDialogButtonBox,
    QMessageBox, QStatusBar, QMenuBar, QMenu
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QMimeData, QTimer
from PyQt6.QtGui import QFont, QIcon, QDragEnterEvent, QDropEvent, QAction, QKeySequence

from config import Config
from core.doc_generator import DocGenerator
from core.exporters import MarkdownExporter, HTMLExporter

# ─── Стилі (темна тема) ───
STYLESHEET = """
QMainWindow, QDialog { background-color: #0a0a12; }
QWidget { color: #e8e8f0; font-family: 'Segoe UI', sans-serif; font-size: 13px; }
QGroupBox {
    background-color: #111827; border: 1px solid rgba(124,58,237,0.15);
    border-radius: 12px; margin-top: 14px; padding: 16px 12px 12px 12px;
    font-weight: 600; font-size: 13px;
}
QGroupBox::title {
    subcontrol-origin: margin; left: 14px; padding: 0 6px;
    color: #a78bfa;
}
QPushButton {
    background-color: #1a1f35; color: #e8e8f0; border: 1px solid rgba(124,58,237,0.2);
    border-radius: 8px; padding: 8px 18px; font-weight: 500;
}
QPushButton:hover { background-color: #252b45; border-color: rgba(124,58,237,0.4); }
QPushButton:disabled { opacity: 0.4; color: #555a72; }
QPushButton#btnGenerate {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #7c3aed,stop:1 #5b21b6);
    color: white; font-size: 14px; padding: 12px; font-weight: 700; border: none;
}
QPushButton#btnGenerate:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #8b5cf6,stop:1 #6d28d9);
}
QPushButton#btnGenerate:disabled { background: #333; color: #666; }
QListWidget {
    background-color: #0f1423; border: 1px solid rgba(124,58,237,0.12);
    border-radius: 8px; padding: 4px; outline: none;
}
QListWidget::item {
    padding: 6px 8px; border-radius: 6px; margin: 2px 0;
}
QListWidget::item:hover { background-color: rgba(124,58,237,0.08); }
QListWidget::item:selected { background-color: rgba(124,58,237,0.18); color: #a78bfa; }
QComboBox {
    background-color: #0f1423; border: 1px solid rgba(124,58,237,0.15);
    border-radius: 8px; padding: 6px 10px;
}
QComboBox:focus { border-color: #7c3aed; }
QComboBox QAbstractItemView { background-color: #111827; border: 1px solid #7c3aed; }
QLineEdit, QSpinBox, QDoubleSpinBox {
    background-color: #0f1423; border: 1px solid rgba(124,58,237,0.15);
    border-radius: 8px; padding: 6px 10px;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color: #7c3aed; }
QTextBrowser {
    background-color: #0d1117; border: 1px solid rgba(124,58,237,0.12);
    border-radius: 10px; padding: 16px; font-size: 14px; line-height: 1.7;
}
QStatusBar { background-color: #0a0a12; color: #555a72; border-top: 1px solid rgba(124,58,237,0.1); }
QSplitter::handle { background-color: rgba(124,58,237,0.1); width: 3px; }
QLabel#lblTitle {
    font-size: 20px; font-weight: 800;
    color: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #a78bfa,stop:1 #67e8f9);
}
QLabel#lblDrop {
    background-color: #0f1423; border: 2px dashed rgba(124,58,237,0.3);
    border-radius: 12px; padding: 28px; color: #8b8fa8; font-size: 13px;
}
QLabel#lblDrop:hover { border-color: #7c3aed; background-color: rgba(124,58,237,0.04); }
"""


class DropLabel(QLabel):
    """Зона drag & drop для завантаження файлів та папок."""
    files_dropped = pyqtSignal(list)

    def __init__(self):
        super().__init__("📂  Перетягніть файли або папку сюди\nабо натисніть для вибору")
        self.setObjectName("lblDrop")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumHeight(90)
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Підтримуються файли: Python, JS, TS, Java, C#, Go, Rust та інші")

    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self.setStyleSheet("QLabel#lblDrop{border-color:#7c3aed;background:rgba(124,58,237,0.08);}")

    def dragLeaveEvent(self, e):
        self.setStyleSheet("")

    def dropEvent(self, e: QDropEvent):
        self.setStyleSheet("")
        all_paths = []
        for u in e.mimeData().urls():
            p = u.toLocalFile()
            if not p:
                continue
            if os.path.isdir(p):
                # Рекурсивно зібрати файли з папки
                for root, _, fnames in os.walk(p):
                    for fn in fnames:
                        all_paths.append(os.path.join(root, fn))
            else:
                all_paths.append(p)
        if all_paths:
            self.files_dropped.emit(all_paths)

    def mousePressEvent(self, e):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Обрати файли", "",
            "Код (*.py *.js *.ts *.java *.cs *.cpp *.c *.go *.rs *.rb *.php);;Всі (*.*)"
        )
        if paths:
            self.files_dropped.emit(paths)


class GenerateThread(QThread):
    """Фоновий потік для генерації документації."""
    finished = pyqtSignal(str, str)  # result, doc_type_label
    error = pyqtSignal(str)

    def __init__(self, generator, files, doc_type, language):
        super().__init__()
        self.generator = generator
        self.files = files
        self.doc_type = doc_type
        self.language = language

    def run(self):
        try:
            result = self.generator.generate(self.files, self.doc_type, self.language)
            label = Config.DOC_TYPES.get(self.doc_type, self.doc_type)
            self.finished.emit(result, label)
        except Exception as e:
            self.error.emit(str(e))


class SettingsDialog(QDialog):
    """Діалог налаштувань LLM."""
    def __init__(self, generator, parent=None):
        super().__init__(parent)
        self.generator = generator
        self.setWindowTitle("⚙️ Налаштування LLM")
        self.setMinimumWidth(400)
        self.setStyleSheet(STYLESHEET)
        layout = QFormLayout(self)

        self.api_key = QLineEdit()
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key.setPlaceholderText("sk-..." if not generator.pipeline.api_key else "••• (встановлено)")
        layout.addRow("API Ключ:", self.api_key)

        self.model = QComboBox()
        self.model.addItems(["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"])
        self.model.setCurrentText(generator.pipeline.model)
        layout.addRow("Модель:", self.model)

        self.temp = QDoubleSpinBox()
        self.temp.setRange(0.0, 1.0)
        self.temp.setSingleStep(0.1)
        self.temp.setValue(generator.pipeline.temperature)
        layout.addRow("Температура:", self.temp)

        self.tokens = QSpinBox()
        self.tokens.setRange(256, 16384)
        self.tokens.setSingleStep(256)
        self.tokens.setValue(generator.pipeline.max_tokens)
        layout.addRow("Макс. токенів:", self.tokens)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save_and_close)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def save_and_close(self):
        key = self.api_key.text().strip()
        self.generator.update_settings(
            api_key=key if key else "",
            model=self.model.currentText(),
            temperature=self.temp.value(),
            max_tokens=self.tokens.value(),
        )
        self.accept()


class MainWindow(QMainWindow):
    """Головне вікно програми DocGen AI."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DocGen AI — Генератор технічної документації")
        self.setMinimumSize(1100, 650)
        self.resize(1280, 750)

        Config.ensure_dirs()
        self.generator = DocGenerator(
            api_key=Config.OPENAI_API_KEY, model=Config.LLM_MODEL,
            temperature=Config.LLM_TEMPERATURE, max_tokens=Config.LLM_MAX_TOKENS,
        )
        self.loaded_files: dict[str, str] = {}
        self.last_markdown = ""
        self.last_doc_type = ""
        self._thread = None

        self._build_ui()
        self._update_status()

    def _build_ui(self):
        # ─── Меню ───
        menubar = self.menuBar()
        menubar.setStyleSheet("QMenuBar{background:#0a0a12;color:#e8e8f0;border-bottom:1px solid rgba(124,58,237,0.1);}"
                              "QMenuBar::item:selected{background:rgba(124,58,237,0.2);}"
                              "QMenu{background:#111827;color:#e8e8f0;border:1px solid rgba(124,58,237,0.2);}"
                              "QMenu::item:selected{background:rgba(124,58,237,0.25);}")

        menu_file = menubar.addMenu("Файл")
        act_open = QAction("📂 Відкрити файли...", self)
        act_open.setShortcut(QKeySequence("Ctrl+O"))
        act_open.triggered.connect(self._open_files_dialog)
        menu_file.addAction(act_open)

        act_open_folder = QAction("📁 Відкрити папку...", self)
        act_open_folder.setShortcut(QKeySequence("Ctrl+Shift+O"))
        act_open_folder.triggered.connect(self._open_folder_dialog)
        menu_file.addAction(act_open_folder)
        menu_file.addSeparator()

        act_save_md = QAction("💾 Зберегти .md", self)
        act_save_md.setShortcut(QKeySequence("Ctrl+S"))
        act_save_md.triggered.connect(lambda: self._export("md"))
        menu_file.addAction(act_save_md)

        act_save_html = QAction("💾 Зберегти .html", self)
        act_save_html.setShortcut(QKeySequence("Ctrl+Shift+S"))
        act_save_html.triggered.connect(lambda: self._export("html"))
        menu_file.addAction(act_save_html)
        menu_file.addSeparator()

        act_quit = QAction("Вихід", self)
        act_quit.setShortcut(QKeySequence("Ctrl+Q"))
        act_quit.triggered.connect(self.close)
        menu_file.addAction(act_quit)

        menu_gen = menubar.addMenu("Генерація")
        act_gen = QAction("⚡ Згенерувати", self)
        act_gen.setShortcut(QKeySequence("Ctrl+G"))
        act_gen.triggered.connect(self._generate)
        menu_gen.addAction(act_gen)

        act_copy = QAction("📋 Копіювати результат", self)
        act_copy.setShortcut(QKeySequence("Ctrl+Shift+C"))
        act_copy.triggered.connect(self._copy_to_clipboard)
        menu_gen.addAction(act_copy)

        menu_help = menubar.addMenu("Довідка")
        act_about = QAction("Про програму", self)
        act_about.triggered.connect(self._show_about)
        menu_help.addAction(act_about)

        # ─── Центральний віджет ───
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 8, 16, 8)

        # ─── Заголовок ───
        header = QHBoxLayout()
        title = QLabel("📄 DocGen AI")
        title.setObjectName("lblTitle")
        header.addWidget(title)
        header.addStretch()

        self.lbl_stats = QLabel("0 файлів · 0 рядків")
        self.lbl_stats.setStyleSheet("color:#555a72;font-size:11px;font-family:'Consolas',monospace;")
        header.addWidget(self.lbl_stats)

        self.lbl_status = QLabel("● Demo-режим")
        self.lbl_status.setStyleSheet("color:#f59e0b;font-size:12px;")
        header.addWidget(self.lbl_status)

        btn_settings = QPushButton("⚙️ Налаштування")
        btn_settings.setToolTip("Налаштувати OpenAI API ключ та модель (Ctrl+,)")
        btn_settings.setShortcut(QKeySequence("Ctrl+,"))
        btn_settings.clicked.connect(self._open_settings)
        header.addWidget(btn_settings)
        root.addLayout(header)

        # ─── Головний splitter ───
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── Ліва панель ──
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Drag & Drop
        grp_upload = QGroupBox("📁 Завантаження файлів")
        ul = QVBoxLayout(grp_upload)
        self.drop_label = DropLabel()
        self.drop_label.files_dropped.connect(self._add_files)
        ul.addWidget(self.drop_label)
        left_layout.addWidget(grp_upload)

        # Список файлів
        grp_files = QGroupBox("📋 Завантажені файли")
        fl = QVBoxLayout(grp_files)
        self.file_list = QListWidget()
        fl.addWidget(self.file_list)
        btn_row = QHBoxLayout()
        btn_del = QPushButton("🗑 Видалити обраний")
        btn_del.setToolTip("Видалити обраний файл зі списку (Del)")
        btn_del.setShortcut(QKeySequence("Delete"))
        btn_del.clicked.connect(self._delete_selected)
        btn_clear = QPushButton("🧹 Очистити все")
        btn_clear.setToolTip("Видалити всі файли")
        btn_clear.clicked.connect(self._clear_files)
        btn_row.addWidget(btn_del)
        btn_row.addWidget(btn_clear)
        fl.addLayout(btn_row)
        left_layout.addWidget(grp_files)

        # Налаштування генерації
        grp_gen = QGroupBox("⚡ Генерація")
        gl = QVBoxLayout(grp_gen)

        gl.addWidget(QLabel("Тип документації:"))
        self.combo_type = QComboBox()
        for key, label in Config.DOC_TYPES.items():
            self.combo_type.addItem(label, key)
        gl.addWidget(self.combo_type)

        gl.addWidget(QLabel("Мова:"))
        self.combo_lang = QComboBox()
        self.combo_lang.addItem("🇺🇦 Українська", "uk")
        self.combo_lang.addItem("🇬🇧 English", "en")
        gl.addWidget(self.combo_lang)

        self.btn_generate = QPushButton("⚡ Згенерувати документацію  (Ctrl+G)")
        self.btn_generate.setObjectName("btnGenerate")
        self.btn_generate.setEnabled(False)
        self.btn_generate.setToolTip("Згенерувати документацію для завантажених файлів")
        self.btn_generate.clicked.connect(self._generate)
        gl.addWidget(self.btn_generate)
        left_layout.addWidget(grp_gen)

        left_layout.addStretch()
        splitter.addWidget(left)

        # ── Права панель (перегляд) ──
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        grp_preview = QGroupBox("👁 Перегляд документації")
        pl = QVBoxLayout(grp_preview)

        self.preview = QTextBrowser()
        self.preview.setOpenExternalLinks(True)
        self.preview.setPlaceholderText("Документація з'явиться тут після генерації...")
        pl.addWidget(self.preview)

        # Кнопки під превʼю
        export_row = QHBoxLayout()
        self.btn_toggle = QPushButton("📝 Markdown")
        self.btn_toggle.setToolTip("Переключити між Preview та Markdown")
        self.btn_toggle.clicked.connect(self._toggle_view)
        self.btn_toggle.setEnabled(False)
        export_row.addWidget(self.btn_toggle)

        self.btn_copy = QPushButton("📋 Копіювати")
        self.btn_copy.setToolTip("Копіювати Markdown у буфер обміну (Ctrl+Shift+C)")
        self.btn_copy.clicked.connect(self._copy_to_clipboard)
        self.btn_copy.setEnabled(False)
        export_row.addWidget(self.btn_copy)

        export_row.addStretch()

        self.btn_export_md = QPushButton("💾 Зберегти .md")
        self.btn_export_md.setToolTip("Зберегти як Markdown файл (Ctrl+S)")
        self.btn_export_md.clicked.connect(lambda: self._export("md"))
        self.btn_export_md.setEnabled(False)
        export_row.addWidget(self.btn_export_md)

        self.btn_export_html = QPushButton("💾 Зберегти .html")
        self.btn_export_html.setToolTip("Зберегти як HTML файл (Ctrl+Shift+S)")
        self.btn_export_html.clicked.connect(lambda: self._export("html"))
        self.btn_export_html.setEnabled(False)
        export_row.addWidget(self.btn_export_html)
        pl.addLayout(export_row)
        right_layout.addWidget(grp_preview)
        splitter.addWidget(right)

        splitter.setSizes([340, 700])
        root.addWidget(splitter)

        # Статус бар
        self.statusBar().showMessage("Готово до роботи")

    # ─── Файли ───
    def _add_files(self, paths: list[str]):
        added = 0
        for path in paths:
            ext = os.path.splitext(path)[1].lstrip(".").lower()
            if ext not in Config.ALLOWED_EXTENSIONS:
                self.statusBar().showMessage(f"⚠ Непідтримуваний формат: {os.path.basename(path)}")
                continue
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                name = os.path.basename(path)
                self.loaded_files[name] = content
                added += 1
            except Exception as e:
                self.statusBar().showMessage(f"❌ Помилка: {e}")
        self._refresh_file_list()
        if added:
            self.statusBar().showMessage(f"✅ Завантажено {added} файл(ів)")

    def _open_files_dialog(self):
        """Відкрити діалог вибору файлів (з меню)."""
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Обрати файли", "",
            "Код (*.py *.js *.ts *.java *.cs *.cpp *.c *.go *.rs *.rb *.php);;Всі (*.*)"
        )
        if paths:
            self._add_files(paths)

    def _open_folder_dialog(self):
        """Відкрити діалог вибору папки."""
        folder = QFileDialog.getExistingDirectory(self, "Обрати папку з кодом")
        if folder:
            all_paths = []
            for root, _, fnames in os.walk(folder):
                for fn in fnames:
                    all_paths.append(os.path.join(root, fn))
            if all_paths:
                self._add_files(all_paths)

    def _refresh_file_list(self):
        self.file_list.clear()
        icons = {"py": "🐍", "js": "📜", "ts": "🔷", "java": "☕", "cs": "🟣",
                 "go": "🔵", "rs": "🦀", "rb": "💎", "php": "🐘", "cpp": "⚙️", "c": "⚙️"}
        total_lines = 0
        for name, content in self.loaded_files.items():
            ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
            icon = icons.get(ext, "📄")
            lines = len(content.splitlines())
            total_lines += lines
            item = QListWidgetItem(f"{icon} {name}  ({lines} рядків)")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.file_list.addItem(item)
        self.btn_generate.setEnabled(len(self.loaded_files) > 0)
        self.lbl_stats.setText(f"{len(self.loaded_files)} файлів · {total_lines} рядків")

    def _delete_selected(self):
        item = self.file_list.currentItem()
        if item:
            name = item.data(Qt.ItemDataRole.UserRole)
            self.loaded_files.pop(name, None)
            self._refresh_file_list()

    def _clear_files(self):
        """Очистити всі завантажені файли з підтвердженням."""
        if not self.loaded_files:
            return
        reply = QMessageBox.question(
            self, "Підтвердження",
            f"Видалити всі {len(self.loaded_files)} файл(ів)?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.loaded_files.clear()
            self._refresh_file_list()
            self.preview.clear()
            self.last_markdown = ""
            self._set_export_enabled(False)
            self.statusBar().showMessage("🧹 Файли очищено")

    # ─── Генерація ───
    def _generate(self):
        """Запустити генерацію документації у фоновому потоці."""
        if not self.loaded_files:
            return
        # Запобігти подвійному запуску
        if self._thread and self._thread.isRunning():
            return
        self.btn_generate.setEnabled(False)
        self.btn_generate.setText("⏳ Генерація...")
        self.statusBar().showMessage("Генерація документації...")
        self.preview.setHtml("<p style='color:#8b8fa8;text-align:center;padding:40px;'>⏳ Генерація документації...</p>")

        doc_type = self.combo_type.currentData()
        language = self.combo_lang.currentData()
        files = list(self.loaded_files.items())

        self._thread = GenerateThread(self.generator, files, doc_type, language)
        self._thread.finished.connect(self._on_generated)
        self._thread.error.connect(self._on_error)
        self._thread.start()

    def _on_generated(self, result: str, doc_type_label: str):
        self.last_markdown = result
        self.last_doc_type = self.combo_type.currentData()
        self._show_preview(result)
        self._set_export_enabled(True)
        self.btn_generate.setEnabled(True)
        self.btn_generate.setText("⚡ Згенерувати документацію  (Ctrl+G)")
        mode = "LLM" if self.generator.pipeline.is_available() else "Demo"
        self.statusBar().showMessage(f"✅ {doc_type_label} згенеровано ({mode}-режим)")

    def _on_error(self, msg: str):
        self.btn_generate.setEnabled(True)
        self.btn_generate.setText("⚡ Згенерувати документацію  (Ctrl+G)")
        QMessageBox.critical(self, "Помилка", f"Помилка генерації:\n{msg}")
        self.statusBar().showMessage(f"❌ Помилка: {msg}")

    def _show_preview(self, markdown_text: str):
        html = md_lib.markdown(markdown_text, extensions=[
            "markdown.extensions.fenced_code", "markdown.extensions.tables",
            "markdown.extensions.toc", "markdown.extensions.nl2br",
        ])
        styled = f"""<style>
        body{{color:#e8e8f0;font-family:'Segoe UI',sans-serif;line-height:1.7;}}
        h1{{color:#a78bfa;font-size:22px;margin:8px 0 12px;}}
        h2{{color:#c4b5fd;font-size:18px;border-bottom:1px solid rgba(124,58,237,0.2);padding-bottom:4px;margin:18px 0 8px;}}
        h3{{color:#67e8f9;font-size:15px;margin:14px 0 6px;}}
        code{{background:rgba(124,58,237,0.15);padding:2px 5px;border-radius:4px;color:#c4b5fd;font-family:Consolas,monospace;}}
        pre{{background:#0a0a12;padding:12px;border-radius:8px;border:1px solid rgba(124,58,237,0.15);overflow-x:auto;}}
        pre code{{background:none;padding:0;color:#e8e8f0;}}
        table{{border-collapse:collapse;width:100%;margin:8px 0;}}
        th,td{{padding:6px 10px;border-bottom:1px solid rgba(124,58,237,0.15);text-align:left;}}
        th{{background:rgba(124,58,237,0.1);color:#c4b5fd;font-weight:600;}}
        blockquote{{border-left:3px solid #7c3aed;padding:6px 12px;margin:8px 0;background:rgba(124,58,237,0.06);}}
        a{{color:#67e8f9;}}
        ul,ol{{color:#8b8fa8;}}
        </style>{html}"""
        self.preview.setHtml(styled)
        self._showing_source = False
        self.btn_toggle.setText("📝 Markdown")

    _showing_source = False

    def _toggle_view(self):
        if not self.last_markdown:
            return
        self._showing_source = not self._showing_source
        if self._showing_source:
            self.preview.setPlainText(self.last_markdown)
            self.btn_toggle.setText("👁 Preview")
        else:
            self._show_preview(self.last_markdown)

    # ─── Експорт ───
    def _export(self, fmt: str):
        if not self.last_markdown:
            return
        doc_label = Config.DOC_TYPES.get(self.last_doc_type, "Documentation")
        default_name = doc_label.replace(" ", "_")

        if fmt == "md":
            path, _ = QFileDialog.getSaveFileName(self, "Зберегти Markdown", f"{default_name}.md", "Markdown (*.md)")
            if path:
                content = MarkdownExporter.export(self.last_markdown, title=doc_label)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                self.statusBar().showMessage(f"💾 Збережено: {path}")
        elif fmt == "html":
            path, _ = QFileDialog.getSaveFileName(self, "Зберегти HTML", f"{default_name}.html", "HTML (*.html)")
            if path:
                content = HTMLExporter.export(self.last_markdown, title=doc_label)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                self.statusBar().showMessage(f"💾 Збережено: {path}")

    def _set_export_enabled(self, enabled: bool):
        self.btn_export_md.setEnabled(enabled)
        self.btn_export_html.setEnabled(enabled)
        self.btn_toggle.setEnabled(enabled)
        self.btn_copy.setEnabled(enabled)

    def _copy_to_clipboard(self):
        """Копіювати Markdown у буфер обміну."""
        if self.last_markdown:
            QApplication.clipboard().setText(self.last_markdown)
            self.statusBar().showMessage("📋 Скопійовано у буфер обміну")

    # ─── Налаштування ───
    def _open_settings(self):
        dlg = SettingsDialog(self.generator, self)
        if dlg.exec():
            self._update_status()
            self.statusBar().showMessage("✅ Налаштування збережено")

    def _update_status(self):
        if self.generator.pipeline.is_available():
            self.lbl_status.setText("● LLM підключено")
            self.lbl_status.setStyleSheet("color:#10b981;font-size:12px;")
        else:
            self.lbl_status.setText("● Demo-режим")
            self.lbl_status.setStyleSheet("color:#f59e0b;font-size:12px;")

    def _show_about(self):
        """Показати діалог 'Про програму'."""
        QMessageBox.about(
            self, "Про DocGen AI",
            "<h2 style='color:#a78bfa;'>DocGen AI v1.0</h2>"
            "<p>Автоматизований генератор технічної документації</p>"
            "<p>Використовує LangChain + OpenAI для інтелектуальної<br>"
            "генерації документації з вихідного коду.</p>"
            "<hr><p style='color:#8b8fa8;font-size:12px;'>"
            "Підтримувані мови: Python, JavaScript, TypeScript,<br>"
            "Java, C#, C/C++, Go, Rust, Ruby, PHP та інші.</p>"
            "<p style='color:#555;font-size:11px;'>© 2026 DocGen AI</p>"
        )


# ─── Запуск програми ───
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
