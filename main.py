#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网易云音乐爬虫 - 主程序
具有液态玻璃美学UI界面
"""

import sys
import os
import requests
import json
import subprocess
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLineEdit, QPushButton, QLabel, 
                             QListWidget, QListWidgetItem, QProgressBar, 
                             QFrame, QGraphicsDropShadowEffect, QScrollArea,
                             QDialog, QTabWidget, QGridLayout, QFileDialog)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve, QPoint, QUrl
from PyQt6.QtGui import QFont, QColor, QPalette, QLinearGradient, QPainter, QIcon


class SearchWorker(QThread):
    """搜索线程"""
    search_complete = pyqtSignal(list)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, keyword, search_type='song'):
        super().__init__()
        self.keyword = keyword
        self.search_type = search_type
    
    def run(self):
        try:
            results = search_netease(self.keyword, self.search_type)
            self.search_complete.emit(results)
        except Exception as e:
            self.error_occurred.emit(str(e))


class DownloadWorker(QThread):
    """下载线程"""
    download_progress = pyqtSignal(int)
    download_complete = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, song_id, song_name, artist, download_type='song'):
        super().__init__()
        self.song_id = song_id
        self.song_name = song_name
        self.artist = artist
        self.download_type = download_type
    
    def run(self):
        try:
            result = download_netease(
                self.song_id, 
                self.song_name, 
                self.artist,
                self.download_type,
                self.download_progress
            )
            self.download_complete.emit(result)
        except Exception as e:
            self.error_occurred.emit(str(e))


def search_netease(keyword, search_type='song'):
    """
    搜索网易云音乐
    search_type: 'song' 或 'mv'
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Referer': 'https://music.163.com/',
        'Accept': 'application/json',
    }
    
    if search_type == 'song':
        url = f'https://music.163.com/api/search/get'
        params = {
            's': keyword,
            'type': 1,  # 1: 单曲
            'limit': 20,
            'offset': 0
        }
    else:  # mv
        url = f'https://music.163.com/api/search/get'
        params = {
            's': keyword,
            'type': 1004,  # 1004: MV
            'limit': 20,
            'offset': 0
        }
    
    response = requests.get(url, headers=headers, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    
    results = []
    if data.get('code') == 200 and data.get('result'):
        if search_type == 'song':
            songs = data['result'].get('songs', [])
            for song in songs:
                results.append({
                    'id': song['id'],
                    'name': song['name'],
                    'artist': '/'.join([artist['name'] for artist in song.get('artists', [])]),
                    'album': song.get('album', {}).get('name', ''),
                    'duration': song.get('duration', 0) // 1000,
                    'type': 'song'
                })
        else:
            mvs = data['result'].get('mvs', [])
            for mv in mvs:
                results.append({
                    'id': mv['id'],
                    'name': mv['name'],
                    'artist': mv.get('artistName', ''),
                    'duration': mv.get('duration', 0) // 1000,
                    'playCount': mv.get('playCount', 0),
                    'type': 'mv'
                })
    
    return results


def download_netease(song_id, song_name, artist, download_type='song', progress_callback=None):
    """
    下载网易云音乐歌曲或MV
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Referer': 'https://music.163.com/',
    }
    
    # 创建下载目录结构
    base_dir = os.path.join(os.getcwd(), 'downloads')
    if not os.path.exists(base_dir):
        os.makedirs(base_dir)
    
    music_dir = os.path.join(base_dir, 'music')
    mv_dir = os.path.join(base_dir, 'MV')
    
    if not os.path.exists(music_dir):
        os.makedirs(music_dir)
    if not os.path.exists(mv_dir):
        os.makedirs(mv_dir)
    
    if download_type == 'song':
        # 获取歌曲 URL
        url = f'https://music.163.com/song/media/outer/url?id={song_id}.mp3'
        filename = f"{song_name} - {artist}.mp3"
        save_dir = music_dir
    else:  # mv
        # 获取 MV 信息
        mv_url = f'https://music.163.com/api/mv/detail?id={song_id}'
        response = requests.get(mv_url, headers=headers, timeout=10)
        mv_data = response.json()
        
        if mv_data.get('code') != 200:
            raise Exception("无法获取 MV 信息")
        
        mv_info = mv_data.get('data', {})
        video_url = mv_info.get('url', '')
        
        if not video_url:
            # 尝试获取其他清晰度
            brs = mv_info.get('brs', [])
            if brs:
                video_url = brs[0].get('url', '')
        
        if not video_url:
            raise Exception("无法获取 MV 播放地址")
        
        url = video_url
        filename = f"{song_name} - {artist}.mp4"
        save_dir = mv_dir
    
    # 清理文件名
    filename = "".join([c for c in filename if c not in r'\\/:*?"<>|'])
    filepath = os.path.join(save_dir, filename)
    
    # 下载文件
    response = requests.get(url, headers=headers, stream=True, timeout=30)
    response.raise_for_status()
    
    total_size = int(response.headers.get('content-length', 0))
    downloaded = 0
    chunk_size = 8192
    
    with open(filepath, 'wb') as f:
        for chunk in response.iter_content(chunk_size=chunk_size):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                if progress_callback and total_size > 0:
                    progress = int((downloaded / total_size) * 100)
                    progress_callback.emit(progress)
    
    if progress_callback:
        progress_callback.emit(100)
    
    return filepath


class GlassButton(QPushButton):
    """液态玻璃风格按钮"""
    
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setup_style()
    
    def setup_style(self):
        self.setMinimumHeight(45)
        self.setFont(QFont("Microsoft YaHei", 11))
        
        # 设置样式
        self.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(255, 255, 255, 0.3),
                    stop:1 rgba(255, 255, 255, 0.1));
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 12px;
                color: white;
                padding: 10px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(255, 255, 255, 0.4),
                    stop:1 rgba(255, 255, 255, 0.2));
                border: 1px solid rgba(255, 255, 255, 0.3);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(255, 255, 255, 0.2),
                    stop:1 rgba(255, 255, 255, 0.1));
            }
            QPushButton:disabled {
                background: rgba(255, 255, 255, 0.1);
                color: rgba(255, 255, 255, 0.5);
            }
        """)
        
        # 添加阴影效果
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)
        shadow.setXOffset(0)
        shadow.setYOffset(2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.setGraphicsEffect(shadow)


class GlassInput(QLineEdit):
    """液态玻璃风格输入框"""
    
    def __init__(self, placeholder="", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setup_style()
    
    def setup_style(self):
        self.setMinimumHeight(45)
        self.setFont(QFont("Microsoft YaHei", 11))
        
        self.setStyleSheet("""
            QLineEdit {
                background: rgba(255, 255, 255, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 12px;
                color: white;
                padding: 10px 15px;
                selection-background-color: rgba(255, 255, 255, 0.3);
            }
            QLineEdit:focus {
                background: rgba(255, 255, 255, 0.2);
                border: 1px solid rgba(255, 255, 255, 0.4);
            }
            QLineEdit::placeholder {
                color: rgba(255, 255, 255, 0.5);
            }
        """)


class ResultItemWidget(QWidget):
    """搜索结果项组件"""
    
    def __init__(self, item_data, parent=None):
        super().__init__(parent)
        self.item_data = item_data
        self.setup_ui()
    
    def setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 10)
        
        # 图标
        icon_label = QLabel()
        icon_label.setText("🎵" if self.item_data['type'] == 'song' else "🎬")
        icon_label.setFont(QFont("Segoe UI Emoji", 20))
        icon_label.setFixedWidth(40)
        
        # 信息
        info_layout = QVBoxLayout()
        
        name_label = QLabel(self.item_data['name'])
        name_label.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        name_label.setStyleSheet("color: white;")
        
        artist_label = QLabel(f"👤 {self.item_data['artist']}")
        artist_label.setFont(QFont("Microsoft YaHei", 10))
        artist_label.setStyleSheet("color: rgba(255, 255, 255, 0.7);")
        
        if self.item_data['type'] == 'song':
            extra_info = f"💿 {self.item_data.get('album', '未知专辑')} | ⏱️ {self.item_data.get('duration', 0)}s"
        else:
            play_count = self.item_data.get('playCount', 0)
            if play_count > 10000:
                play_count_str = f"{play_count // 10000}万"
            else:
                play_count_str = str(play_count)
            extra_info = f"⏱️ {self.item_data.get('duration', 0)}s | ▶️ {play_count_str}次播放"
        
        extra_label = QLabel(extra_info)
        extra_label.setFont(QFont("Microsoft YaHei", 9))
        extra_label.setStyleSheet("color: rgba(255, 255, 255, 0.5);")
        
        info_layout.addWidget(name_label)
        info_layout.addWidget(artist_label)
        info_layout.addWidget(extra_label)
        
        # 选择按钮
        select_btn = GlassButton("选择")
        select_btn.setFixedWidth(80)
        select_btn.clicked.connect(self.on_select)
        
        layout.addWidget(icon_label)
        layout.addLayout(info_layout, 1)
        layout.addWidget(select_btn)
        
        # 背景样式
        self.setStyleSheet("""
            QWidget {
                background: rgba(255, 255, 255, 0.1);
                border-radius: 10px;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
            QWidget:hover {
                background: rgba(255, 255, 255, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.2);
            }
        """)
    
    def on_select(self):
        """选择此项"""
        self.parent().parent().select_item(self.item_data)


class MusicDownloaderUI(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.selected_item = None
        self.search_worker = None
        self.download_worker = None
        self.current_search_type = 'song'
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("网易云音乐下载器")
        self.setMinimumSize(900, 700)
        self.resize(1000, 750)
        
        # 主widget
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        # 主布局
        main_layout = QVBoxLayout(main_widget)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 30, 30, 30)
        
        # 标题区域（包含文件夹按钮）
        title_layout = QHBoxLayout()
        title_label = QLabel("🎵 网易云音乐下载器")
        title_label.setFont(QFont("Microsoft YaHei", 24, QFont.Weight.Bold))
        title_label.setStyleSheet("color: white;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 文件夹按钮 - 查看已下载文件
        self.folder_btn = QPushButton("📁")
        self.folder_btn.setFixedSize(50, 50)
        self.folder_btn.setToolTip("查看已下载的文件")
        self.folder_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(255, 255, 255, 0.3),
                    stop:1 rgba(255, 255, 255, 0.1));
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 25px;
                font-size: 24px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(255, 255, 255, 0.4),
                    stop:1 rgba(255, 255, 255, 0.2));
                border: 1px solid rgba(255, 255, 255, 0.3);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(255, 255, 255, 0.2),
                    stop:1 rgba(255, 255, 255, 0.1));
            }
        """)
        self.folder_btn.clicked.connect(self.open_folder_viewer)
        
        title_layout.addWidget(title_label, 1)
        title_layout.addWidget(self.folder_btn)
        
        # 搜索区域
        search_layout = QHBoxLayout()
        search_layout.setSpacing(15)
        
        self.search_input = GlassInput("输入歌曲或歌手名称...")
        self.search_input.returnPressed.connect(self.search)
        
        self.search_btn = GlassButton("🔍 搜索歌曲")
        self.search_btn.clicked.connect(self.search)
        
        self.mv_btn = GlassButton("🎬 搜索MV")
        self.mv_btn.clicked.connect(lambda: self.search('mv'))
        
        search_layout.addWidget(self.search_input, 1)
        search_layout.addWidget(self.search_btn)
        search_layout.addWidget(self.mv_btn)
        
        # 结果标签
        self.result_label = QLabel("搜索结果")
        self.result_label.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        self.result_label.setStyleSheet("color: white;")
        
        # 结果列表区域
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 15px;
            }
            QScrollBar:vertical {
                background: rgba(255, 255, 255, 0.1);
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 0.3);
                border-radius: 5px;
                min-height: 20px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setSpacing(10)
        self.results_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll_area.setWidget(self.results_container)
        
        # 下载区域
        download_frame = QFrame()
        download_frame.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.1);
                border-radius: 15px;
                border: 1px solid rgba(255, 255, 255, 0.15);
            }
        """)
        download_layout = QVBoxLayout(download_frame)
        download_layout.setContentsMargins(20, 20, 20, 20)
        download_layout.setSpacing(15)
        
        self.selected_info = QLabel("未选择歌曲")
        self.selected_info.setFont(QFont("Microsoft YaHei", 12))
        self.selected_info.setStyleSheet("color: rgba(255, 255, 255, 0.8);")
        
        self.download_btn = GlassButton("⬇️ 开始下载")
        self.download_btn.clicked.connect(self.download)
        self.download_btn.setEnabled(False)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background: rgba(255, 255, 255, 0.1);
                border-radius: 10px;
                border: 1px solid rgba(255, 255, 255, 0.2);
                text-align: center;
                color: white;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(100, 200, 255, 0.8),
                    stop:1 rgba(150, 100, 255, 0.8));
                border-radius: 10px;
            }
        """)
        
        self.status_label = QLabel("")
        self.status_label.setFont(QFont("Microsoft YaHei", 10))
        self.status_label.setStyleSheet("color: rgba(255, 255, 255, 0.6);")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        download_layout.addWidget(self.selected_info)
        download_layout.addWidget(self.download_btn)
        download_layout.addWidget(self.progress_bar)
        download_layout.addWidget(self.status_label)
        
        # 添加到主布局
        main_layout.addLayout(title_layout)
        main_layout.addLayout(search_layout)
        main_layout.addWidget(self.result_label)
        main_layout.addWidget(self.scroll_area, 1)
        main_layout.addWidget(download_frame)
        
        # 设置窗口背景
        self.setup_background()
    
    def setup_background(self):
        """设置液态玻璃背景"""
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #667eea,
                    stop:0.5 #764ba2,
                    stop:1 #f093fb);
            }
        """)
    
    def search(self, search_type='song'):
        """执行搜索"""
        keyword = self.search_input.text().strip()
        if not keyword:
            self.show_status("请输入搜索关键词", "error")
            return
        
        self.current_search_type = search_type
        self.search_btn.setEnabled(False)
        self.mv_btn.setEnabled(False)
        self.show_status("正在搜索...", "info")
        
        # 清空之前的结果
        self.clear_results()
        
        # 启动搜索线程
        self.search_worker = SearchWorker(keyword, search_type)
        self.search_worker.search_complete.connect(self.on_search_complete)
        self.search_worker.error_occurred.connect(self.on_search_error)
        self.search_worker.start()
    
    def clear_results(self):
        """清空结果列表"""
        while self.results_layout.count():
            item = self.results_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
    
    def on_search_complete(self, results):
        """搜索完成回调"""
        self.search_btn.setEnabled(True)
        self.mv_btn.setEnabled(True)
        
        if not results:
            self.show_status("未找到相关结果", "warning")
            self.result_label.setText("搜索结果 (0)")
            return
        
        self.result_label.setText(f"搜索结果 ({len(results)})")
        self.show_status(f"找到 {len(results)} 首歌曲", "success")
        
        # 添加结果到列表
        for item_data in results:
            widget = ResultItemWidget(item_data)
            self.results_layout.addWidget(widget)
    
    def on_search_error(self, error_msg):
        """搜索错误回调"""
        self.search_btn.setEnabled(True)
        self.mv_btn.setEnabled(True)
        self.show_status(f"搜索失败：{error_msg}", "error")
    
    def select_item(self, item_data):
        """选择歌曲项"""
        self.selected_item = item_data
        
        if item_data['type'] == 'song':
            info_text = f"🎵 {item_data['name']} - {item_data['artist']} | {item_data.get('album', '')}"
        else:
            info_text = f"🎬 {item_data['name']} - {item_data['artist']} (MV)"
        
        self.selected_info.setText(info_text)
        self.download_btn.setEnabled(True)
        self.show_status("已选择，点击下载开始下载", "info")
    
    def download(self):
        """开始下载"""
        if not self.selected_item:
            self.show_status("请先选择一首歌曲", "warning")
            return
        
        self.download_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.show_status("正在下载...", "info")
        
        # 启动下载线程
        self.download_worker = DownloadWorker(
            self.selected_item['id'],
            self.selected_item['name'],
            self.selected_item['artist'],
            self.selected_item['type']
        )
        self.download_worker.download_progress.connect(self.on_download_progress)
        self.download_worker.download_complete.connect(self.on_download_complete)
        self.download_worker.error_occurred.connect(self.on_download_error)
        self.download_worker.start()
    
    def on_download_progress(self, value):
        """下载进度更新"""
        self.progress_bar.setValue(value)
        self.show_status(f"下载中... {value}%", "info")
    
    def on_download_complete(self, filepath):
        """下载完成回调"""
        self.download_btn.setEnabled(True)
        self.progress_bar.setValue(100)
        filename = os.path.basename(filepath)
        self.show_status(f"✓ 下载完成：{filename}", "success")
    
    def on_download_error(self, error_msg):
        """下载错误回调"""
        self.download_btn.setEnabled(True)
        self.show_status(f"✗ 下载失败：{error_msg}", "error")
    
    def show_status(self, message, status_type="info"):
        """显示状态消息"""
        if status_type == "error":
            color = "#ff6b6b"
        elif status_type == "success":
            color = "#51cf66"
        elif status_type == "warning":
            color = "#ffd43b"
        else:
            color = "rgba(255, 255, 255, 0.8)"
        
        self.status_label.setText(message)
        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold;")
    
    def open_folder_viewer(self):
        """打开文件夹查看器对话框"""
        dialog = FolderViewerDialog(self)
        dialog.exec()


