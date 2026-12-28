# Shows Dead Air at http://localhost:8791 on this computer only. Close it from Task Manager (python.exe) or restart the PC.
import http.server,os
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.js':'text/javascript','.webp':'image/webp','.json':'application/json'}
    def end_headers(s): s.send_header('Cache-Control','no-cache'); super().end_headers()
    def log_message(s,*a): pass
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'site')); http.server.ThreadingHTTPServer(('127.0.0.1',8791),H).serve_forever()
