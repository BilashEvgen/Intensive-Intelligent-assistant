"""Відкриття файлів і папок у системі."""
import os
import platform
import subprocess


def open_path(path: str):
    """Відкриває папку у провіднику або запускає файл програмою за замовчуванням."""
    system = platform.system()
    if system == "Windows":
        os.startfile(path)
    elif system == "Darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def reveal_in_folder(path: str):
    """Відкриває папку, у якій лежить файл, і виділяє його (Windows/macOS)."""
    system = platform.system()
    if system == "Windows":
        subprocess.Popen(f'explorer /select,"{os.path.normpath(path)}"')
    elif system == "Darwin":
        subprocess.Popen(["open", "-R", path])
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(path)])
