"""Chia sẻ một ảnh chứng nhận qua LAN, chỉ trong phiên mở chứng nhận."""
import ipaddress
import secrets
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .certificates import certificate_png


def local_ipv4():
    """Ưu tiên IP nội bộ của tuyến mạng hiện tại, không gửi dữ liệu ra ngoài."""
    addresses = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            # UDP connect chỉ chọn tuyến cục bộ; không gửi gói tin.
            s.connect(("192.0.2.1", 9))
            addresses.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        addresses.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    private_ranges = tuple(ipaddress.ip_network(net) for net in
                           ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"))
    for addr in addresses:
        if any(ipaddress.ip_address(addr) in net for net in private_ranges):
            return addr
    return "127.0.0.1"


class CertificateShare:
    def __init__(self, record, host=None):
        self.host = host or local_ipv4()
        self.closed = False
        self.path = "/" + secrets.token_urlsafe(24) + "/chung-nhan.png"
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                if outer.closed or self.path != outer.path:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(outer.image)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                try:
                    self.wfile.write(outer.image)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        class Server(ThreadingHTTPServer):
            daemon_threads = True

        self.server = Server((self.host, 0), Handler)
        self.url = f"http://{self.host}:{self.server.server_port}{self.path}"
        try:
            self.image = certificate_png(record, self.url)
        except BaseException:
            self.server.server_close()
            raise
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       kwargs={"poll_interval": 0.1}, daemon=True)
        self.thread.start()

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=1)
