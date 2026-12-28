' Start the RAG engine with no console windows. Logs: C:\lyn\dify-lab\data\qdrant.log, api.log
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = "C:\lyn\dify-lab"
' At sign-in Docker may not be ready yet: start Docker Desktop and wait up to 5 minutes.
If sh.Run("cmd /c docker info", 0, True) <> 0 Then
  sh.Run """C:\Program Files\Docker\Docker\Docker Desktop.exe""", 1, False
  For i = 1 To 60
    WScript.Sleep 5000
    If sh.Run("cmd /c docker info", 0, True) = 0 Then Exit For
  Next
  If sh.Run("cmd /c docker info", 0, True) <> 0 Then
    MsgBox "Docker Desktop did not start. Start it, then run this file again.", 48, "RAG engine"
    WScript.Quit 1
  End If
End If
sh.Run "cmd /c docker start tei-bge-m3-gpu tei-reranker-gpu", 0, True
sh.Environment("PROCESS")("QDRANT__SERVICE__HOST") = "127.0.0.1"
sh.Environment("PROCESS")("QDRANT__TELEMETRY_DISABLED") = "true"
sh.CurrentDirectory = "C:\lyn\dify-lab\bin\qdrant"
sh.Run "cmd /c C:\lyn\dify-lab\bin\qdrant\qdrant.exe > C:\lyn\dify-lab\data\qdrant.log 2>&1", 0, False
WScript.Sleep 5000
sh.CurrentDirectory = "C:\lyn\dify-lab"
sh.Run "cmd /c C:\lyn\dify-lab\.venv-eval\Scripts\python.exe -X utf8 scripts\offline_guard.py rag_engine\api.py > data\api.log 2>&1", 0, False
WScript.Sleep 10000
If WScript.Arguments.Count = 0 Then sh.Run "http://127.0.0.1:8100/"   ' no browser at sign-in (argument given)
