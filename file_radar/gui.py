import os
import json
import time
from typing import Dict, List

from PyQt5.QtWidgets import (
    QWidget,
    QTableWidgetItem,
    QFileDialog,
    QHeaderView,
    QMessageBox,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QPlainTextEdit,
    QApplication,
)
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QUrl
from PyQt5.QtGui import QDesktopServices, QTextCursor, QTextCharFormat

from file_radar import ui_setup, utils
from file_radar.dialog.settings_dialog import SettingsDialog


class SearchWorker(QThread):
    log = pyqtSignal(str)
    progress = pyqtSignal(int, int)  # scanned, matched
    found = pyqtSignal(dict)  # match dict
    done = pyqtSignal(bool, int, int)  # stopped, scanned, matched

    def __init__(self, params: dict):
        super().__init__()
        self.params = params
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        root = self.params["root_path"]
        include_exts = self.params["include_exts"]
        exclude_dirs = self.params["exclude_dirs"]
        include_hidden = self.params["include_hidden"]
        max_size_bytes = self.params["max_size_bytes"]
        pattern = self.params["pattern"]
        encoding_candidates = self.params["encoding_candidates"]

        scanned = 0
        matched = 0

        t0 = time.time()
        try:
            for path in utils.iter_target_files(
                root,
                include_exts=include_exts,
                exclude_dirs=exclude_dirs,
                include_hidden=include_hidden,
                max_size_bytes=max_size_bytes,
            ):
                if self._stop:
                    self.log.emit("[중단] 사용자가 Stop을 눌렀습니다.")
                    self.done.emit(True, scanned, matched)
                    return

                scanned += 1
                # 너무 로그 과다 방지: 200개마다 찍기
                if scanned % 200 == 0:
                    dt = time.time() - t0
                    self.log.emit(
                        f"[스캔] {scanned} files scanned (matched {matched}) - {dt:.1f}s"
                    )

                hits = utils.find_matches_in_file(
                    path,
                    pattern=pattern,
                    encoding_candidates=encoding_candidates,
                )
                if hits:
                    for h in hits:
                        matched += 1
                        self.found.emit(h)

                if scanned % 20 == 0:
                    self.progress.emit(scanned, matched)

            self.progress.emit(scanned, matched)
            dt = time.time() - t0
            self.log.emit(
                f"[완료] scanned={scanned}, matched={matched}, elapsed={dt:.1f}s"
            )
            self.done.emit(False, scanned, matched)
        except Exception as e:
            self.log.emit(f"[오류] 워커 실행 실패: {type(e).__name__}: {e}")
            self.done.emit(False, scanned, matched)


