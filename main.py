"""
DevIntel — Professional GUI Dashboard
PyQt6-powered developer intelligence platform.
Architecture: MainWindow → TabWidget → (Profile, Analytics, Repos, Compare, Leaderboard, Report)
All data flows through: search → worker thread → update_ui()
"""

import sys
import os
import threading
from typing import Optional

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTabWidget, QScrollArea,
    QFrame, QGridLayout, QTextEdit, QProgressBar, QSplitter,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog,
    QDialog, QDialogButtonBox, QComboBox, QMessageBox, QSizePolicy,
    QListWidget, QListWidgetItem, QGroupBox,
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QSize, QTimer, QPropertyAnimation,
    QEasingCurve, QByteArray,
)
from PyQt6.QtGui import (
    QFont, QPixmap, QColor, QPalette, QIcon, QTextCharFormat,
    QPainter, QLinearGradient, QBrush, QAction,
)

from github_api import fetch_profile, fetch_events, fetch_repositories, fetch_avatar_bytes, GitHubAPIError
from analytics import run_full_analytics, compare_developers, build_leaderboard, classify_developer
from charts import (
    chart_event_distribution, chart_language_distribution,
    chart_activity_timeline, chart_contribution_heatmap,
    chart_developer_radar, chart_comparison, chart_hourly_activity,
)
from reports import generate_text_report, save_text_report, generate_pdf_report


# ─── Color Palette ─────────────────────────────────────────────────────────────
C = {
    "bg":       "#0D1117",
    "panel":    "#161B22",
    "card":     "#21262D",
    "border":   "#30363D",
    "accent":   "#00E5FF",
    "accent2":  "#FF6B6B",
    "accent3":  "#69FF47",
    "gold":     "#FFD700",
    "text":     "#E6EDF3",
    "muted":    "#8B949E",
    "hover":    "#1C2128",
    "purple":   "#C77DFF",
}

STYLE_MAIN = f"""
QMainWindow, QWidget {{
    background-color: {C['bg']};
    color: {C['text']};
    font-family: 'Segoe UI', 'SF Pro Display', 'Ubuntu', sans-serif;
}}
QTabWidget::pane {{
    border: 1px solid {C['border']};
    background: {C['panel']};
    border-radius: 8px;
}}
QTabBar::tab {{
    background: {C['card']};
    color: {C['muted']};
    padding: 10px 20px;
    border-radius: 6px 6px 0 0;
    margin-right: 2px;
    font-size: 12px;
    font-weight: 600;
}}
QTabBar::tab:selected {{
    background: {C['panel']};
    color: {C['accent']};
    border-bottom: 2px solid {C['accent']};
}}
QTabBar::tab:hover {{
    background: {C['hover']};
    color: {C['text']};
}}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{
    background: {C['card']};
    width: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background: {C['border']};
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: {C['muted']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QLineEdit {{
    background: {C['card']};
    border: 1px solid {C['border']};
    border-radius: 8px;
    padding: 10px 14px;
    color: {C['text']};
    font-size: 14px;
}}
QLineEdit:focus {{
    border: 1px solid {C['accent']};
}}
QTextEdit {{
    background: {C['card']};
    border: 1px solid {C['border']};
    border-radius: 8px;
    color: {C['text']};
    font-family: 'JetBrains Mono', 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    padding: 10px;
}}
QTableWidget {{
    background: {C['panel']};
    border: 1px solid {C['border']};
    border-radius: 8px;
    gridline-color: {C['card']};
    color: {C['text']};
}}
QTableWidget::item {{ padding: 6px 10px; }}
QTableWidget::item:selected {{ background: {C['hover']}; color: {C['accent']}; }}
QHeaderView::section {{
    background: {C['card']};
    color: {C['muted']};
    padding: 8px 10px;
    border: none;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
}}
QProgressBar {{
    background: {C['card']};
    border: none;
    border-radius: 4px;
    height: 6px;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {C['accent']}, stop:1 {C['accent3']});
    border-radius: 4px;
}}
QGroupBox {{
    border: 1px solid {C['border']};
    border-radius: 8px;
    margin-top: 12px;
    padding: 10px;
    color: {C['muted']};
    font-size: 11px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: {C['accent']};
}}
QListWidget {{
    background: {C['card']};
    border: 1px solid {C['border']};
    border-radius: 8px;
    color: {C['text']};
}}
QListWidget::item {{ padding: 8px 12px; border-radius: 4px; }}
QListWidget::item:hover {{ background: {C['hover']}; }}
QListWidget::item:selected {{ background: {C['hover']}; color: {C['accent']}; }}
"""


