@echo off
setlocal
cd /d "%~dp0"

set "PY="
if exist "C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" (
  set "PY=C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
) else (
  for %%P in (python.exe py.exe) do (
    if not defined PY (
      where %%P >nul 2>&1 && set "PY=%%P"
    )
  )
)

if not defined PY (
  echo Could not find Python to start the local offline server.
  pause
  exit /b 1
)

echo Starting CPE 223 IC 7493 3D Breadboard Viewer (100%% Offline)...
echo Keep this window open while viewing. Press Ctrl+C or close this window to stop.
echo.

"%PY%" -c "import functools, http.server, socketserver, threading, webbrowser; h=functools.partial(http.server.SimpleHTTPRequestHandler, directory='.'); s=socketserver.TCPServer(('127.0.0.1', 0), h); url=f'http://127.0.0.1:{s.server_address[1]}/'; print('Open in browser:', url, flush=True); threading.Timer(0.6, lambda: webbrowser.open(url)).start(); s.serve_forever()"
