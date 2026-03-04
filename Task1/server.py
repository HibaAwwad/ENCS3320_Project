import socket
import os
import urllib.parse

HOST = 'localhost'
PORT = 5722
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONTENT_TYPES = {
    '.html': 'text/html',
    '.css': 'text/css',
    '.js': 'application/javascript',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif'
}

def get_content_type(file_path):
    ext = os.path.splitext(file_path)[1]
    return CONTENT_TYPES.get(ext, 'application/octet-stream')

def http_response(status_code, body, content_type='text/html; charset=utf-8'):
    reasons = {200: "OK", 403: "Forbidden", 404: "Not Found"}
    reason = reasons.get(status_code, "OK")
    response = f"HTTP/1.1 {status_code} {reason}\r\n"
    response += f"Content-Type: {content_type}\r\n"
    response += f"Content-Length: {len(body)}\r\n"
    response += "Connection: close\r\n\r\n"
    return response.encode() + body

def safe_path_join(base, requested):
    requested = urllib.parse.unquote(requested)
    requested = requested.lstrip('/')
    normalized = os.path.normpath(os.path.join(base, requested))
    if not normalized.startswith(base):
        return None
    return normalized

def serve_file(file_path, client_addr, lang='en'):
    if file_path is None or not os.path.isfile(file_path):
        if lang == 'ar':
            body = f"<html><head><title>خطأ 404</title></head><body><h1 style='color:red;'>الملف غير موجود.</h1><p>العميل: {client_addr[0]}:{client_addr[1]}</p></body></html>".encode('utf-8')
        else:
            body = f"<html><head><title>Error 404</title></head><body><h1 style='color:red;'>The file is not found.</h1><p>Client: {client_addr[0]}:{client_addr[1]}</p></body></html>".encode('utf-8')
        return http_response(404, body)
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        content_type = get_content_type(file_path)
        if content_type.startswith('text/html') or content_type.startswith('text/css'):
            content_type += '; charset=utf-8'
        return http_response(200, content, content_type)
    except Exception as e:
        body = f"<h1>500 Internal Server Error</h1><p>{str(e)}</p>".encode('utf-8')
        return http_response(500, body)

def handle_request(request, client_addr):
    lines = request.splitlines()
    if not lines:
        return b""
    request_line = lines[0]
    parts = request_line.split()
    if len(parts) < 3:
        return http_response(400, b"<h1>400 Bad Request</h1>")
    method, path, _ = parts
    parsed = urllib.parse.urlparse(path)
    route = parsed.path
    lang = 'en'
    if '_ar.html' in route or route.startswith('/ar'):
        lang = 'ar'
    elif '_en.html' in route or route in ['/', '/index.html', '/main_en.html', '/en']:
        lang = 'en'
    query_params = urllib.parse.parse_qs(parsed.query)
    if "file" in query_params:
        requested_file = query_params["file"][0]
        if "private" in requested_file.lower():
            if lang == 'ar':
                body = "<html><head><title>خطأ 403</title></head><body><h1 style='color:red;'>تم رفض الوصول – هذا الملف خاص.</h1></body></html>".encode('utf-8')
            else:
                body = "<html><head><title> eror 403</title></head><body><h1 style='color:red;'>Access Denied – This file is private.</h1></body></html>".encode('utf-8')
            return http_response(403, body)
        ext = os.path.splitext(requested_file)[1].lower()
        if ext in ['.html']:
            file_path = safe_path_join(BASE_DIR, 'html/' + requested_file)
        elif ext in ['.css']:
            file_path = safe_path_join(BASE_DIR, 'css/' + requested_file)
        elif ext in ['.png', '.jpg', '.jpeg', '.gif']:
            if requested_file.startswith('imgs/'):
                file_path = safe_path_join(BASE_DIR, requested_file)
            else:
                file_path = safe_path_join(BASE_DIR, 'imgs/' + requested_file)
        else:
            file_path = safe_path_join(BASE_DIR, requested_file)
    else:
        ext = os.path.splitext(route)[1].lower()
        if route in ['/', '/index.html', '/main_en.html', '/en']:
            file_path = safe_path_join(BASE_DIR, 'html/main_en.html')
            lang = 'en'
        elif route in ['/ar', '/main_ar.html']:
            file_path = safe_path_join(BASE_DIR, 'html/main_ar.html')
            lang = 'ar'
        elif ext in ['.html']:
            file_path = safe_path_join(BASE_DIR, 'html/' + route.lstrip('/'))
        elif ext in ['.css']:
            file_path = safe_path_join(BASE_DIR, 'css/' + route.lstrip('/'))
        elif ext in ['.png', '.jpg', '.jpeg', '.gif']:
            if route.startswith('/imgs/'):
                file_path = safe_path_join(BASE_DIR, route.lstrip('/'))
            else:
                file_path = safe_path_join(BASE_DIR, 'imgs/' + route.lstrip('/'))
        else:
            file_path = safe_path_join(BASE_DIR, route.lstrip('/'))
    response = serve_file(file_path, client_addr, lang)
    status_line = response.decode(errors="ignore").splitlines()[0]
    status_code = status_line.split()[1]
    print(f"Client {client_addr[0]}:{client_addr[1]} requested {route} -> Status {status_code}")
    return response

def start_server():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.bind((HOST, PORT))
        server_socket.listen(5)
        print(f"Server running on http://{HOST}:{PORT}/")
        while True:
            client_conn, client_addr = server_socket.accept()
            with client_conn:
                data = b""
                while True:
                    chunk = client_conn.recv(1024)
                    if not chunk:
                        break
                    data += chunk
                    if b"\r\n\r\n" in data:
                        break
                try:
                    request = data.decode(errors="ignore")
                except:
                    request = ""
                response = handle_request(request, client_addr)
                client_conn.sendall(response)

if __name__ == "__main__":
    start_server()
