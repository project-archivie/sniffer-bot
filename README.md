<div align="center">

# 🗂️ Sniffer Bot

**Sorts loose files into your Windows folders, then quietly closes.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-FFD400?style=for-the-badge&logo=python&logoColor=black&labelColor=111111)](https://www.python.org/downloads/)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-FFD400?style=for-the-badge&logo=windows&logoColor=black&labelColor=111111)](#-requirements)
[![Project Archive](https://img.shields.io/badge/Project-Archive-FFD400?style=for-the-badge&labelColor=111111)](https://projectarchivie.netlify.app)
[![License: MIT](https://img.shields.io/badge/License-MIT-FFD400?style=for-the-badge&labelColor=111111)](LICENSE)

![Last commit](https://img.shields.io/github/last-commit/project-archivie/sniffer-bot?style=flat-square&color=FFD400&labelColor=111111)
![Send2Trash](https://img.shields.io/badge/Send2Trash-1.8%2B-FFD400?style=flat-square&labelColor=111111)
![winotify](https://img.shields.io/badge/winotify-1.1%2B-FFD400?style=flat-square&labelColor=111111)

[**⬇️ Download**](https://github.com/project-archivie/sniffer-bot/archive/refs/heads/main.zip) · [**🌐 Website**](https://projectarchivie.netlify.app) · [**🐞 Report a bug**](https://github.com/project-archivie/sniffer-bot/issues)

</div>

---

## ✨ Features

- 📁 **Smart sorting**: videos, pictures, music and documents go to your Windows folders, wherever they are (OneDrive included)
- 🗜️ **Archives and code**: zip, rar and 7z files go to `Documents\Archives`, Python files to `Documents\Python Projects`
- 🧹 **Duplicate cleanup**: identical copies go to the Recycle Bin, never deleted for good
- 👀 **Preview first**: see every move before anything happens
- 📝 **Full log**: every move is recorded in `bot_log.json` in Documents, with errors explained in plain words
- 🚀 **Runs at startup**: starts with Windows, tidies up and goes back to sleep, with no noticeable slowdown

## 📋 Requirements

| | |
|---|---|
| 💻 System | Windows 10 or 11 |
| 🐍 Python | 3.10 or newer ([download](https://www.python.org/downloads/)) |

The libraries in `requirements.txt` are installed for you on first start.

## 🚀 Quick start

1. **Download** the zip and extract it into a folder you will keep (not inside the zip).
2. Open **`start.bat`**.
3. Follow the **guided setup**: choose the folders to tidy up, check the preview and confirm.

> [!NOTE]
> Nothing is moved until you confirm. No code to edit.

## 🧰 Files

| File | What it does |
|---|---|
| `start.bat` | Runs the bot (the setup on first start) |
| `preview.bat` | Shows what would happen without touching anything |
| `setup.bat` | Choose the folders again |
| `uninstall.bat` | Deletes the settings and turns off automatic startup |
| `sniffer_bot.py` | The bot itself |

## 🗑️ What goes to the Recycle Bin

- Duplicates, only when the content is identical to another copy
- Unfinished Chrome or Edge downloads (`.crdownload`) older than one day

## 💡 Good to know

- Subfolders are never touched and files are never overwritten.
- Files added in the last minute wait for the next run.

---

<div align="center">

Made by **[Project Archive](https://projectarchivie.netlify.app)** · *my push, your run*

Released under the [MIT License](LICENSE). If you download and modify this project, giving credit to the original source is **required**.

</div>
