from PyQt5.QtWidgets import (
    QGridLayout,
    QVBoxLayout,
    QLabel,
    QTextEdit,
    QPushButton,
    QTableWidget,
    QHBoxLayout,
    QGroupBox,
    QToolButton,
    QLineEdit,
    QHeaderView,
    QCheckBox,
    QProgressBar,
    QWidget,
)
from PyQt5.QtCore import Qt


def init_ui(app_instance):
    layout = QVBoxLayout()

    # ─────────────────────────────────
    # Topbar
    topbar = QHBoxLayout()

    app_instance.preset_load_btn = QToolButton()
    app_instance.preset_load_btn.setText("설정 불러오기")
    if hasattr(app_instance, "load_preset"):
        app_instance.preset_load_btn.clicked.connect(app_instance.load_preset)
    topbar.addWidget(app_instance.preset_load_btn)

    app_instance.preset_save_btn = QToolButton()
    app_instance.preset_save_btn.setText("설정 내보내기")
    if hasattr(app_instance, "save_preset"):
        app_instance.preset_save_btn.clicked.connect(app_instance.save_preset)
    topbar.addWidget(app_instance.preset_save_btn)

    topbar.addStretch(1)

    app_instance.top_reset_btn = QToolButton()
    app_instance.top_reset_btn.setText("↺ 초기화")
    if hasattr(app_instance, "reset_ui"):
        app_instance.top_reset_btn.clicked.connect(app_instance.reset_ui)
    topbar.addWidget(app_instance.top_reset_btn)

    app_instance.settings_btn = QToolButton()
    app_instance.settings_btn.setText("⚙ 설정")
    if hasattr(app_instance, "open_settings"):
        app_instance.settings_btn.clicked.connect(app_instance.open_settings)
    topbar.addWidget(app_instance.settings_btn)

    layout.addLayout(topbar)
    # ─────────────────────────────────

    # ─────────────────────────────────
    # Header: Scope | Query (2 columns)
    header_col = QGridLayout()

    # Scope
    scope_box = QGroupBox("Scope")
    sv = QVBoxLayout()

    # Root path + browse
    root_row = QHBoxLayout()
    app_instance.root_path_input = QLineEdit()
    app_instance.root_path_input.setPlaceholderText(
        "예: D:\\workspace\\my-spring-project"
    )
    root_row.addWidget(app_instance.root_path_input, stretch=1)

    app_instance.root_browse_btn = QToolButton()
    app_instance.root_browse_btn.setText("Browse…")
    if hasattr(app_instance, "browse_root_path"):
        app_instance.root_browse_btn.clicked.connect(app_instance.browse_root_path)
    root_row.addWidget(app_instance.root_browse_btn)

    sv.addWidget(QLabel("Root Path"))
    sv.addLayout(root_row)

    app_instance.include_ext_input = QLineEdit()
    app_instance.include_ext_input.setPlaceholderText(
        "예: java, kt, xml, yml, yaml, properties, gradle, md, js, ts, tsx, py"
    )
    sv.addWidget(QLabel("Include Extensions (comma)"))
    sv.addWidget(app_instance.include_ext_input)

    app_instance.exclude_dir_input = QLineEdit()
    app_instance.exclude_dir_input.setPlaceholderText(
        "예: .git, target, build, node_modules, dist, .gradle, .idea, .vscode"
    )
    sv.addWidget(QLabel("Exclude Dirs (comma)"))
    sv.addWidget(app_instance.exclude_dir_input)

    app_instance.max_size_input = QLineEdit()
    app_instance.max_size_input.setPlaceholderText("예: 10  (MB)")
    sv.addWidget(QLabel("Max File Size (MB)"))
    sv.addWidget(app_instance.max_size_input)

    scope_box.setLayout(sv)
    header_col.addWidget(scope_box, 0, 0)

    # Query
    query_box = QGroupBox("Query")
    qv = QVBoxLayout()

    app_instance.keyword_input = QLineEdit()
    app_instance.keyword_input.setPlaceholderText("예: Slf4j")
    qv.addWidget(QLabel("Search Keyword"))
    qv.addWidget(app_instance.keyword_input)

    opts = QHBoxLayout()
    app_instance.case_insensitive_chk = QCheckBox("대/소문자 무시")
    app_instance.case_insensitive_chk.setChecked(True)
    opts.addWidget(app_instance.case_insensitive_chk)

    app_instance.regex_chk = QCheckBox("Regex")
    opts.addWidget(app_instance.regex_chk)

    app_instance.whole_word_chk = QCheckBox("단어 단위")
    opts.addWidget(app_instance.whole_word_chk)

    app_instance.hidden_files_chk = QCheckBox("숨김 포함(.으로 시작)")
    opts.addWidget(app_instance.hidden_files_chk)

    opts.addStretch(1)
    qv.addLayout(opts)

    ctx_row = QHBoxLayout()
    app_instance.context_lines_input = QLineEdit()
    app_instance.context_lines_input.setPlaceholderText("예: 10")
    ctx_row.addWidget(QLabel("Context Lines"))
    ctx_row.addWidget(app_instance.context_lines_input, stretch=1)
    qv.addLayout(ctx_row)

    btn_row = QHBoxLayout()
    app_instance.search_btn = QPushButton("Search")
    app_instance.search_btn.setDefault(True)
    if hasattr(app_instance, "start_search"):
        app_instance.search_btn.clicked.connect(app_instance.start_search)
    btn_row.addWidget(app_instance.search_btn)

    app_instance.stop_btn = QPushButton("Stop")
    app_instance.stop_btn.setEnabled(False)
    if hasattr(app_instance, "stop_search"):
        app_instance.stop_btn.clicked.connect(app_instance.stop_search)
    btn_row.addWidget(app_instance.stop_btn)

    btn_row.addStretch(1)
    qv.addLayout(btn_row)

    query_box.setLayout(qv)
    header_col.addWidget(query_box, 0, 1)

    header_col.setColumnStretch(0, 6)
    header_col.setColumnStretch(1, 4)

    layout.addLayout(header_col)
    # ─────────────────────────────────

    # ─────────────────────────────────
    # Status + Progress
    status_row = QHBoxLayout()
    app_instance.status_label = QLabel("Ready")
    status_row.addWidget(app_instance.status_label, stretch=1)

    app_instance.progress_bar = QProgressBar()
    app_instance.progress_bar.setTextVisible(False)
    app_instance.progress_bar.setFixedHeight(14)
    app_instance.progress_bar.setRange(0, 1)  # idle
    status_row.addWidget(app_instance.progress_bar)

    layout.addLayout(status_row)

    # Console Output
    app_instance.console_output = QTextEdit()
    app_instance.console_output.setReadOnly(True)
    app_instance.console_output.setMaximumHeight(130)
    layout.addWidget(QLabel("Console Output:"))
    layout.addWidget(app_instance.console_output)
    # ─────────────────────────────────

    # ─────────────────────────────────
    # Results table
    app_instance.result_table = QTableWidget()
    app_instance.result_table.setMinimumHeight(260)
    app_instance.result_table.setColumnCount(4)
    app_instance.result_table.setHorizontalHeaderLabels(
        ["File", "Line", "Preview", "Hits"]
    )

    h = app_instance.result_table.horizontalHeader()
    h.setStretchLastSection(True)
    h.setSectionResizeMode(0, QHeaderView.Stretch)
    h.setSectionResizeMode(1, QHeaderView.ResizeToContents)
    h.setSectionResizeMode(2, QHeaderView.Stretch)
    h.setSectionResizeMode(3, QHeaderView.ResizeToContents)

    layout.addWidget(QLabel("Results:"))
    layout.addWidget(app_instance.result_table)
    # ─────────────────────────────────

    # ─────────────────────────────────
    # Export bar
    export_row = QHBoxLayout()
    export_row.addStretch(1)

    app_instance.copy_selected_btn = QPushButton("Copy Selected")
    if hasattr(app_instance, "copy_selected"):
        app_instance.copy_selected_btn.clicked.connect(app_instance.copy_selected)
    export_row.addWidget(app_instance.copy_selected_btn)

    app_instance.export_csv_btn = QPushButton("Export CSV")
    if hasattr(app_instance, "export_csv"):
        app_instance.export_csv_btn.clicked.connect(app_instance.export_csv)
    export_row.addWidget(app_instance.export_csv_btn)

    layout.addLayout(export_row)
    # ─────────────────────────────────

    app_instance.setLayout(layout)
    app_instance.setWindowTitle("FileRadar")

    adjust_window_size(app_instance)
    center(app_instance)


def adjust_window_size(app_instance):
    screen_geometry = app_instance.screen().availableGeometry()
    screen_width = screen_geometry.width()
    screen_height = screen_geometry.height()

    width_ratio = 0.62
    height_ratio = 0.70

    window_width = int(screen_width * width_ratio)
    window_height = int(screen_height * height_ratio)

    min_width = 980
    min_height = 720

    window_width = max(window_width, min_width)
    window_height = max(window_height, min_height)

    app_instance.resize(window_width, window_height)


def center(app_instance):
    qr = app_instance.frameGeometry()
    cp = app_instance.screen().availableGeometry().center()
    qr.moveCenter(cp)
    app_instance.move(qr.topLeft())


def log_to_console(app_instance, message: str):
    app_instance.console_output.append(message)
