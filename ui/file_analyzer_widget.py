from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QFileDialog, QLabel, QTableWidget, QTableWidgetItem,
                             QTabWidget, QTextEdit, QProgressBar, QMessageBox,
                             QFrame, QScrollArea, QSizePolicy)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QColor, QFont
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from core.file_analyzer.file_analyzer import FileAnalyzer
import os
import shutil
from datetime import datetime
import numpy as np


class FileAnalyzerWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.analyzer = FileAnalyzer()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # 顶部控制区域
        control_layout = QHBoxLayout()
        self.path_label = QLabel("正在分析:")
        self.path_label.setFont(QFont("Arial", 10))
        self.select_button = QPushButton("选择文件夹")
        self.select_button.setMinimumWidth(120)
        self.select_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 5px 15px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self.select_button.clicked.connect(self.select_directory)
        control_layout.addWidget(self.path_label)
        control_layout.addWidget(self.select_button)
        control_layout.addStretch()
        layout.addLayout(control_layout)

        # 创建标签页
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #cccccc;
                border-radius: 4px;
            }
            QTabBar::tab {
                padding: 8px 16px;
                margin: 2px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background: #2196F3;
                color: white;
            }
        """)

        # 概览页
        overview_tab = QWidget()
        overview_layout = QVBoxLayout()

        # 添加统计信息
        self.stats_label = QLabel()
        self.stats_label.setFont(QFont("Arial", 10))
        self.stats_label.setStyleSheet("""
            padding: 10px;
            background-color: #f5f5f5;
            border-radius: 4px;
            margin-bottom: 10px;
        """)
        overview_layout.addWidget(self.stats_label)

        # 添加饼图
        self.figure, self.ax = plt.subplots(figsize=(12, 8))
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        overview_layout.addWidget(self.canvas)

        overview_tab.setLayout(overview_layout)

        # 标签页标题
        self.tab_widget.addTab(overview_tab, "概览")
        self.tab_widget.addTab(self.create_details_tab(), "详细信息")
        self.tab_widget.addTab(self.create_optimization_tab(), "优化")

        layout.addWidget(self.tab_widget)
        self.setLayout(layout)

        # 初始化禁用操作按钮
        self.update_action_buttons_state(False)

    def update_action_buttons_state(self, enabled=True):
        """更新操作按钮状态"""
        self.clean_temp_button.setEnabled(enabled)
        self.move_large_files_button.setEnabled(enabled)
        self.clean_logs_button.setEnabled(enabled)

    def clean_temp_files(self):
        """清理临时文件"""
        temp_files = [f for f in self.analyzer.all_files if f.type in ['tmp', 'temp']]
        if not temp_files:
            QMessageBox.information(self, "清理完成", "没有找到临时文件")
            return

        msg = QMessageBox.question(self, "确认清理",
                                   f"确定要删除 {len(temp_files)} 个临时文件吗？",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if msg == QMessageBox.StandardButton.Yes:
            deleted = 0
            for file in temp_files:
                try:
                    os.remove(file.path)
                    deleted += 1
                except OSError:
                    continue

            QMessageBox.information(self, "清理完成", f"成功删除 {deleted} 个临时文件")
            self.analyze_directory(os.path.dirname(temp_files[0].path))

    def move_large_files(self):
        """移动大文件到外部存储"""
        large_files = sorted(self.analyzer.all_files, key=lambda x: x.size, reverse=True)[:10]
        if not large_files:
            QMessageBox.information(self, "移动文件", "没有找到大文件")
            return

        target_dir = QFileDialog.getExistingDirectory(self, "选择目标文件夹")
        if not target_dir:
            return

        moved = 0
        for file in large_files:
            try:
                shutil.move(file.path, os.path.join(target_dir, file.name))
                moved += 1
            except OSError:
                continue

        QMessageBox.information(self, "移动完成", f"成功移动 {moved} 个文件到 {target_dir}")
        self.analyze_directory(os.path.dirname(large_files[0].path))

    def clean_log_files(self):
        """清理日志文件"""
        log_files = [f for f in self.analyzer.all_files if f.type == 'log']
        if not log_files:
            QMessageBox.information(self, "清理完成", "没有找到日志文件")
            return

        msg = QMessageBox.question(self, "确认清理",
                                   f"确定要删除 {len(log_files)} 个日志文件吗？",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if msg == QMessageBox.StandardButton.Yes:
            deleted = 0
            for file in log_files:
                try:
                    os.remove(file.path)
                    deleted += 1
                except OSError:
                    continue

            QMessageBox.information(self, "清理完成", f"成功删除 {deleted} 个日志文件")
            self.analyze_directory(os.path.dirname(log_files[0].path))

    def select_directory(self):
        directory = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if directory:
            self.path_label.setText(f"正在分析: {directory}")
            self.analyze_directory(directory)

    def analyze_directory(self, directory):
        # 分析目录
        self.analyzer.analyze_directory(directory)

        # 更新饼图
        self.update_pie_chart()

        # 更新统计信息
        total_size = self.analyzer.format_size(self.analyzer.total_size)
        total_files = len(self.analyzer.all_files)
        self.stats_label.setText(
            f"文件夹统计信息:\n"
            f"总大小: {total_size}\n"
            f"总文件数: {total_files}\n"
            f"文件类型数: {len(self.analyzer.file_types)}"
        )

        # 更新文件表格
        self.update_file_table()

        # 更新优化建议
        self.update_suggestions()

        # 启用操作按钮
        self.update_action_buttons_state(True)

    def update_pie_chart(self):
        self.ax.clear()
        distribution = self.analyzer.get_type_distribution()

        # 只显示前8个最大的类型，其他归为"Others"
        items = sorted(distribution.items(), key=lambda x: x[1], reverse=True)
        if len(items) > 8:
            main_items = items[:7]
            other_size = sum(size for _, size in items[7:])
            items = main_items + [("Others", other_size)]

        # 文件类型映射表
        type_mapping = {
            'pdf': 'PDF Document',
            'exe': 'Executable',
            'doc': 'Word Document',
            'docx': 'Word Document',
            'xls': 'Excel Spreadsheet',
            'xlsx': 'Excel Spreadsheet',
            'txt': 'Text File',
            'jpg': 'JPEG Image',
            'jpeg': 'JPEG Image',
            'png': 'PNG Image',
            'gif': 'GIF Image',
            'zip': 'ZIP Archive',
            'rar': 'RAR Archive',
            '7z': '7-Zip Archive',
            'mp3': 'MP3 Audio',
            'mp4': 'MP4 Video',
            'avi': 'AVI Video',
            'mov': 'QuickTime Video',
            'ppt': 'PowerPoint',
            'pptx': 'PowerPoint',
            'log': 'Log File',
            'tmp': 'Temporary File',
            'temp': 'Temporary File',
            'ini': 'Configuration File',
            'dll': 'Dynamic Library',
            'sys': 'System File',
            'msi': 'Windows Installer',
            'iso': 'Disk Image',
            'bat': 'Batch File',
            'py': 'Python Script',
            'java': 'Java Source',
            'cpp': 'C++ Source',
            'h': 'Header File',
            'css': 'CSS Style Sheet',
            'html': 'HTML Document',
            'js': 'JavaScript',
            'json': 'JSON Data',
            'xml': 'XML Data'
        }

        labels = []
        for type_, size in items:
            if type_ in type_mapping:
                label = f"{type_mapping[type_]} ({size:.1f}%)"
            else:
                label = f"{type_} ({size:.1f}%)"
            labels.append(label)

        sizes = [size for _, size in items]

        # 设置饼图样式
        colors = plt.cm.Pastel1(np.linspace(0, 1, len(items)))
        patches, texts, autotexts = self.ax.pie(sizes,
                                                labels=labels,
                                                colors=colors,
                                                autopct='%1.1f%%',
                                                pctdistance=0.85,
                                                startangle=90)

        # 设置字体样式
        plt.setp(autotexts, size=8, weight="bold")
        plt.setp(texts, size=8)

        # 添加图例，放在右侧
        self.ax.legend(patches, labels,
                       title="File Types",
                       loc="center left",
                       bbox_to_anchor=(1.1, 0.5),
                       fontsize=8)

        self.figure.subplots_adjust(right=0.75)  # 为图例留出空间
        self.ax.axis('equal')
        self.canvas.draw()

    def update_file_table(self):
        self.file_table.setRowCount(0)
        row = 0

        # 按大小排序
        sorted_files = sorted(self.analyzer.all_files, key=lambda x: x.size, reverse=True)

        for file_info in sorted_files:
            self.file_table.insertRow(row)

            name_item = QTableWidgetItem(file_info.name)
            size_item = QTableWidgetItem(self.analyzer.format_size(file_info.size))
            type_item = QTableWidgetItem(file_info.type.upper())
            date_item = QTableWidgetItem(
                datetime.fromtimestamp(file_info.last_modified).strftime("%Y-%m-%d %H:%M:%S")
            )

            # 设置单元格对齐方式
            size_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # 根据文件大小设置颜色
            if file_info.size > 100 * 1024 * 1024:  # 大于100MB
                name_item.setBackground(QColor("#ffebee"))
                size_item.setBackground(QColor("#ffebee"))
                type_item.setBackground(QColor("#ffebee"))
                date_item.setBackground(QColor("#ffebee"))

            self.file_table.setItem(row, 0, name_item)
            self.file_table.setItem(row, 1, size_item)
            self.file_table.setItem(row, 2, type_item)
            self.file_table.setItem(row, 3, date_item)

            row += 1

        # 调整列宽
        self.file_table.resizeColumnsToContents()

        # 设置表格样式
        self.file_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #cccccc;
                border: 1px solid #cccccc;
                border-radius: 4px;
                selection-background-color: #e3f2fd;
            }
            QHeaderView::section {
                background-color: #2196F3;
                color: white;
                padding: 5px;
                border: none;
                border-right: 1px solid #1976D2;
                font-weight: bold;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #bbdefb;
                color: black;
            }
        """)

    def update_suggestions(self):
        suggestions = self.analyzer.get_optimization_suggestions()
        formatted_suggestions = []

        for suggestion in suggestions:
            if suggestion.startswith("发现以下大文件"):
                formatted_suggestions.append("== 大文件分析 ==\n" + suggestion)
            elif suggestion.startswith("-"):
                formatted_suggestions.append(suggestion)
            else:
                formatted_suggestions.append("\n== 优化建议 ==\n" + suggestion)

        self.suggestions_text.setHtml("""
            <style>
                body { font-family: 'Arial'; font-size: 10pt; }
                .section { color: #1976D2; font-weight: bold; margin-top: 10px; }
                .file { color: #333333; margin-left: 20px; }
                .suggestion { color: #2E7D32; margin-top: 5px; }
            </style>
            <div>%s</div>
        """ % "<br>".join(formatted_suggestions).replace("\n", "<br>"))

    def create_details_tab(self):
        details_tab = QWidget()
        details_layout = QVBoxLayout()

        # 文件表格
        self.file_table = QTableWidget()
        self.file_table.setColumnCount(4)
        self.file_table.setHorizontalHeaderLabels(["文件名", "大小", "类型", "修改时间"])
        self.file_table.horizontalHeader().setStretchLastSection(True)
        details_layout.addWidget(self.file_table)

        details_tab.setLayout(details_layout)
        return details_tab

    def create_optimization_tab(self):
        optimization_tab = QWidget()
        optimization_layout = QVBoxLayout()

        # 建议文本区域
        self.suggestions_text = QTextEdit()
        self.suggestions_text.setReadOnly(True)
        self.suggestions_text.setStyleSheet("""
            QTextEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 10px;
                background-color: #ffffff;
                font-family: Arial;
                font-size: 10pt;
            }
        """)
        optimization_layout.addWidget(self.suggestions_text)

        # 操作按钮区域
        actions_frame = QFrame()
        actions_frame.setStyleSheet("""
            QFrame {
                background-color: #f5f5f5;
                border-radius: 4px;
                padding: 10px;
                margin-top: 10px;
            }
        """)
        actions_layout = QVBoxLayout()

        # 添加操作按钮
        self.clean_temp_button = QPushButton("清理临时文件")
        self.move_large_files_button = QPushButton("移动大文件")
        self.clean_logs_button = QPushButton("清理日志文件")

        # 连接按钮信号
        self.clean_temp_button.clicked.connect(self.clean_temp_files)
        self.move_large_files_button.clicked.connect(self.move_large_files)
        self.clean_logs_button.clicked.connect(self.clean_log_files)

        for button in [self.clean_temp_button, self.move_large_files_button, self.clean_logs_button]:
            button.setStyleSheet("""
                QPushButton {
                    background-color: #4CAF50;
                    color: white;
                    border: none;
                    padding: 8px;
                    margin: 5px;
                    border-radius: 4px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #388E3C;
                }
                QPushButton:disabled {
                    background-color: #cccccc;
                }
            """)
            actions_layout.addWidget(button)

        actions_frame.setLayout(actions_layout)
        optimization_layout.addWidget(actions_frame)

        optimization_tab.setLayout(optimization_layout)
        return optimization_tab 