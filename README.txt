SNIFFER BOT
Sorts loose files into your Windows folders, then closes.

REQUIREMENTS
- Windows 10 or 11
- Python 3.10 or newer: https://www.python.org/downloads/

START
1. Extract the whole zip into a folder you will keep (not inside the zip).
2. Open start.bat.
3. Follow the guided setup: choose the folders to tidy up, check the
   preview and confirm. Nothing is moved before you confirm.

WHERE FILES GO
Videos, pictures, music and documents go to your Windows folders, wherever
they are (OneDrive included). Archives (zip, rar, 7z) and Python files go to
"Archives" and "Python Projects" inside Documents.

WHAT GOES TO THE RECYCLE BIN
- Duplicates, only when the content is identical to another copy
- Unfinished Chrome or Edge downloads (.crdownload) older than one day

GOOD TO KNOW
- Subfolders are never touched and files are never overwritten.
- Files added in the last minute wait for the next run.
- Every move is recorded in bot_log.json, in Documents.

OTHER FILES
preview.bat    show what would happen without touching anything
setup.bat      choose the folders again
uninstall.bat  delete the settings and turn off automatic startup
