@echo off
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'qdrant.exe' -and $_.ExecutablePath -like 'C:\lyn\*') -or ($_.Name -eq 'python.exe' -and $_.CommandLine -like '*rag_engine\api.py*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
echo RAG engine stopped.
ping -n 3 127.0.0.1 >nul