def btn(text, color=None, size="md"):
    """Factory: create styled QPushButton."""
    b = QPushButton(text)
    accent = color or C["accent"]
    sizes = {"sm": "9px 14px", "md": "10px 20px", "lg": "12px 28px"}
    pad = sizes.get(size, sizes["md"])
    b.setStyleSheet(f"""
        QPushButton {{
            background: transparent;
            border: 1px solid {accent};
            border-radius: 7px;
            color: {accent};
            padding: {pad};
            font-weight: 600;
            font-size: 12px;
        }}
        QPushButton:hover {{
            background: {accent}22;
        }}
        QPushButton:pressed {{
            background: {accent}44;
        }}
        QPushButton:disabled {{
            border-color: {C['border']};
            color: {C['muted']};
        }}
    """)
    return b


def card(parent=None):
    """Factory: create styled card QFrame."""
    f = QFrame(parent)
    f.setStyleSheet(f"""
        QFrame {{
            background: {C['panel']};
            border: 1px solid {C['border']};
            border-radius: 10px;
        }}
    """)
    return f


def label(text, size=12, color=None, bold=False, parent=None):
    """Factory: create styled QLabel."""
    l = QLabel(text, parent)
    c = color or C["text"]
    weight = "bold" if bold else "normal"
    l.setStyleSheet(f"color: {c}; font-size: {size}px; font-weight: {weight}; background: transparent; border: none;")
    return l


def stat_card(title, value, subtitle="", color=None):
    """Create a metric stat card widget."""
    c_accent = color or C["accent"]
    f = card()
    f.setFixedHeight(100)
    lay = QVBoxLayout(f)
    lay.setContentsMargins(16, 14, 16, 14)
    lay.setSpacing(3)
    t = label(title.upper(), 9, C["muted"])
    v = label(str(value), 26, c_accent, bold=True)
    s = label(subtitle, 10, C["muted"])
    lay.addWidget(t)
    lay.addWidget(v)
    lay.addWidget(s)
    return f


def image_label_from_bytes(data: bytes, size=70) -> QLabel:
    """Create circular avatar QLabel from bytes."""
    lbl = QLabel()
    lbl.setFixedSize(size, size)
    lbl.setStyleSheet(f"border-radius: {size//2}px; background: {C['card']}; border: 2px solid {C['accent']};")
    if data:
        pix = QPixmap()
        pix.loadFromData(data)
        pix = pix.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                         Qt.TransformationMode.SmoothTransformation)
        lbl.setPixmap(pix)
    else:
        lbl.setText("?")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return lbl


def chart_label_from_bytes(png_bytes: bytes) -> QLabel:
    """Render PNG bytes into a QLabel image widget."""
    lbl = QLabel()
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    if png_bytes:
        pix = QPixmap()
        pix.loadFromData(png_bytes)
        lbl.setPixmap(pix)
    lbl.setStyleSheet("background: transparent; border: none;")
    return lbl


# ─── Worker Thread ─────────────────────────────────────────────────────────────

class FetchWorker(QThread):
    """Background thread: fetch GitHub data and emit results."""
    result_ready = pyqtSignal(dict, dict, list, list, bytes)  # profile, analytics, repos, events, avatar
    error_raised = pyqtSignal(str)
    progress = pyqtSignal(int, str)

    def __init__(self, username: str, token: Optional[str] = None):
        super().__init__()
        self.username = username.strip()
        self.token = token

    def run(self):
        try:
            self.progress.emit(10, "Fetching profile…")
            profile = fetch_profile(self.username, self.token)

            self.progress.emit(25, "Fetching activity events…")
            events = fetch_events(self.username, self.token, pages=3)

            self.progress.emit(55, "Fetching repositories…")
            repos = fetch_repositories(self.username, self.token)

            self.progress.emit(75, "Running analytics engine…")
            analytics = run_full_analytics(profile, events, repos)

            self.progress.emit(90, "Downloading avatar…")
            avatar = fetch_avatar_bytes(profile.get("avatar_url", ""))

            self.progress.emit(100, "Done!")
            self.result_ready.emit(profile, analytics, repos, events, avatar or b"")

        except GitHubAPIError as e:
            self.error_raised.emit(str(e))
        except Exception as e:
            self.error_raised.emit(f"Unexpected error: {e}")


