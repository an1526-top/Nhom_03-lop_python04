import unittest
from io import BytesIO
from urllib.request import build_opener, ProxyHandler
from urllib.error import HTTPError, URLError

from src import certificates
from src.certificate_share import CertificateShare


class CertificateShareTests(unittest.TestCase):
    def setUp(self):
        self.record = dict(certificate_id='GCN-TEST', application_id='DEMO123',
                           student_id='SV0001', student_name='Nguyễn Văn Minh',
                           class_name='12DHTMĐT01', scholarship_code='HB01',
                           scholarship_name='Học bổng khuyến khích học tập',
                           fund=5000000, issued_date='2026-12-17')

    def test_png_and_temporary_link(self):
        from PIL import Image
        server = CertificateShare(self.record, host="127.0.0.1")
        opener = build_opener(ProxyHandler({}))
        try:
            with opener.open(server.url, timeout=3) as response:
                self.assertEqual(response.headers.get_content_type(), "image/png")
                self.assertEqual(response.headers["Cache-Control"], "no-store")
                self.assertEqual(response.read(), server.image)
            im = Image.open(BytesIO(server.image))
            self.assertEqual(im.size, (1600,1120))
            im.verify()
            with self.assertRaises(HTTPError) as caught:
                opener.open(server.url.replace(server.path, "/data/users.json"), timeout=3)
            self.assertEqual(caught.exception.code, 404)
            self.assertTrue(certificates.qr_matrix(server.url))
        finally:
            server.close()
        with self.assertRaises(URLError):
            opener.open(server.url, timeout=3)

if __name__ == '__main__':
    unittest.main()
