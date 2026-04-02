#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网易云音乐爬虫 - API 模块
包含搜索和下载功能，可独立于 UI 使用
"""

import os
import requests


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
    
    # 创建下载目录
    download_dir = os.path.join(os.getcwd(), 'downloads')
    if not os.path.exists(download_dir):
        os.makedirs(download_dir)
    
    if download_type == 'song':
        # 获取歌曲 URL
        url = f'https://music.163.com/song/media/outer/url?id={song_id}.mp3'
        filename = f"{song_name} - {artist}.mp3"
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
    
    # 清理文件名
    filename = "".join([c for c in filename if c not in r'\/:*?"<>|'])
    filepath = os.path.join(download_dir, filename)
    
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
                    progress_callback(progress)
    
    if progress_callback:
        progress_callback(100)
    
    return filepath


if __name__ == "__main__":
    # 测试搜索功能
    print("🔍 测试搜索功能...")
    results = search_netease('周杰伦', 'song')
    print(f"✅ 找到 {len(results)} 首歌曲")
    for i, r in enumerate(results[:5], 1):
        print(f"  {i}. {r['name']} - {r['artist']} | {r.get('album', '')}")
    
    print("\n🎬 测试 MV 搜索...")
    mv_results = search_netease('周杰伦', 'mv')
    print(f"✅ 找到 {len(mv_results)} 个 MV")
    for i, r in enumerate(mv_results[:3], 1):
        print(f"  {i}. {r['name']} - {r['artist']}")