# ─── Profile Tab ───────────────────────────────────────────────────────────────

class ProfileTab(QWidget):
    def __init__(self):
        super().__init__()
        self.layout_main = QVBoxLayout(self)
        self.layout_main.setContentsMargins(20, 20, 20, 20)
        self.layout_main.setSpacing(16)

        self._placeholder = label("Search a GitHub username above to begin.", 14, C["muted"])
        self._placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout_main.addWidget(self._placeholder)

    def update(self, profile: dict, analytics: dict, avatar_bytes: bytes):
        # clear
        while self.layout_main.count():
            item = self.layout_main.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        tier = analytics.get("tier", "")
        tier_color = analytics.get("tier_color", C["accent"])

        # ── Hero card ──────────────────────────────────────────────────────────
        hero = card()
        hero_lay = QHBoxLayout(hero)
        hero_lay.setContentsMargins(24, 20, 24, 20)
        hero_lay.setSpacing(20)

        avatar = image_label_from_bytes(avatar_bytes, 80)
        hero_lay.addWidget(avatar)

        info_lay = QVBoxLayout()
        info_lay.setSpacing(4)
        name_lbl = label(profile.get("name") or profile.get("login", ""), 20, C["text"], bold=True)
        user_lbl = label(f"@{profile.get('login', '')}", 13, C["muted"])
        bio_lbl  = label(profile.get("bio", ""), 12, C["muted"])
        bio_lbl.setWordWrap(True)
        tier_lbl = label(tier, 12, tier_color, bold=True)
        info_lay.addWidget(name_lbl)
        info_lay.addWidget(user_lbl)
        if profile.get("bio"):
            info_lay.addWidget(bio_lbl)
        info_lay.addWidget(tier_lbl)
        hero_lay.addLayout(info_lay)
        hero_lay.addStretch()

        meta_lay = QVBoxLayout()
        meta_lay.setSpacing(4)
        for icon, val, key in [
            ("📍", profile.get("location") or "N/A", "Location"),
            ("🏢", profile.get("company") or "N/A", "Company"),
            ("🔗", profile.get("blog") or "N/A", "Website"),
            ("📅", profile.get("created_at", "")[:10], "Joined"),
        ]:
            row = QHBoxLayout()
            row.addWidget(label(icon, 12))
            row.addWidget(label(val, 11, C["muted"]))
            row.addStretch()
            meta_lay.addLayout(row)
        hero_lay.addLayout(meta_lay)
        self.layout_main.addWidget(hero)

        # ── Stats row ──────────────────────────────────────────────────────────
        stats_lay = QGridLayout()
        stats_lay.setSpacing(12)
        metrics = [
            ("Productivity", f"{analytics.get('productivity_score', 0):.0f}", "weighted score", C["accent"]),
            ("Collaboration", f"{analytics.get('collaboration_score', 0):.0f}", "interaction score", C["accent3"]),
            ("Followers", f"{profile.get('followers', 0):,}", "GitHub followers", C["gold"]),
            ("Repositories", f"{profile.get('public_repos', 0):,}", "public repos", C["purple"]),
            ("Stars ⭐", f"{analytics.get('repo_stats', {}).get('total_stars', 0):,}", "total earned", C["gold"]),
            ("Streak", f"{analytics.get('streak', 0)}d", "contribution days", C["accent2"]),
            ("Events", f"{analytics.get('total_events', 0):,}", "recent activity", C["accent"]),
            ("Languages", str(len(analytics.get("languages", {}))), "used in repos", C["purple"]),
        ]
        for i, (t, v, s, c) in enumerate(metrics):
            stats_lay.addWidget(stat_card(t, v, s, c), i // 4, i % 4)
        self.layout_main.addLayout(stats_lay)

        # ── Radar chart ────────────────────────────────────────────────────────
        radar_bytes = chart_developer_radar(analytics, profile.get("login", ""))
        radar_group = QGroupBox("Skill Radar")
        radar_lay = QVBoxLayout(radar_group)
        radar_lay.addWidget(chart_label_from_bytes(radar_bytes))
        self.layout_main.addWidget(radar_group)

        # ── Insights ───────────────────────────────────────────────────────────
        ins_group = QGroupBox("AI-Generated Insights")
        ins_lay = QVBoxLayout(ins_group)
        for insight in analytics.get("insights", []):
            row = QHBoxLayout()
            row.addWidget(label("→", 11, C["accent"]))
            ins_lbl = label(insight, 11, C["text"])
            ins_lbl.setWordWrap(True)
            row.addWidget(ins_lbl)
            ins_lay.addLayout(row)
        self.layout_main.addWidget(ins_group)
        self.layout_main.addStretch()


# ─── Analytics Tab ─────────────────────────────────────────────────────────────

class AnalyticsTab(QWidget):
    def __init__(self):
        super().__init__()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        inner = QWidget()
        self._lay = QVBoxLayout(inner)
        self._lay.setContentsMargins(20, 20, 20, 20)
        self._lay.setSpacing(16)
        placeholder = label("Analytics will appear after fetching a developer.", 13, C["muted"])
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lay.addWidget(placeholder)
        scroll.setWidget(inner)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self._inner = inner

    def _clear(self):
        while self._lay.count():
            item = self._lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def update(self, profile: dict, analytics: dict):
        self._clear()
        uname = profile.get("login", "")

        # Charts in groups
        for title, png_bytes in [
            ("Event Type Distribution", chart_event_distribution(analytics.get("event_breakdown", {}), uname)),
            ("Activity Timeline", chart_activity_timeline(analytics.get("daily_activity", {}), uname)),
            ("Hourly Work Pattern", chart_hourly_activity(analytics.get("hourly_activity", {}), uname)),
        ]:
            grp = QGroupBox(title)
            grp_lay = QVBoxLayout(grp)
            grp_lay.addWidget(chart_label_from_bytes(png_bytes))
            self._lay.addWidget(grp)

        # Contribution heatmap
        heatmap = chart_contribution_heatmap(analytics.get("daily_activity", {}), uname)
        grp = QGroupBox("Contribution Heatmap (Past Year)")
        grp_lay = QVBoxLayout(grp)
        grp_lay.addWidget(chart_label_from_bytes(heatmap))
        self._lay.addWidget(grp)

        # Activity feed
        feed_grp = QGroupBox("Recent Activity Feed")
        feed_lay = QVBoxLayout(feed_grp)
        feed_list = QListWidget()
        for ev in analytics.get("formatted_events", [])[:40]:
            item = QListWidgetItem(ev)
            item.setForeground(QColor(C["text"]))
            feed_list.addItem(item)
        feed_list.setFixedHeight(300)
        feed_lay.addWidget(feed_list)
        self._lay.addWidget(feed_grp)
        self._lay.addStretch()


# ─── Repositories Tab ──────────────────────────────────────────────────────────

class ReposTab(QWidget):
    def __init__(self):
        super().__init__()
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(20, 20, 20, 20)
        self._lay.setSpacing(12)

        # Language chart placeholder
        self._lang_holder = QFrame()
        self._lang_holder.setFixedHeight(320)
        self._lang_lay = QVBoxLayout(self._lang_holder)
        self._lay.addWidget(self._lang_holder)

        # Table
        self._table = QTableWidget()
        self._table.setColumnCount(7)
        self._table.setHorizontalHeaderLabels(["Repository", "Language", "⭐ Stars", "🍴 Forks", "🐛 Issues", "Size (KB)", "Updated"])
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setAlternatingRowColors(True)
        self._table.setStyleSheet(self._table.styleSheet() + f"alternate-background-color: {C['hover']};")
        self._lay.addWidget(self._table)

    def update(self, profile: dict, analytics: dict, repos: list):
        # Language chart
        while self._lang_lay.count():
            item = self._lang_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        lang_grp = QGroupBox("Language Distribution")
        lang_lay = QVBoxLayout(lang_grp)
        png = chart_language_distribution(analytics.get("languages", {}), profile.get("login", ""))
        lang_lay.addWidget(chart_label_from_bytes(png))
        self._lang_lay.addWidget(lang_grp)

        # Repo table
        owned = [r for r in repos if not r.get("fork")]
        owned.sort(key=lambda r: r.get("stargazers_count", 0), reverse=True)
        self._table.setRowCount(len(owned))
        for i, r in enumerate(owned):
            self._table.setItem(i, 0, QTableWidgetItem(r.get("name", "")))
            lang_item = QTableWidgetItem(r.get("language", "Unknown"))
            lang_item.setForeground(QColor(C["accent"]))
            self._table.setItem(i, 1, lang_item)
            self._table.setItem(i, 2, QTableWidgetItem(str(r.get("stargazers_count", 0))))
            self._table.setItem(i, 3, QTableWidgetItem(str(r.get("forks_count", 0))))
            self._table.setItem(i, 4, QTableWidgetItem(str(r.get("open_issues_count", 0))))
            self._table.setItem(i, 5, QTableWidgetItem(str(r.get("size", 0))))
            self._table.setItem(i, 6, QTableWidgetItem(r.get("updated_at", "")[:10]))


# ─── Compare Tab ───────────────────────────────────────────────────────────────

class CompareTab(QWidget):
    def __init__(self):
        super().__init__()
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(20, 20, 20, 20)
        self._lay.setSpacing(14)

        title = label("Developer Comparison", 16, C["accent"], bold=True)
        self._lay.addWidget(title)

        input_row = QHBoxLayout()
        self._ua_input = QLineEdit()
        self._ua_input.setPlaceholderText("Username A…")
        self._ub_input = QLineEdit()
        self._ub_input.setPlaceholderText("Username B…")
        self._cmp_btn = btn("⚡ Compare", C["accent"], "md")
        self._cmp_btn.clicked.connect(self._run_compare)
        input_row.addWidget(self._ua_input)
        input_row.addWidget(self._ub_input)
        input_row.addWidget(self._cmp_btn)
        self._lay.addLayout(input_row)

        self._progress = QProgressBar()
        self._progress.setVisible(False)
        self._progress.setFixedHeight(6)
        self._lay.addWidget(self._progress)

        self._status = label("", 11, C["muted"])
        self._lay.addWidget(self._status)

        self._result_area = QWidget()
        self._result_lay = QVBoxLayout(self._result_area)
        self._result_lay.setContentsMargins(0, 0, 0, 0)
        self._lay.addWidget(self._result_area)
        self._lay.addStretch()

        self._workers = []

    def _run_compare(self):
        ua = self._ua_input.text().strip()
        ub = self._ub_input.text().strip()
        if not ua or not ub:
            self._status.setText("Please enter both usernames.")
            return

        self._cmp_btn.setEnabled(False)
        self._progress.setVisible(True)
        self._progress.setValue(10)
        self._status.setText("Fetching data for both developers…")

        self._data = {}

        def fetch_one(username, key):
            try:
                profile = fetch_profile(username)
                events = fetch_events(username, pages=2)
                repos = fetch_repositories(username)
                analytics = run_full_analytics(profile, events, repos)
                self._data[key] = (profile, analytics)
            except Exception as e:
                self._data[key] = None

        t1 = threading.Thread(target=fetch_one, args=(ua, "a"), daemon=True)
        t2 = threading.Thread(target=fetch_one, args=(ub, "b"), daemon=True)
        t1.start(); t2.start()

        def wait_and_update():
            t1.join(); t2.join()
            QTimer.singleShot(0, self._show_comparison)

        threading.Thread(target=wait_and_update, daemon=True).start()

    def _show_comparison(self):
        self._progress.setValue(100)
        self._cmp_btn.setEnabled(True)

        while self._result_lay.count():
            item = self._result_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        da = self._data.get("a")
        db = self._data.get("b")
        if not da or not db:
            self._status.setText("Failed to fetch one or both developers.")
            self._progress.setVisible(False)
            return

        pa, aa = da
        pb, ab = db
        comparison = compare_developers(pa, aa, pb, ab)
        chart_png = chart_comparison(comparison, pa.get("login", "A"), pb.get("login", "B"))

        grp = QGroupBox("Head-to-Head")
        grp_lay = QVBoxLayout(grp)

        # header row
        header = QHBoxLayout()
        header.addWidget(label(f"@{pa.get('login','A')}", 14, C["accent"], bold=True))
        header.addStretch()
        header.addWidget(label("VS", 13, C["muted"], bold=True))
        header.addStretch()
        header.addWidget(label(f"@{pb.get('login','B')}", 14, C["accent2"], bold=True))
        grp_lay.addLayout(header)

        # Metrics table
        tbl = QTableWidget(len(comparison), 3)
        tbl.setHorizontalHeaderLabels([pa.get("login","A"), "Metric", pb.get("login","B")])
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        for i, (metric, vals) in enumerate(comparison.items()):
            va, vb = vals["a"], vals["b"]
            winner_a = va > vb
            tbl.setItem(i, 0, QTableWidgetItem(f"{va:,.0f}"))
            tbl.setItem(i, 1, QTableWidgetItem(metric.replace("_", " ").title()))
            tbl.setItem(i, 2, QTableWidgetItem(f"{vb:,.0f}"))
            tbl.item(i, 0).setForeground(QColor(C["accent"] if winner_a else C["muted"]))
            tbl.item(i, 2).setForeground(QColor(C["accent2"] if not winner_a else C["muted"]))
        tbl.setFixedHeight(240)
        grp_lay.addWidget(tbl)
        grp_lay.addWidget(chart_label_from_bytes(chart_png))
        self._result_lay.addWidget(grp)

        self._status.setText("Comparison complete.")
        self._progress.setVisible(False)


# ─── Leaderboard Tab ──────────────────────────────────────────────────────────

class LeaderboardTab(QWidget):
    def __init__(self):
        super().__init__()
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(20, 20, 20, 20)
        self._lay.setSpacing(12)

        self._lay.addWidget(label("Developer Leaderboard", 16, C["accent"], bold=True))
        desc = label("Add GitHub usernames to rank them by productivity score.", 11, C["muted"])
        desc.setWordWrap(True)
        self._lay.addWidget(desc)

        add_row = QHBoxLayout()
        self._add_input = QLineEdit()
        self._add_input.setPlaceholderText("Add username…")
        self._add_input.returnPressed.connect(self._add_user)
        add_btn = btn("➕ Add", C["accent3"])
        add_btn.clicked.connect(self._add_user)
        run_btn = btn("🏆 Run Leaderboard", C["gold"])
        run_btn.clicked.connect(self._run_leaderboard)
        add_row.addWidget(self._add_input)
        add_row.addWidget(add_btn)
        add_row.addWidget(run_btn)
        self._lay.addLayout(add_row)

        self._queue_list = QListWidget()
        self._queue_list.setFixedHeight(100)
        self._lay.addWidget(self._queue_list)

        self._progress = QProgressBar()
        self._progress.setVisible(False)
        self._progress.setFixedHeight(6)
        self._lay.addWidget(self._progress)

        self._table = QTableWidget()
        self._table.setColumnCount(7)
        self._table.setHorizontalHeaderLabels(["Rank", "Username", "Tier", "Productivity", "Collaboration", "Stars", "Repos"])
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._lay.addWidget(self._table)

        self._usernames = []

    def _add_user(self):
        u = self._add_input.text().strip()
        if u and u not in self._usernames:
            self._usernames.append(u)
            self._queue_list.addItem(f"  @{u}")
            self._add_input.clear()

    def _run_leaderboard(self):
        if not self._usernames:
            return
        self._progress.setVisible(True)
        self._progress.setValue(5)

        def worker():
            results = []
            for i, u in enumerate(self._usernames):
                try:
                    p = fetch_profile(u)
                    ev = fetch_events(u, pages=2)
                    rp = fetch_repositories(u)
                    an = run_full_analytics(p, ev, rp)
                    results.append({
                        "username": u,
                        "score": an.get("productivity_score", 0),
                        "tier": an.get("tier", ""),
                        "collaboration": an.get("collaboration_score", 0),
                        "stars": an.get("repo_stats", {}).get("total_stars", 0),
                        "repos": p.get("public_repos", 0),
                    })
                except Exception:
                    pass
                QTimer.singleShot(0, lambda v=int((i + 1) / len(self._usernames) * 100): self._progress.setValue(v))

            ranked = build_leaderboard(results)
            QTimer.singleShot(0, lambda: self._populate_table(ranked))

        threading.Thread(target=worker, daemon=True).start()

    def _populate_table(self, ranked: list):
        medals = ["🥇", "🥈", "🥉"]
        self._table.setRowCount(len(ranked))
        for i, dev in enumerate(ranked):
            rank_item = QTableWidgetItem(medals[i] if i < 3 else str(i + 1))
            rank_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._table.setItem(i, 0, rank_item)
            self._table.setItem(i, 1, QTableWidgetItem(f"@{dev['username']}"))
            tier_item = QTableWidgetItem(dev.get("tier", ""))
            self._table.setItem(i, 2, tier_item)
            self._table.setItem(i, 3, QTableWidgetItem(f"{dev['score']:.0f}"))
            self._table.setItem(i, 4, QTableWidgetItem(f"{dev['collaboration']:.0f}"))
            self._table.setItem(i, 5, QTableWidgetItem(f"{dev['stars']:,}"))
            self._table.setItem(i, 6, QTableWidgetItem(str(dev["repos"])))
            if i == 0:
                for c in range(7):
                    item = self._table.item(i, c)
                    if item:
                        item.setForeground(QColor(C["gold"]))

        self._progress.setVisible(False)


# ─── Report Tab ────────────────────────────────────────────────────────────────

class ReportTab(QWidget):
    def __init__(self):
        super().__init__()
        self._profile = None
        self._analytics = None
        self._repos = None
        self._charts = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(12)

        lay.addWidget(label("Intelligence Report", 16, C["accent"], bold=True))

        btn_row = QHBoxLayout()
        self._gen_btn = btn("📄 Generate Report", C["accent"])
        self._gen_btn.clicked.connect(self._generate)
        self._save_txt_btn = btn("💾 Save TXT", C["accent3"])
        self._save_txt_btn.clicked.connect(self._save_txt)
        self._save_pdf_btn = btn("📑 Export PDF", C["accent2"])
        self._save_pdf_btn.clicked.connect(self._save_pdf)
        self._save_txt_btn.setEnabled(False)
        self._save_pdf_btn.setEnabled(False)
        btn_row.addWidget(self._gen_btn)
        btn_row.addWidget(self._save_txt_btn)
        btn_row.addWidget(self._save_pdf_btn)
        btn_row.addStretch()
        lay.addLayout(btn_row)

        self._text_area = QTextEdit()
        self._text_area.setReadOnly(True)
        lay.addWidget(self._text_area)

        self._report_text = ""

    def set_data(self, profile, analytics, repos, charts):
        self._profile = profile
        self._analytics = analytics
        self._repos = repos
        self._charts = charts

    def _generate(self):
        if not self._profile:
            self._text_area.setPlainText("No data loaded. Search a username first.")
            return
        self._report_text = generate_text_report(self._profile, self._analytics)
        self._text_area.setPlainText(self._report_text)
        self._save_txt_btn.setEnabled(True)
        self._save_pdf_btn.setEnabled(True)

    def _save_txt(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Report", f"devintel_{self._profile.get('login','')}.txt", "Text Files (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._report_text)
            QMessageBox.information(self, "Saved", f"Report saved to:\n{path}")

    def _save_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export PDF", f"devintel_{self._profile.get('login','')}.pdf", "PDF Files (*.pdf)")
        if path:
            try:
                outdir = os.path.dirname(path) or "."
                actual = generate_pdf_report(self._profile, self._analytics, self._charts, outdir)
                import shutil; shutil.move(actual, path)
                QMessageBox.information(self, "Exported", f"PDF exported to:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "PDF Error", str(e))


# ─── Main Window ───────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DevIntel — Developer Intelligence Platform")
        self.resize(1280, 860)
        self.setMinimumSize(900, 650)

        self._current_profile = None
        self._current_analytics = None
        self._current_repos = None
        self._current_events = None
        self._worker = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Top bar ────────────────────────────────────────────────────────────
        topbar = QFrame()
        topbar.setFixedHeight(72)
        topbar.setStyleSheet(f"background: {C['panel']}; border-bottom: 1px solid {C['border']};")
        tbar_lay = QHBoxLayout(topbar)
        tbar_lay.setContentsMargins(24, 0, 24, 0)
        tbar_lay.setSpacing(14)

        logo = label("⬡ DevIntel", 18, C["accent"], bold=True)
        sub = label("Developer Intelligence Platform", 10, C["muted"])
        logo_col = QVBoxLayout()
        logo_col.setSpacing(1)
        logo_col.addWidget(logo)
        logo_col.addWidget(sub)
        tbar_lay.addLayout(logo_col)
        tbar_lay.addSpacing(30)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("🔍  Search GitHub username…")
        self._search_input.setFixedWidth(340)
        self._search_input.returnPressed.connect(self._do_search)
        tbar_lay.addWidget(self._search_input)

        self._token_input = QLineEdit()
        self._token_input.setPlaceholderText("GitHub token (optional)…")
        self._token_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._token_input.setFixedWidth(220)
        tbar_lay.addWidget(self._token_input)

        self._search_btn = btn("Search", C["accent"], "lg")
        self._search_btn.setFixedWidth(100)
        self._search_btn.clicked.connect(self._do_search)
        tbar_lay.addWidget(self._search_btn)

        tbar_lay.addStretch()

        self._status_lbl = label("Ready", 11, C["muted"])
        tbar_lay.addWidget(self._status_lbl)
        root.addWidget(topbar)

        # ── Progress bar ───────────────────────────────────────────────────────
        self._progress = QProgressBar()
        self._progress.setFixedHeight(3)
        self._progress.setTextVisible(False)
        self._progress.setVisible(False)
        root.addWidget(self._progress)

        # ── Tab area ───────────────────────────────────────────────────────────
        content = QWidget()
        content.setStyleSheet(f"background: {C['bg']};")
        content_lay = QVBoxLayout(content)
        content_lay.setContentsMargins(16, 12, 16, 12)

        self._tabs = QTabWidget()
        self._tabs.setDocumentMode(True)

        self._tab_profile = ProfileTab()
        self._tab_analytics = AnalyticsTab()
        self._tab_repos = ReposTab()
        self._tab_compare = CompareTab()
        self._tab_leaderboard = LeaderboardTab()
        self._tab_report = ReportTab()

        scroll_wrap = lambda w: (lambda: (s := QScrollArea(), s.setWidgetResizable(True),
                                          s.setWidget(w), s.setStyleSheet("border:none; background:transparent;"), s)[-1])()

        self._tabs.addTab(self._tab_profile,     "👤  Profile")
        self._tabs.addTab(self._tab_analytics,   "📊  Analytics")
        self._tabs.addTab(self._tab_repos,       "📦  Repositories")
        self._tabs.addTab(self._tab_compare,     "⚡  Compare")
        self._tabs.addTab(self._tab_leaderboard, "🏆  Leaderboard")
        self._tabs.addTab(self._tab_report,      "📑  Report")

        content_lay.addWidget(self._tabs)
        root.addWidget(content)

    # ── Search / Worker flow ───────────────────────────────────────────────────

    def _do_search(self):
        username = self._search_input.text().strip()
        if not username:
            return
        token = self._token_input.text().strip() or None

        self._search_btn.setEnabled(False)
        self._progress.setVisible(True)
        self._progress.setValue(0)
        self._status_lbl.setText(f"Fetching @{username}…")
        self._status_lbl.setStyleSheet(f"color: {C['accent']};")

        self._worker = FetchWorker(username, token)
        self._worker.result_ready.connect(self._on_result)
        self._worker.error_raised.connect(self._on_error)
        self._worker.progress.connect(self._on_progress)
        self._worker.start()

    def _on_progress(self, val: int, msg: str):
        self._progress.setValue(val)
        self._status_lbl.setText(msg)

    def _on_result(self, profile, analytics, repos, events, avatar_bytes):
        self._current_profile   = profile
        self._current_analytics = analytics
        self._current_repos     = repos
        self._current_events    = events

        uname = profile.get("login", "")

        # Pre-generate chart bytes for PDF export
        charts = [
            ("Event Distribution",   chart_event_distribution(analytics.get("event_breakdown", {}), uname)),
            ("Activity Timeline",    chart_activity_timeline(analytics.get("daily_activity", {}), uname)),
            ("Language Distribution",chart_language_distribution(analytics.get("languages", {}), uname)),
            ("Hourly Pattern",       chart_hourly_activity(analytics.get("hourly_activity", {}), uname)),
        ]

        self._tab_profile.update(profile, analytics, avatar_bytes)
        self._tab_analytics.update(profile, analytics)
        self._tab_repos.update(profile, analytics, repos)
        self._tab_report.set_data(profile, analytics, repos, charts)

        self._progress.setVisible(False)
        self._search_btn.setEnabled(True)
        self._status_lbl.setText(f"✓ Loaded @{uname}")
        self._status_lbl.setStyleSheet(f"color: {C['accent3']};")
        self._tabs.setCurrentIndex(0)

    def _on_error(self, msg: str):
        self._progress.setVisible(False)
        self._search_btn.setEnabled(True)
        self._status_lbl.setText(f"Error: {msg}")
        self._status_lbl.setStyleSheet(f"color: {C['accent2']};")
        QMessageBox.critical(self, "DevIntel Error", msg)


# ─── Entry Point ───────────────────────────────────────────────────────────────

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("DevIntel")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE_MAIN)

    # Dark palette
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#0D1117"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#E6EDF3"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#161B22"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#21262D"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#E6EDF3"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#21262D"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#E6EDF3"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#00E5FF"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#0D1117"))
    app.setPalette(palette)

    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()