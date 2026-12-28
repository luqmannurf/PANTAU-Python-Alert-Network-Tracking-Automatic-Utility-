Set WshShell = CreateObject("WScript.Shell")
' Angka 0 di bawah ini adalah perintah ajaib agar CMD disembunyikan
WshShell.Run "python.exe ""D:\1_Folder Kerja\Project\CCTV\monitor.py""", 0, False