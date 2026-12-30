"""Launch a local website preview that reads the workbook on each page load."""
import functools
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control","no-store")
        super().end_headers()
server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Handler,directory=str(ROOT)))
url=f"http://127.0.0.1:{server.server_port}/site/index.html"
print("Opening",url,flush=True)
print("Save changes to data/Research_Group.xlsx, then refresh the web page. Press Ctrl+C to stop.",flush=True)
threading.Timer(.4,lambda:webbrowser.open(url)).start()
try:server.serve_forever()
except KeyboardInterrupt:pass
finally:server.server_close()
