import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import certificates, storage
from src.models import Application, Scholarship
from src.services import ScholarshipService, BusinessError


class CertificateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        folder = Path(self.tmp.name)
        patcher = patch.multiple(storage, DATA_DIR=folder,
                                SCHOLARSHIPS_FILE=folder/'scholarships.json',
                                APPLICATIONS_FILE=folder/'applications.json')
        patcher.start()
        self.addCleanup(patcher.stop)
        self.service = ScholarshipService()
        self.service.scholarships = [
            Scholarship('HB01', 'Học bổng xuất sắc', 5000000, 8, 10, '2099-01-01')
        ]
        self.service.applications = [
            Application('A001', 'SV01', 'Nguyễn Văn A', 9, 'HB01', status='Đã duyệt'),
            Application('A002', 'SV01', 'Nguyễn Văn A', 9, 'HB01', status='Chờ duyệt'),
            Application('A003', 'SV01', 'Nguyễn Văn A', 9, 'HB01', status='Từ chối'),
        ]

    def test_only_approved_and_owned(self):
        for app, sid in [('A001','SV02'), ('A002','SV01'), ('A003','SV01'), ('X','SV01')]:
            with self.assertRaises(BusinessError):
                certificates.issue_certificate(self.service, app, sid)
        self.assertFalse((storage.DATA_DIR/'certificates.json').exists())

    def test_stable_certificate_and_qr(self):
        a = certificates.issue_certificate(self.service, 'A001', 'SV01')
        self.service.scholarships[0].fund = 1
        b = certificates.issue_certificate(self.service, 'A001', 'sv01')
        self.assertEqual(a, b)
        self.assertEqual(len(storage._read(storage.DATA_DIR/'certificates.json')), 1)
        self.assertIn('Nguyễn Văn A', certificates.qr_text(a))
        self.assertIn('5.000.000 VNĐ', certificates.qr_text(a))
        self.assertTrue(certificates.qr_png(certificates.qr_matrix(a)).startswith(b'\x89PNG\r\n\x1a\n'))

    def test_pdf_when_available(self):
        try:
            import reportlab
        except ImportError:
            self.skipTest('ReportLab optional')
        r = certificates.issue_certificate(self.service, 'A001', 'SV01')
        p = storage.DATA_DIR/'certificate.pdf'
        certificates.export_pdf(r, p)
        self.assertTrue(p.read_bytes().startswith(b'%PDF-'))


if __name__ == '__main__':
    unittest.main()
