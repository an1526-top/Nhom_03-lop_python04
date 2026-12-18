import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from src.services import ScholarshipService, BusinessError
from src import storage

class ScholarshipServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.sch_file = Path(self.temp.name) / "scholarships.json"
        self.app_file = Path(self.temp.name) / "applications.json"
        self.sch_file.write_text("[]", encoding="utf-8")
        self.app_file.write_text("[]", encoding="utf-8")
        self.p1 = patch.object(storage, "SCHOLARSHIPS_FILE", self.sch_file)
        self.p2 = patch.object(storage, "APPLICATIONS_FILE", self.app_file)
        self.p3 = patch.object(storage, "DATA_DIR", Path(self.temp.name))
        self.p1.start(); self.p2.start(); self.p3.start()
        self.proof = Path(self.temp.name) / "proof.pdf"
        self.proof.write_bytes(b"%PDF-test")
        self.image_proof = Path(self.temp.name) / "proof.png"
        from PIL import Image
        Image.new("RGB",(2,2),"white").save(self.image_proof)
        self.svc = ScholarshipService()
        self.svc.add_scholarship("HB01", "Học bổng thành tích", 5000000, 3.2, 1, "2099-12-31", "Khuyến khích học tập")

    def tearDown(self):
        self.p1.stop(); self.p2.stop(); self.p3.stop()
        self.temp.cleanup()

    def test_evidence_required(self):
        for proof in ("", str(Path(self.temp.name) / "missing.pdf")):
            with self.assertRaises(BusinessError):
                self.svc.submit_application("SV001", "Student", 8, "HB01", evidence_path=proof)
        empty = Path(self.temp.name) / "empty.pdf"
        empty.touch()
        with self.assertRaises(BusinessError):
            self.svc.submit_application("SV001", "Student", 8, "HB01", evidence_path=str(empty))
        self.assertEqual(len(self.svc.applications), 0)

    def test_submit_and_approve_decreases_available_slots(self):
        app = self.svc.submit_application("SV001", "Nguyen Van A", 3.5, "HB01", evidence_path=str(self.proof))
        self.svc.review_application(app.application_id, True)
        self.assertEqual(self.svc.get_scholarship("HB01").available_slots, 0)

    def test_reject_duplicate_pending_application(self):
        self.svc.submit_application("SV001", "Nguyen Van A", 3.5, "HB01", evidence_path=str(self.proof))
        with self.assertRaises(BusinessError):
            self.svc.submit_application("SV001", "Nguyen Van A", 3.5, "HB01", evidence_path=str(self.proof))

    def test_application_score_uses_default_weighted_formula(self):
        app = self.svc.submit_application("SV002", "Nguyen Van B", 8.0, "HB01", 80, evidence_path=str(self.proof))
        self.assertAlmostEqual(self.svc.application_score(app), 80.0)

    def test_talent_scholarship_uses_polymorphic_score_formula(self):
        self.svc.add_scholarship(
            "HB02", "Hoc bong tai nang", 5000000, 3.0, 2,
            "2099-12-31", "Tài năng - năng khiếu"
        )
        app = self.svc.submit_application("SV003", "Nguyen Van C", 8.0, "HB02", 100, evidence_path=str(self.image_proof))
        # Học bổng tài năng dùng trọng số GPA 50%, ĐRL 50%.
        self.assertAlmostEqual(self.svc.application_score(app), 90.0)

    def test_application_filter_by_eligibility(self):
        from src.models import Application
        eligible = self.svc.submit_application("SV006", "Student F", 8.0, "HB01", 90, evidence_path=str(self.proof))
        ineligible = Application("TEST0001", "SV007", "Student G", 2.0, "HB01", 50)
        self.svc.applications.append(ineligible)
        self.assertIn(eligible, self.svc.filter_applications("HB01", eligibility="Đủ điều kiện"))
        self.assertIn(ineligible, self.svc.filter_applications("HB01", eligibility="Không đủ điều kiện"))

    def test_applications_are_sorted_by_weighted_score(self):
        # HB01 dùng GPA 70%, ĐRL 30%.
        lower_gpa = self.svc.submit_application("SV004", "Student D", 8.0, "HB01", 100, evidence_path=str(self.proof))
        higher_gpa = self.svc.submit_application("SV005", "Student E", 9.0, "HB01", 70, evidence_path=str(self.proof))
        ranked = self.svc.list_applications("HB01", "Chờ duyệt")
        self.assertEqual(ranked[0].application_id, lower_gpa.application_id)
        self.assertEqual(ranked[1].application_id, higher_gpa.application_id)

if __name__ == "__main__":
    unittest.main()
