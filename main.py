import sys
import os
import requests
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QSplitter, QTabWidget, QTreeView, QFileSystemModel,
    QVBoxLayout, QWidget, QLineEdit, QPushButton, QMenu, QAction,
    QFileDialog, QMessageBox, QStatusBar, QShortcut, QTextEdit
)
from PyQt5.QtCore import QDir, Qt, QPoint, QRegExp
from PyQt5.QtGui import QFont, QKeySequence, QSyntaxHighlighter, QTextCharFormat, QColor

class SyntaxHighlighter(QSyntaxHighlighter):
    def __init__(self, parent, language=""):
        super().__init__(parent)
        self.language = language.lower()
        self.highlighting_rules = []

        # Gruvbox Dark theme colors
        self.keyword_format = QTextCharFormat()
        self.keyword_format.setForeground(QColor("#fb4934"))  # Red-orange for keywords
        self.string_format = QTextCharFormat()
        self.string_format.setForeground(QColor("#b8bb26"))  # Yellow-green for strings
        self.comment_format = QTextCharFormat()
        self.comment_format.setForeground(QColor("#928374"))  # Gray for comments
        self.number_format = QTextCharFormat()
        self.number_format.setForeground(QColor("#d3869b"))  # Pink for numbers
        self.function_format = QTextCharFormat()
        self.function_format.setForeground(QColor("#8ec07c"))  # Green for functions

        self.setup_rules()

    def setup_rules(self):
        self.highlighting_rules = []

        # Common number pattern
        number_pattern = QRegExp(r'\b[0-9]+(\.[0-9]+)?\b')
        self.highlighting_rules.append((number_pattern, self.number_format))

        if self.language == "python":
            # Python keywords
            keywords = r'\b(and|as|assert|break|class|continue|def|del|elif|else|except|False|finally|for|from|global|if|import|in|is|lambda|None|nonlocal|not|or|pass|raise|return|True|try|while|with|yield)\b'
            self.highlighting_rules.append((QRegExp(keywords), self.keyword_format))
            # Strings
            self.highlighting_rules.append((QRegExp(r'"[^"\\]*(\\.[^"\\]*)*"'), self.string_format))
            self.highlighting_rules.append((QRegExp(r"'[^'\\]*(\\.[^'\\]*)*'"), self.string_format))
            # Comments
            self.highlighting_rules.append((QRegExp(r'#[^\n]*'), self.comment_format))
            self.highlighting_rules.append((QRegExp(r'\bdef\s+[a-zA-Z_][a-zA-Z0-9_]*\s*\('), self.function_format))

        elif self.language == "javascript":
            keywords = r'\b(break|case|catch|class|const|continue|debugger|default|delete|do|else|export|extends|finally|for|function|if|import|in|instanceof|new|return|super|switch|this|throw|try|typeof|var|void|while|with|yield)\b'
            self.highlighting_rules.append((QRegExp(keywords), self.keyword_format))

            self.highlighting_rules.append((QRegExp(r'"[^"\\]*(\\.[^"\\]*)*"'), self.string_format))
            self.highlighting_rules.append((QRegExp(r"'[^'\\]*(\\.[^'\\]*)*'"), self.string_format))
            self.highlighting_rules.append((QRegExp(r'`[^`\\]*(\\.[^`\\]*)*`'), self.string_format))
            self.highlighting_rules.append((QRegExp(r'//[^\n]*'), self.comment_format))
            self.highlighting_rules.append((QRegExp(r'/\*.*?\*/', QRegExp.PatternOption.DotAll), self.comment_format))
            self.highlighting_rules.append((QRegExp(r'\bfunction\s+[a-zA-Z_][a-zA-Z0-9_]*\s*\('), self.function_format))

        elif self.language == "cpp":
            keywords = r'\b(asm|auto|bool|break|case|catch|char|class|const|continue|default|delete|do|double|else|enum|explicit|export|extern|false|float|for|friend|goto|if|inline|int|long|mutable|namespace|new|private|protected|public|register|return|short|signed|sizeof|static|struct|switch|template|this|throw|true|try|typedef|typeid|typename|union|unsigned|using|virtual|void|volatile|while)\b'
            self.highlighting_rules.append((QRegExp(keywords), self.keyword_format))
            self.highlighting_rules.append((QRegExp(r'"[^"\\]*(\\.[^"\\]*)*"'), self.string_format))
            self.highlighting_rules.append((QRegExp(r'//[^\n]*'), self.comment_format))
            self.highlighting_rules.append((QRegExp(r'/\*.*?\*/', QRegExp.PatternOption.DotAll), self.comment_format))
            self.highlighting_rules.append((QRegExp(r'\b[a-zA-Z_][a-zA-Z0-9_]*\s*\([^)]*\)\s*{'), self.function_format))

        elif self.language == "html":
            self.highlighting_rules.append((QRegExp(r'<[a-zA-Z][^>]*>'), self.keyword_format))
            self.highlighting_rules.append((QRegExp(r'\b[a-zA-Z-]+(?=\s*=\s*["\'])'), self.function_format))
            self.highlighting_rules.append((QRegExp(r'"[^"\\]*(\\.[^"\\]*)*"'), self.string_format))
            self.highlighting_rules.append((QRegExp(r"'[^'\\]*(\\.[^'\\]*)*'"), self.string_format))

            self.highlighting_rules.append((QRegExp(r'<!--[\s\S]*?-->'), self.comment_format))

    def highlightBlock(self, text):
        for pattern, format in self.highlighting_rules:
            expression = QRegExp(pattern)
            index = expression.indexIn(text)
            while index >= 0:
                length = expression.matchedLength()
                self.setFormat(index, length, format)
                index = expression.indexIn(text, index + length)

class AITextEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Vulcan AI Text Editor")
        self.setGeometry(100, 100, 1400, 900)

        # Neovim-inspired Gruvbox Dark theme
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #282828;
                color: #ebdbb2;
                font-family: 'Fira Code', 'JetBrains Mono', 'Courier New', monospace;
                font-size: 12px;
            }
            QTreeView {
                background-color: #282828;
                color: #ebdbb2;
                border: none;
                padding: 2px;
                font-size: 12px;
            }
            QTreeView::item:selected {
                background-color: #3c3836;
                color: #ebdbb2;
            }
            QTextEdit, QLineEdit {
                background-color: #1d2021;
                color: #ebdbb2;
                border: none;
                padding: 2px;
                font-family: 'Fira Code', monospace;
                font-size: 12px;
                line-height: 1.2;
            }
            QPushButton {
                background-color: #458588;
                color: #ebdbb2;
                border: none;
                padding: 4px;
                border-radius: 2px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #83a598;
            }
            QTabWidget::pane {
                border: none;
                background-color: #282828;
            }
            QTabBar::tab {
                background-color: #282828;
                color: #928374;
                padding: 4px 8px;
                border: none;
                font-size: 12px;
            }
            QTabBar::tab:selected {
                background-color: #3c3836;
                color: #ebdbb2;
                border-bottom: 2px solid #fabd2f;
            }
            QTabBar::tab:!selected {
                border-bottom: 1px solid #504945;
            }
            QStatusBar {
                background-color: #3c3836;
                color: #ebdbb2;
                font-size: 12px;
                padding: 2px;
            }
            QTextEdit {
                border: 1px solid #504945;
            }
        """)

        # --- Main splitter ---
        main_splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(main_splitter)

        # --- Left Panel: File Tree + Editor Tabs ---
        left_panel = QSplitter()
        left_panel.setOrientation(Qt.Vertical)
        main_splitter.addWidget(left_panel)

        # --- File Tree View ---
        self.file_model = QFileSystemModel()
        self.file_model.setRootPath(QDir.rootPath())
        self.tree_view = QTreeView()
        self.tree_view.setModel(self.file_model)
        self.tree_view.setRootIndex(self.file_model.index(QDir.currentPath()))
        self.tree_view.clicked.connect(self.open_file)
        self.tree_view.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree_view.customContextMenuRequested.connect(self.file_tree_context_menu)

        # Remove extra columns (show only name)
        for i in range(1, self.file_model.columnCount()):
            self.tree_view.hideColumn(i)

        left_panel.addWidget(self.tree_view)

        # --- Editor Tabs ---
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        self.tab_widget.currentChanged.connect(self.update_status_bar)
        left_panel.addWidget(self.tab_widget)
        self.add_new_tab()
        left_panel.setSizes([150, 650])

        # --- Right Panel: AI Chat ---
        chat_widget = QWidget()
        chat_layout = QVBoxLayout(chat_widget)
        chat_layout.setContentsMargins(2, 2, 2, 2)
        main_splitter.addWidget(chat_widget)

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setFont(QFont("Fira Code", 12))
        chat_layout.addWidget(self.chat_display)

        # Input area
        chat_input_layout = QVBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Ask AI (e.g., 'Fix this bug' or 'Write a function')...")
        self.chat_input.setFont(QFont("Fira Code", 12))
        self.chat_input.returnPressed.connect(self.send_message)
        chat_input_layout.addWidget(self.chat_input)

        send_button = QPushButton("Send")
        send_button.clicked.connect(self.send_message)
        chat_input_layout.addWidget(send_button)
        chat_layout.addLayout(chat_input_layout)
        main_splitter.setSizes([1000, 400])

        # --- Status Bar ---
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.update_status_bar()

        # --- AI Settings ---
        self.ai_model_url = "http://localhost:11434/api/chat"

        # --- Shortcuts ---
        self.save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        self.save_shortcut.activated.connect(self.save_current_file)

        self.new_file_shortcut = QShortcut(QKeySequence("Ctrl+N"), self)
        self.new_file_shortcut.activated.connect(self.create_new_file_dialog)

    def add_new_tab(self, file_path=""):
        editor = QTextEdit()
        editor.setFont(QFont("Fira Code", 12))
        editor.setStyleSheet("background-color: #1d2021; color: #ebdbb2; border: 1px solid #504945;")
        editor.setLineWrapMode(QTextEdit.NoWrap)

        language = self.get_language_from_file(file_path)
        editor.highlighter = SyntaxHighlighter(editor.document(), language)

        index = self.tab_widget.addTab(editor, "Untitled" if not file_path else os.path.basename(file_path))
        self.tab_widget.setCurrentIndex(index)
        editor.file_path = file_path
        return editor

    def get_language_from_file(self, file_path):
        if not file_path:
            return ""
        extension = os.path.splitext(file_path)[1].lower()
        language_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.cpp': 'cpp',
            '.c': 'cpp',
            '.h': 'cpp',
            '.hpp': 'cpp',
            '.html': 'html',
            '.htm': 'html'
        }
        return language_map.get(extension, "")

    def get_current_editor(self):
        tab = self.tab_widget.currentWidget()
        return tab if hasattr(tab, "file_path") else None

    def close_tab(self, index):
        if self.tab_widget.count() > 1:
            self.tab_widget.removeTab(index)
        else:
            QMessageBox.information(self, "Info", "At least one editor tab must remain open.")
        self.update_status_bar()

    def open_file(self, index):
        file_path = self.file_model.filePath(index)
        if self.file_model.isDir(index):
            return

        for i in range(self.tab_widget.count()):
            widget = self.tab_widget.widget(i)
            if hasattr(widget, 'file_path') and widget.file_path == file_path:
                self.tab_widget.setCurrentIndex(i)
                return

        editor = self.add_new_tab(file_path)
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                editor.setPlainText(f.read())
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not open file: {str(e)}")
            self.tab_widget.removeTab(self.tab_widget.indexOf(editor))

    def create_new_file_dialog(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Create New File", QDir.currentPath(), "All Files (*)"
        )
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    pass  # Create empty file
                self.open_file(self.file_model.index(file_path))
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not create file: {str(e)}")

    def file_tree_context_menu(self, position: QPoint):
        index = self.tree_view.indexAt(position)
        menu = QMenu()

        new_file_action = QAction("New File", self)
        new_file_action.triggered.connect(self.create_new_file_dialog)
        menu.addAction(new_file_action)

        if index.isValid():
            open_action = QAction("Open", self)
            open_action.triggered.connect(lambda: self.open_file(index))
            menu.addAction(open_action)

        menu.exec_(self.tree_view.viewport().mapToGlobal(position))

    def save_current_file(self):
        editor = self.get_current_editor()
        if not editor:
            return

        if editor.file_path:
            try:
                with open(editor.file_path, 'w', encoding='utf-8') as f:
                    f.write(editor.toPlainText())
                self.statusBar().showMessage(f"Saved: {editor.file_path}", 3000)
                self.tab_widget.setTabText(self.tab_widget.currentIndex(), os.path.basename(editor.file_path))
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Could not save file: {str(e)}")
        else:
            self.save_as()

    def save_as(self):
        editor = self.get_current_editor()
        if not editor:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save File As", QDir.currentPath(), "All Files (*)"
        )
        if file_path:
            editor.file_path = file_path
            editor.highlighter = SyntaxHighlighter(editor.document(), self.get_language_from_file(file_path))
            self.save_current_file()

    def update_status_bar(self):
        editor = self.get_current_editor()
        if editor and editor.file_path:
            mode = "NORMAL"
            self.statusBar().showMessage(f"{editor.file_path} | {mode} | Ln {len(editor.toPlainText().splitlines())}")
        else:
            self.statusBar().showMessage("No file open | NORMAL")

    def send_message(self):
        message = self.chat_input.text().strip()
        if not message:
            return

        self.chat_display.append(f"<b style='color:#ebdbb2;'>You:</b> {message}")
        self.chat_input.clear()

        ai_response = self.get_ai_response(message)
        self.chat_display.append(f"<b style='color:#8ec07c;'>AI:</b> {ai_response}")

    def get_ai_response(self, message):
        try:
            editor = self.get_current_editor()
            code = editor.toPlainText() if editor else ""

            full_prompt = f"Current file content:\n```\n{code}\n```\n\nUser request:\n{message}"

            payload = {
                "model": "qwen3:1.7b",
                "messages": [
                    {"role": "user", "content": full_prompt}
                ],
                "stream": False
            }

            response = requests.post(self.ai_model_url, json=payload, timeout=6902)
            response.raise_for_status()
            response_data = response.json()

            if 'message' in response_data:
                return response_data['message']['content'].strip()
            elif 'choices' in response_data:
                return response_data['choices'][0]['message']['content'].strip()
            else:
                return "Error: Unexpected AI response format."
        except requests.exceptions.RequestException as e:
            return f"Error: {str(e)}"

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AITextEditor()
    window.show()
    sys.exit(app.exec_())