#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
export_project.py
Версия: 1.0 (PySide6 / Python Markdown Export)
Генерирует единый файл project_export.md, идеально понятный для ИИ.
"""

import os
import sys
from datetime import datetime

def get_project_tree(startpath, exclude_dirs, prefix="", is_last=True):
    """Строит дерево проекта."""
    tree = ""
    items = []
    try:
        items = sorted(os.listdir(startpath))
    except Exception:
        return tree
    
    items = [i for i in items if i not in exclude_dirs and not i.startswith('.')]
    
    for index, item in enumerate(items):
        is_last_item = (index == len(items) - 1)
        connector = "└── " if is_last_item else "├── "
        tree += prefix + connector + item + "\n"
        
        item_path = os.path.join(startpath, item)
        if os.path.isdir(item_path):
            extension = "    " if is_last_item else "│   "
            tree += get_project_tree(item_path, exclude_dirs, prefix + extension, is_last_item)
    
    return tree

def is_text_file(filepath):
    """Проверяет, является ли файл текстовым."""
    try:
        with open(filepath, 'rb') as f:
            chunk = f.read(8192)
            if b'\x00' in chunk:
                return False
            try:
                chunk.decode('utf-8')
                return True
            except UnicodeDecodeError:
                try:
                    chunk.decode('latin-1')
                    return True
                except Exception:
                    return False
    except Exception:
        return False

def get_language_tag(ext):
    """Возвращает тег языка для Markdown блоков кода."""
    tags = {
        '.py': 'python', 
        '.ui': 'xml',       # Qt Designer файлы — это XML
        '.qss': 'css',      # Qt Style Sheets — синтаксис как у CSS
        '.json': 'json', 
        '.xml': 'xml',
        '.md': 'markdown', 
        '.txt': 'text', 
        '.cfg': 'ini',
        '.csv': 'csv',
        '.ini': 'ini',
        '.toml': 'toml',
        '.yml': 'yaml',
        '.yaml': 'yaml'
    }
    return tags.get(ext.lower(), 'text')

def export_project(startpath, output_file, exclude_dirs, include_exts):
    """Генерирует Markdown файл со структурой и кодом."""
    
    all_files = []
    
    # 1. Сбор файлов
    for root, dirs, files in os.walk(startpath):
        # Исключаем ненужные директории "на лету"
        dirs[:] = [d for d in dirs if d not in exclude_dirs and not d.startswith('.')]
        
        for file in sorted(files):
            # Игнорируем сам скрипт экспорта и выходной файл
            if file == output_file or file == 'export_project.py':
                continue
            
            filepath = os.path.join(root, file)
            rel_path = os.path.relpath(filepath, startpath).replace('\\', '/')
            _, ext = os.path.splitext(file)
            
            # Собираем только нужные расширения
            if ext.lower() in include_exts:
                if is_text_file(filepath):
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                        all_files.append({
                            'path': rel_path, 
                            'content': content, 
                            'ext': ext.lower()
                        })
                    except Exception:
                        pass # Пропускаем файлы с ошибками чтения

    # 2. Генерация дерева (отдельно, чтобы не зависеть от порядка сбора)
    tree_str = get_project_tree(startpath, exclude_dirs)

    # 3. Запись в Markdown файл
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(f"# PySide6 Project Export: CNC Panel\n")
        f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Total Files:** {len(all_files)}\n\n")
        
        f.write("---\n\n")
        f.write("## 📁 Project Structure\n\n")
        f.write("```text\n")
        f.write(tree_str)
        f.write("```\n\n")
        
        f.write("---\n\n")
        f.write("## 📄 File Contents\n\n")
        
        for file_info in all_files:
            lang = get_language_tag(file_info['ext'])
            f.write(f"### `{file_info['path']}`\n\n")
            f.write(f"```{lang}\n")
            f.write(file_info['content'])
            f.write("\n```\n\n")
            f.write("---\n\n")

    print(f"✅ Экспорт завершен!")
    print(f"📄 Файлов обработано: {len(all_files)}")
    print(f"📁 Результат сохранен в: {output_file}")

if __name__ == "__main__":
    ROOT = os.path.dirname(os.path.abspath(__file__))
    OUTPUT = "project_export.md"
    
    # Директории, которые нужно игнорировать
    EXCLUDE = [
        '.git', '.venv', 'venv', 'env', '__pycache__',
        '.vscode', '.idea', '.pytest_cache',
        'build', 'dist', 'node_modules',
        '.mypy_cache', '.ruff_cache'
    ]
    
    # Расширения файлов, которые нужно включать
    INCLUDE = {
        '.py', '.ui', '.qss', '.md', '.txt', 
        '.json', '.xml', '.cfg', '.csv', 
        '.ini', '.toml', '.yml', '.yaml'
    }
    
    print("=" * 60)
    print("PySide6 Project Export Tool v1.0 (Markdown AI-Optimized)")
    print("=" * 60)
    
    export_project(ROOT, OUTPUT, EXCLUDE, INCLUDE)