class SnippetDialog(QDialog):
    def __init__(
        self,
        parent,
        *,
        file_path: str,
        root_path: str,
        line_no: int,
        pattern,
        context_lines: int,
        encoding_candidates: List[str],
    ):
        super().__init__(parent)
        self.setWindowTitle("Snippet")
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.resize(860, 520)

        self.file_path = file_path
        self.root_path = root_path
        self.line_no = line_no
        self.pattern = pattern
        self.context_lines = context_lines
        self.encoding_candidates = encoding_candidates

        rel = file_path
        try:
            if root_path:
                rel = os.path.relpath(file_path, root_path)
        except Exception:
            pass

        top = QLabel(f"<b>{rel}</b>  (line {line_no})")
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)

        snippet, start_line = utils.extract_context_snippet(
            file_path,
            target_line_no=line_no,
            context_lines=context_lines,
            encoding_candidates=encoding_candidates,
        )
        self.text.setPlainText(snippet)
        self._highlight_all(pattern)

        # 스크롤을 target_line이 보이도록 대략 이동
        try:
            target_in_snippet = max(1, line_no - start_line + 1)
            cursor = self.text.textCursor()
            cursor.movePosition(QTextCursor.Start)
            for _ in range(target_in_snippet - 1):
                cursor.movePosition(QTextCursor.Down)
            self.text.setTextCursor(cursor)
        except Exception:
            pass

        btns = QHBoxLayout()
        self.copy_btn = QPushButton("Copy Snippet")
        self.copy_btn.clicked.connect(self._copy_snippet)
        btns.addWidget(self.copy_btn)

        self.open_btn = QPushButton("Open File")
        self.open_btn.clicked.connect(self._open_file)
        btns.addWidget(self.open_btn)

        btns.addStretch(1)

        self.close_btn = QPushButton("Close")
        self.close_btn.clicked.connect(self.accept)
        btns.addWidget(self.close_btn)

        root = QVBoxLayout(self)
        root.addWidget(top)
        root.addWidget(self.text)
        root.addLayout(btns)

    def _copy_snippet(self):
        QApplication.clipboard().setText(self.text.toPlainText())

    def _open_file(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.file_path))

    def _highlight_all(self, pattern):
        # QPlainTextEdit에서 간단 하이라이트: QTextCursor로 전체 탐색
        try:
            doc = self.text.document()
            cursor = QTextCursor(doc)
            fmt = QTextCharFormat()
            fmt.setBackground(Qt.yellow)

            cursor.beginEditBlock()
            # 기존 포맷 초기화(간단히 전체 선택 후 기본 포맷 적용)
            cursor.select(QTextCursor.Document)
            cursor.setCharFormat(QTextCharFormat())
            cursor.clearSelection()

            text = self.text.toPlainText()
            for m in pattern.finditer(text):
                c = QTextCursor(doc)
                c.setPosition(m.start())
                c.setPosition(m.end(), QTextCursor.KeepAnchor)
                c.setCharFormat(fmt)
            cursor.endEditBlock()
        except Exception:
            pass


