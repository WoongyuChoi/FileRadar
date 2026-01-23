from PyQt5.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QWidget,
    QFormLayout,
    QVBoxLayout,
    QLineEdit,
    QLabel,
    QHBoxLayout,
    QMessageBox,
)
from PyQt5.QtCore import Qt


class SettingsDialog(QDialog):
    """
    FileRadar 설정(기본값)만 간단히 관리:
    - include_exts / exclude_dirs
    - max_file_size_mb / context_lines
    - encoding_candidates
    """

    def __init__(self, parent=None, settings: dict = None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.setModal(True)
        self.resize(620, 320)

        self.settings = settings or {"general": {}}
        g = self.settings.get("general", {})

        root = QVBoxLayout(self)

        w = QWidget()
        form = QFormLayout(w)
        form.setLabelAlignment(Qt.AlignRight)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.include_exts = QLineEdit()
        self.include_exts.setPlaceholderText(
            "예: java, xml, yml, yaml, properties, gradle, md, js, ts, tsx"
        )
        self.include_exts.setText(g.get("include_exts", ""))

        self.exclude_dirs = QLineEdit()
        self.exclude_dirs.setPlaceholderText(
            "예: .git, target, build, node_modules, dist, .gradle, .idea, .vscode"
        )
        self.exclude_dirs.setText(g.get("exclude_dirs", ""))

        self.max_size_mb = QLineEdit()
        self.max_size_mb.setPlaceholderText("예: 10")
        self.max_size_mb.setText(str(g.get("max_file_size_mb", "10")))

        self.context_lines = QLineEdit()
        self.context_lines.setPlaceholderText("예: 10")
        self.context_lines.setText(str(g.get("context_lines", "10")))

        self.encoding_candidates = QLineEdit()
        self.encoding_candidates.setPlaceholderText(
            "예: utf-8, utf-8-sig, cp949, euc-kr, latin-1"
        )
        self.encoding_candidates.setText(
            g.get("encoding_candidates", "utf-8, utf-8-sig, cp949, euc-kr, latin-1")
        )

        form.addRow(QLabel("Include Extensions"), self.include_exts)
        form.addRow(QLabel("Exclude Dirs"), self.exclude_dirs)
        form.addRow(QLabel("Max File Size (MB)"), self.max_size_mb)
        form.addRow(QLabel("Context Lines"), self.context_lines)
        form.addRow(QLabel("Encoding Candidates"), self.encoding_candidates)

        root.addWidget(w)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=self
        )
        self.buttons.accepted.connect(self._on_accept)
        self.buttons.rejected.connect(self.reject)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        bottom.addWidget(self.buttons)
        root.addLayout(bottom)

    def _on_accept(self):
        try:
            mb = int((self.max_size_mb.text() or "0").strip())
            ctx = int((self.context_lines.text() or "0").strip())
            if mb <= 0:
                raise ValueError("Max File Size(MB)는 1 이상이어야 합니다.")
            if ctx < 0:
                raise ValueError("Context Lines는 0 이상이어야 합니다.")
        except Exception as e:
            QMessageBox.warning(self, "Settings", f"입력값이 올바르지 않습니다.\n{e}")
            return
        self.accept()

    def values(self) -> dict:
        return {
            "general": {
                "include_exts": (self.include_exts.text() or "").strip(),
                "exclude_dirs": (self.exclude_dirs.text() or "").strip(),
                "max_file_size_mb": int((self.max_size_mb.text() or "10").strip()),
                "context_lines": int((self.context_lines.text() or "10").strip()),
                "encoding_candidates": (self.encoding_candidates.text() or "").strip(),
            }
        }