class FolderViewerDialog(QDialog):
    """文件夹查看器对话框 - 显示已下载的音乐和 MV"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📁 已下载文件")
        self.setMinimumSize(700, 500)
        self.resize(800, 550)
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 标题
        title_label = QLabel("📂 下载文件管理")
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Weight.Bold))
        title_label.setStyleSheet("color: white;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        
        # 选项卡切换
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                background: rgba(255, 255, 255, 0.1);
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 15px;
            }
            QTabBar::tab {
                background: rgba(255, 255, 255, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-top-left-radius: 10px;
                border-top-right-radius: 10px;
                padding: 10px 25px;
                margin-right: 2px;
                color: white;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background: rgba(255, 255, 255, 0.25);
                border: 1px solid rgba(255, 255, 255, 0.2);
            }
            QTabBar::tab:hover:!selected {
                background: rgba(255, 255, 255, 0.2);
            }
        """)
        
        # 音乐文件标签页
        music_tab = QWidget()
        music_layout = QVBoxLayout(music_tab)
        music_layout.setContentsMargins(10, 10, 10, 10)
        self.music_list = QListWidget()
        self.music_list.setStyleSheet("""
            QListWidget {
                background: rgba(255, 255, 255, 0.08);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 10px;
                color: white;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 10px;
                border-radius: 8px;
                margin: 2px 5px;
            }
            QListWidget::item:selected {
                background: rgba(255, 255, 255, 0.2);
            }
            QListWidget::item:hover:!selected {
                background: rgba(255, 255, 255, 0.15);
            }
        """)
        self.refresh_music_list()
        music_layout.addWidget(self.music_list)
        
        # MV 文件标签页
        mv_tab = QWidget()
        mv_layout = QVBoxLayout(mv_tab)
        mv_layout.setContentsMargins(10, 10, 10, 10)
        self.mv_list = QListWidget()
        self.mv_list.setStyleSheet("""
            QListWidget {
                background: rgba(255, 255, 255, 0.08);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 10px;
                color: white;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 10px;
                border-radius: 8px;
                margin: 2px 5px;
            }
            QListWidget::item:selected {
                background: rgba(255, 255, 255, 0.2);
            }
            QListWidget::item:hover:!selected {
                background: rgba(255, 255, 255, 0.15);
            }
        """)
        self.refresh_mv_list()
        mv_layout.addWidget(self.mv_list)
        
        self.tab_widget.addTab(music_tab, "🎵 音乐")
        self.tab_widget.addTab(mv_tab, "🎬 MV")
        
        layout.addWidget(self.tab_widget)
        
        # 底部按钮
        btn_layout = QHBoxLayout()
        
        refresh_btn = GlassButton("🔄 刷新")
        refresh_btn.clicked.connect(self.refresh_all)
        
        open_music_folder_btn = GlassButton("📂 打开音乐文件夹")
        open_music_folder_btn.clicked.connect(lambda: self.open_folder('music'))
        
        open_mv_folder_btn = GlassButton("🎬 打开 MV 文件夹")
        open_mv_folder_btn.clicked.connect(lambda: self.open_folder('mv'))
        
        close_btn = GlassButton("关闭")
        close_btn.clicked.connect(self.accept)
        
        btn_layout.addWidget(refresh_btn)
        btn_layout.addWidget(open_music_folder_btn)
        btn_layout.addWidget(open_mv_folder_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        
        layout.addLayout(btn_layout)
        
        # 设置对话框背景
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(102, 126, 234, 0.9),
                    stop:0.5 rgba(118, 75, 162, 0.9),
                    stop:1 rgba(240, 147, 251, 0.9));
            }
        """)
    
    def get_download_dirs(self):
        """获取下载目录路径"""
        base_dir = os.path.join(os.getcwd(), 'downloads')
        music_dir = os.path.join(base_dir, 'music')
        mv_dir = os.path.join(base_dir, 'MV')
        return music_dir, mv_dir
    
    def refresh_music_list(self):
        """刷新音乐文件列表"""
        self.music_list.clear()
        music_dir, _ = self.get_download_dirs()
        
        if not os.path.exists(music_dir):
            self.music_list.addItem("📭 暂无下载的音乐文件")
            return
        
        files = [f for f in os.listdir(music_dir) if f.endswith('.mp3')]
        if not files:
            self.music_list.addItem("📭 暂无下载的音乐文件")
        else:
            for f in sorted(files):
                item = QListWidgetItem(f"🎵 {f}")
                item.setData(Qt.ItemDataRole.UserRole, os.path.join(music_dir, f))
                self.music_list.addItem(item)
    
    def refresh_mv_list(self):
        """刷新 MV 文件列表"""
        self.mv_list.clear()
        _, mv_dir = self.get_download_dirs()
        
        if not os.path.exists(mv_dir):
            self.mv_list.addItem("📭 暂无下载的 MV 文件")
            return
        
        files = [f for f in os.listdir(mv_dir) if f.endswith('.mp4')]
        if not files:
            self.mv_list.addItem("📭 暂无下载的 MV 文件")
        else:
            for f in sorted(files):
                item = QListWidgetItem(f"🎬 {f}")
                item.setData(Qt.ItemDataRole.UserRole, os.path.join(mv_dir, f))
                self.mv_list.addItem(item)
    
    def refresh_all(self):
        """刷新所有列表"""
        self.refresh_music_list()
        self.refresh_mv_list()
    
    def open_folder(self, folder_type):
        """打开对应文件夹"""
        music_dir, mv_dir = self.get_download_dirs()
        
        if folder_type == 'music':
            folder = music_dir
        else:
            folder = mv_dir
        
        if os.path.exists(folder):
            # 使用系统默认方式打开文件夹
            if sys.platform == 'win32':
                os.startfile(folder)
            elif sys.platform == 'darwin':
                subprocess.run(['open', folder])
            else:
                subprocess.run(['xdg-open', folder])
        else:
            os.makedirs(folder)


def main():
    app = QApplication(sys.argv)
    
    # 设置应用字体
    app.setFont(QFont("Microsoft YaHei", 10))
    
    window = MusicDownloaderUI()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