class FileRadarApp(QWidget):
    def __init__(self):
        super().__init__()
        ui_setup.init_ui(self)

        # 기본 설정(간단)
        self.settings = {
            "general": {
                "exclude_dirs": ".git,target,build,node_modules,dist,.gradle,.idea,.vscode",
                "include_exts": "java,kt,kts,groovy,scala,xml,yml,yaml,properties,gradle,md,txt,json,sql,js,jsx,ts,tsx,py,sh,bash,zsh,bat,cmd,ps1,html,css,scss,sass,less,env,ini,conf,cfg,toml,proto,graphql,gql",
                "max_file_size_mb": 10,
                "context_lines": 10,
                "encoding_candidates": "utf-8, utf-8-sig, cp949, euc-kr, latin-1",
            }
        }

        # 초기값 UI에 반영(비어있을 때만)
        self._apply_defaults_to_ui()

        self._worker = None
        self._results: List[Dict] = []

        # 더블클릭 → snippet
        self.result_table.cellDoubleClicked.connect(self.open_snippet_from_row)

        # Enter로 Search 동작
        self.keyword_input.returnPressed.connect(self.start_search)

    # ─────────────────────────────────
    def _apply_defaults_to_ui(self):
        g = self.settings.get("general", {})
        if not self.include_ext_input.text().strip():
            self.include_ext_input.setText(g.get("include_exts", ""))
        if not self.exclude_dir_input.text().strip():
            self.exclude_dir_input.setText(g.get("exclude_dirs", ""))
        if not self.max_size_input.text().strip():
            self.max_size_input.setText(str(g.get("max_file_size_mb", 10)))
        if not self.context_lines_input.text().strip():
            self.context_lines_input.setText(str(g.get("context_lines", 10)))

    def log_to_console(self, message: str) -> None:
        ui_setup.log_to_console(self, message)

    def reset_ui(self) -> None:
        try:
            if self._worker and self._worker.isRunning():
                self.stop_search()

            self.root_path_input.clear()
            self.keyword_input.clear()

            self._apply_defaults_to_ui()

            self.case_insensitive_chk.setChecked(True)
            self.regex_chk.setChecked(False)
            self.whole_word_chk.setChecked(False)
            self.hidden_files_chk.setChecked(False)

            self.console_output.clear()
            self.result_table.setRowCount(0)
            self._results = []

            self.status_label.setText("Ready")
            self.progress_bar.setRange(0, 1)
            self.progress_bar.setValue(0)

            self.log_to_console("[초기화] 입력/결과를 초기화했습니다.")
        except Exception as e:
            self.log_to_console(f"초기화 오류: {e}")

    def open_settings(self) -> None:
        try:
            dlg = SettingsDialog(parent=self, settings=self.settings)
            if dlg.exec_():
                self.settings = dlg.values()
                self._apply_defaults_to_ui()
                self.log_to_console("[설정] 기본 설정을 업데이트했습니다.")
            else:
                self.log_to_console("[설정] 변경 없이 닫았습니다.")
        except Exception as e:
            self.log_to_console(f"설정 열기 오류: {e}")

    def browse_root_path(self) -> None:
        try:
            d = QFileDialog.getExistingDirectory(self, "Select Root Folder")
            if d:
                self.root_path_input.setText(d)
        except Exception as e:
            self.log_to_console(f"폴더 선택 오류: {e}")

    # ─────────────────────────────────
    def start_search(self) -> None:
        try:
            if self._worker and self._worker.isRunning():
                self.log_to_console("[안내] 이미 검색 중입니다.")
                return

            root = self.root_path_input.text().strip()
            keyword = self.keyword_input.text().strip()

            if not root or not os.path.isdir(root):
                self.log_to_console(
                    "Root Path가 올바르지 않습니다. 폴더를 선택해 주세요."
                )
                return
            if not keyword:
                self.log_to_console("검색어를 입력해 주세요.")
                return

            include_exts = utils.normalize_ext_list(
                utils.parse_csv_list(self.include_ext_input.text())
            )
            exclude_dirs = utils.parse_csv_list(self.exclude_dir_input.text())
            include_hidden = self.hidden_files_chk.isChecked()

            # max size
            try:
                max_mb = int((self.max_size_input.text() or "0").strip())
                if max_mb <= 0:
                    max_mb = 10
            except Exception:
                max_mb = 10
            max_size_bytes = max_mb * 1024 * 1024

            # context lines
            try:
                ctx = int((self.context_lines_input.text() or "10").strip())
                if ctx < 0:
                    ctx = 10
            except Exception:
                ctx = 10

            regex = self.regex_chk.isChecked()
            whole_word = self.whole_word_chk.isChecked()
            ignore_case = self.case_insensitive_chk.isChecked()

            pattern = utils.compile_pattern(
                keyword,
                regex=regex,
                whole_word=whole_word,
                ignore_case=ignore_case,
            )

            enc_s = (
                self.settings.get("general", {}).get("encoding_candidates") or ""
            ).strip()
            encoding_candidates = (
                utils.parse_csv_list(enc_s) or utils.DEFAULT_ENCODING_CANDIDATES
            )

            # UI 준비
            self.result_table.setRowCount(0)
            self._results = []

            self.search_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)

            self.progress_bar.setRange(0, 0)  # busy
            self.status_label.setText("Searching…")
            self.log_to_console(
                f"[실행] root={root}, keyword='{keyword}', ext={include_exts or '(all)'} "
                f"exclude={exclude_dirs or '(none)'} max={max_mb}MB"
            )

            params = {
                "root_path": root,
                "include_exts": include_exts,
                "exclude_dirs": exclude_dirs,
                "include_hidden": include_hidden,
                "max_size_bytes": max_size_bytes,
                "pattern": pattern,
                "encoding_candidates": encoding_candidates,
            }

            self._worker = SearchWorker(params)
            self._worker.log.connect(self.log_to_console)
            self._worker.progress.connect(self._on_progress)
            self._worker.found.connect(self._on_found)
            self._worker.done.connect(self._on_done)
            self._worker.start()

        except Exception as e:
            self.log_to_console(f"검색 시작 오류: {e}")

    def stop_search(self) -> None:
        try:
            if self._worker and self._worker.isRunning():
                self._worker.stop()
                self.log_to_console("[요청] Stop 요청을 보냈습니다.")
        except Exception as e:
            self.log_to_console(f"중단 오류: {e}")

    # ─────────────────────────────────
    def _append_row(self, match: Dict):
        root = self.root_path_input.text().strip()
        path = match.get("path", "")
        rel = path
        try:
            rel = os.path.relpath(path, root)
        except Exception:
            pass

        line_no = match.get("line_no", "")
        preview = match.get("preview", "")
        hits = match.get("hits", 1)

        r = self.result_table.rowCount()
        self.result_table.insertRow(r)

        it_file = QTableWidgetItem(rel)
        it_file.setData(Qt.UserRole, match)  # 전체 match dict 저장
        self.result_table.setItem(r, 0, it_file)

        self.result_table.setItem(r, 1, QTableWidgetItem(str(line_no)))
        self.result_table.setItem(r, 2, QTableWidgetItem(preview))
        self.result_table.setItem(r, 3, QTableWidgetItem(str(hits)))

        self.result_table.scrollToBottom()

    def _on_found(self, match: Dict):
        self._results.append(match)
        self._append_row(match)

        # 상태도 조금 더 즉시 반영
        scanned = getattr(self, "_scanned", 0)
        matched = len(self._results)
        self.status_label.setText(f"Searching…  scanned {scanned} | matched {matched}")

    def _on_progress(self, scanned: int, matched: int):
        self._scanned = scanned
        self.status_label.setText(f"Searching…  scanned {scanned} | matched {matched}")

    def _on_done(self, stopped: bool, scanned: int, matched: int):
        self.search_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)

        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)

        if stopped:
            self.status_label.setText(f"Stopped. scanned {scanned} | matched {matched}")
        else:
            self.status_label.setText(f"Done. scanned {scanned} | matched {matched}")
        self.log_to_console("[종료] 검색이 종료되었습니다.")

    # ─────────────────────────────────
    def open_snippet_from_row(self, row: int, col: int):
        try:
            it = self.result_table.item(row, 0)
            if not it:
                return
            match = it.data(Qt.UserRole)
            if not isinstance(match, dict):
                return

            root = self.root_path_input.text().strip()
            file_path = match.get("path", "")
            line_no = int(match.get("line_no", 1))

            # context lines / encoding candidates / pattern은 현재 검색 상태 기준
            try:
                ctx = int((self.context_lines_input.text() or "10").strip())
                if ctx < 0:
                    ctx = 10
            except Exception:
                ctx = 10

            keyword = self.keyword_input.text().strip()
            pattern = utils.compile_pattern(
                keyword,
                regex=self.regex_chk.isChecked(),
                whole_word=self.whole_word_chk.isChecked(),
                ignore_case=self.case_insensitive_chk.isChecked(),
            )
            enc_s = (
                self.settings.get("general", {}).get("encoding_candidates") or ""
            ).strip()
            encoding_candidates = (
                utils.parse_csv_list(enc_s) or utils.DEFAULT_ENCODING_CANDIDATES
            )

            dlg = SnippetDialog(
                self,
                file_path=file_path,
                root_path=root,
                line_no=line_no,
                pattern=pattern,
                context_lines=ctx,
                encoding_candidates=encoding_candidates,
            )
            dlg.exec_()
        except Exception as e:
            self.log_to_console(f"발췌 팝업 오류: {e}")

    # ─────────────────────────────────
    def copy_selected(self) -> None:
        try:
            sel = self.result_table.selectedItems()
            if not sel:
                self.log_to_console("[안내] 선택된 행이 없습니다.")
                return

            # 행 단위로 정리
            rows = sorted({it.row() for it in sel})
            lines = []
            for r in rows:
                f = (
                    self.result_table.item(r, 0).text()
                    if self.result_table.item(r, 0)
                    else ""
                )
                ln = (
                    self.result_table.item(r, 1).text()
                    if self.result_table.item(r, 1)
                    else ""
                )
                pv = (
                    self.result_table.item(r, 2).text()
                    if self.result_table.item(r, 2)
                    else ""
                )
                ht = (
                    self.result_table.item(r, 3).text()
                    if self.result_table.item(r, 3)
                    else ""
                )
                lines.append(f"{f}\t{ln}\t{ht}\t{pv}")

            QApplication.clipboard().setText("\n".join(lines))
            self.log_to_console(f"[복사] {len(rows)}행을 클립보드에 복사했습니다.")
        except Exception as e:
            self.log_to_console(f"복사 오류: {e}")

    def export_csv(self) -> None:
        try:
            if not self._results:
                self.log_to_console("내보낼 결과가 없습니다.")
                return

            default_name = "file_radar_results.csv"
            file_name, _ = QFileDialog.getSaveFileName(
                self, "Export CSV", default_name, "CSV Files (*.csv);;All Files (*)"
            )
            if not file_name:
                return

            root = self.root_path_input.text().strip()
            n = utils.export_results_to_csv(self._results, file_name, root_path=root)
            if n > 0:
                self.log_to_console(
                    f"[내보내기] {n}건을 CSV로 저장했습니다 → {file_name}"
                )
            else:
                self.log_to_console("[내보내기] CSV 저장에 실패했습니다.")
        except Exception as e:
            self.log_to_console(f"CSV 내보내기 오류: {e}")

    # ─────────────────────────────────
    def save_preset(self) -> None:
        try:
            data = {
                "version": 1,
                "settings": self.settings,
                "ui": {
                    "root_path": self.root_path_input.text().strip(),
                    "include_exts": self.include_ext_input.text().strip(),
                    "exclude_dirs": self.exclude_dir_input.text().strip(),
                    "max_size_mb": self.max_size_input.text().strip(),
                    "keyword": self.keyword_input.text().strip(),
                    "case_insensitive": self.case_insensitive_chk.isChecked(),
                    "regex": self.regex_chk.isChecked(),
                    "whole_word": self.whole_word_chk.isChecked(),
                    "include_hidden": self.hidden_files_chk.isChecked(),
                    "context_lines": self.context_lines_input.text().strip(),
                },
            }

            default_name = "file_radar_preset.json"
            file_name, _ = QFileDialog.getSaveFileName(
                self,
                "설정 내보내기",
                default_name,
                "JSON Files (*.json);;All Files (*)",
            )
            if not file_name:
                return

            with open(file_name, "w", encoding="utf-8-sig") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            self.log_to_console(f"[내보내기] 설정을 저장했습니다: {file_name}")
        except Exception as e:
            self.log_to_console(f"설정 내보내기 오류: {e}")
            QMessageBox.warning(self, "설정 내보내기", f"오류가 발생했습니다.\n{e}")

    def load_preset(self) -> None:
        try:
            file_name, _ = QFileDialog.getOpenFileName(
                self, "설정 불러오기", "", "JSON Files (*.json);;All Files (*)"
            )
            if not file_name:
                return

            with open(file_name, "r", encoding="utf-8-sig") as f:
                data = json.load(f)

            if "settings" in data and isinstance(data["settings"], dict):
                self.settings = data["settings"]

            ui = data.get("ui", {})
            self.root_path_input.setText(ui.get("root_path", ""))
            self.include_ext_input.setText(ui.get("include_exts", ""))
            self.exclude_dir_input.setText(ui.get("exclude_dirs", ""))
            self.max_size_input.setText(ui.get("max_size_mb", ""))
            self.keyword_input.setText(ui.get("keyword", ""))

            self.case_insensitive_chk.setChecked(bool(ui.get("case_insensitive", True)))
            self.regex_chk.setChecked(bool(ui.get("regex", False)))
            self.whole_word_chk.setChecked(bool(ui.get("whole_word", False)))
            self.hidden_files_chk.setChecked(bool(ui.get("include_hidden", False)))
            self.context_lines_input.setText(ui.get("context_lines", ""))

            self._apply_defaults_to_ui()
            self.log_to_console(f"[불러오기] 설정을 적용했습니다: {file_name}")
        except Exception as e:
            self.log_to_console(f"설정 불러오기 오류: {e}")
            QMessageBox.warning(self, "설정 불러오기", f"오류가 발생했습니다.\n{e}")
