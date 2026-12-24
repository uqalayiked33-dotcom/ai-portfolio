import os
import sys
import json
import urllib.parse
import mimetypes
import socket
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler

# 根目录设为 ~/Desktop/乐队
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, APP_DIR)
from build_catalog import scan_all

def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'

class BandScoreHandler(BaseHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)

        # 忽略 favicon 请求
        if path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
            return

        # 1. 首页路由
        if path == '/' or path == '/index.html':
            self.serve_file(os.path.join(APP_DIR, 'index.html'))
            return

        # 2. API: 获取歌谱目录
        if path == '/api/catalog':
            catalog = scan_all()
            data = json.dumps(catalog, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        # 3. 静态文件路由
        if path.startswith('/app/'):
            file_path = os.path.join(APP_DIR, path[5:].lstrip('/'))
        else:
            file_path = os.path.join(BASE_DIR, path.lstrip('/'))

        if os.path.isfile(file_path):
            self.serve_file(file_path)
        else:
            self.send_error(404, f"File not found: {path}")

    def serve_file(self, file_path):
        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type:
            mime_type = 'application/octet-stream'

        file_size = os.path.getsize(file_path)
        range_header = self.headers.get('Range')

        # 支持 HTTP 206 Partial Content
        if range_header and range_header.startswith('bytes='):
            try:
                ranges = range_header[6:].split('-')
                start = int(ranges[0]) if ranges[0] else 0
                end = int(ranges[1]) if ranges[1] else file_size - 1
                if start >= file_size:
                    self.send_error(416, "Requested Range Not Satisfiable")
                    return
                end = min(end, file_size - 1)
                content_len = end - start + 1

                self.send_response(206)
                self.send_header('Content-Type', mime_type)
                self.send_header('Content-Range', f'bytes {start}-{end}/{file_size}')
                self.send_header('Content-Length', str(content_len))
                self.send_header('Accept-Ranges', 'bytes')
                self.end_headers()

                with open(file_path, 'rb') as f:
                    f.seek(start)
                    self.wfile.write(f.read(content_len))
                return
            except Exception:
                pass

        try:
            self.send_response(200)
            self.send_header('Content-Type', mime_type)
            self.send_header('Content-Length', str(file_size))
            self.send_header('Accept-Ranges', 'bytes')
            self.end_headers()

            with open(file_path, 'rb') as f:
                while chunk := f.read(65536):
                    self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

def run(port=8080):
    for p in range(port, port + 20):
        try:
            server = HTTPServer(('0.0.0.0', p), BandScoreHandler)
            lan_ip = get_lan_ip()
            print("=" * 60)
            print("🎼 基督教会乐队专属歌谱系统已启动！")
            print("=" * 60)
            print(f"🖥️  电脑本机访问:   http://localhost:{p}")
            print(f"📱 手机/iPad排练: http://{lan_ip}:{p}")
            print("=" * 60)
            print("💡 提示：在同一个Wi-Fi下，乐队成员可用iPad直接打开上述网址看谱。")
            print("按 Ctrl+C 停止运行")
            
            try:
                webbrowser.open(f"http://localhost:{p}")
            except Exception:
                pass

            server.serve_forever()
            break
        except OSError:
            continue

if __name__ == '__main__':
    run()
