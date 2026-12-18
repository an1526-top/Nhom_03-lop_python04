import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from src import auth, storage, email_sender
from src.models import GROUPS, Application
from src.services import ScholarshipService, BusinessError
from src.validation import validate_student_id


class NewRulesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        folder = Path(self.tmp.name)
        p = patch.multiple(storage, DATA_DIR=folder,
                           SCHOLARSHIPS_FILE=folder/"sch.json",
                           APPLICATIONS_FILE=folder/"apps.json")
        p.start(); self.addCleanup(p.stop)
        p = patch.multiple(auth, DATA_DIR=folder, USERS_FILE=folder/"users.json",
                           _OTP_SESSIONS={}, _OTP_PENDING=set())
        p.start(); self.addCleanup(p.stop)
        self.svc = ScholarshipService()
        self.img = folder/"evidence.png"
        Image.new("RGB",(4,4),"white").save(self.img)
        self.pdf = folder/"proof.pdf"
        self.pdf.write_bytes(b"%PDF-demo")

    def test_mssv_strict(self):
        for valid in ("SV000", "SV001", "SV999"):
            self.assertEqual(validate_student_id(valid), valid)
        for invalid in ("SV12", "SV1234", "sv001", "AB123", "SV1A2", "SV１２３", "2044230156", ""):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                auth.register("student1","secret1","Student",invalid,"test@example.com")
        self.svc.add_scholarship("A","General",10,0,2,"2099-01-01",group=list(GROUPS)[0])
        with self.assertRaises(BusinessError):
            self.svc.submit_application("SV01","Student",8,"A",80,evidence_path=self.img)

    def test_budget_per_scholarship_actual_approved_only(self):
        for code in ("A", "B"):
            self.svc.add_scholarship(code,"Same name",3000000,0,3,"2099-01-01",group=list(GROUPS)[0])
        approved = self.svc.submit_application("SV001","A",8,"A",80,evidence_path=self.img)
        rejected = self.svc.submit_application("SV002","B",8,"A",80,evidence_path=self.img)
        self.svc.submit_application("SV003","C",8,"A",80,evidence_path=self.img)
        self.svc.review_application(approved.application_id,True)
        self.svc.review_application(rejected.application_id,False)
        self.assertEqual(self.svc.available_budget("A"),6000000)
        self.assertEqual(self.svc.available_budget("B"),9000000)
        rows = self.svc.classification_rows()
        self.assertEqual([r[2] for r in rows], ["1/3", "0/3"])
        self.assertEqual([r[-2] for r in rows], ["9.000.000 VNĐ", "9.000.000 VNĐ"])
        self.assertEqual([r[-1] for r in rows], ["6.000.000 VNĐ", "9.000.000 VNĐ"])
        self.assertEqual(ScholarshipService().available_budget("A"),6000000)

    def test_special_images(self):
        rules = [
            ("A","Học bổng Vượt khó",1,"cận nghèo"),
            ("B","Học bổng Hỗ trợ khẩn cấp",1,"bệnh viện"),
            ("C","Học bổng tài năng",2,"cấp khoa"),
        ]
        for code,name,group,expected in rules:
            s = self.svc.add_scholarship(code,name,100,0,3,"2099-01-01",group=list(GROUPS)[group])
            self.assertIn(expected,s.evidence_details[1])
            with self.assertRaises(BusinessError):
                self.svc.submit_application("SV001","Student",8,code,80,evidence_path=self.pdf)
            self.svc.submit_application("SV001","Student",8,code,80,evidence_paths=[self.pdf,self.img])
        stem = self.svc.add_scholarship("D","Học bổng Nữ sinh ngành STEM",100,0,3,"2099-01-01",group=list(GROUPS)[3])
        self.assertIn("STEM",stem.evidence_details[1])
        with self.assertRaises(BusinessError):
            self.svc.submit_application("SV001","Student",8,"D",80,evidence_path=self.pdf)
        self.svc.submit_application("SV001","Student",8,"D",80,evidence_paths=[self.pdf,self.img])
        base = "Cần cung cấp minh chứng kết quả học tập và rèn luyện."
        for s in self.svc.scholarships:
            self.assertTrue(s.evidence_details[1].startswith(base + " Kèm ảnh giấy chứng nhận"))
        general = self.svc.add_scholarship("E","Học bổng Khuyến khích học tập",100,0,3,"2099-01-01",group=list(GROUPS)[0])
        self.assertEqual(general.evidence_details[1],base)
        self.assertFalse(general.has_special_evidence)

    def test_otp_failure_then_success_and_no_code_return(self):
        auth.register("student1","secret1","Student","SV001","test@example.com")
        with patch.object(auth,"send_otp_email",side_effect=RuntimeError("SMTP failed")):
            with self.assertRaises(RuntimeError):
                auth.send_password_reset_otp("test@example.com")
        self.assertNotIn("test@example.com",auth._OTP_SESSIONS)
        with patch.object(auth,"send_otp_email") as send:
            self.assertIsNone(auth.send_password_reset_otp("test@example.com"))
            code=send.call_args.args[1]
            self.assertRegex(code,r"^[0-9]{6}$")
            with self.assertRaises(ValueError):
                auth.send_password_reset_otp("test@example.com")
            with self.assertRaises(ValueError):
                auth.reset_password_with_otp("test@example.com","not a code","new123")
            auth.reset_password_with_otp("test@example.com",code,"new123")
            self.assertIsNotNone(auth.login("student1","new123"))
            with self.assertRaises(ValueError):
                auth.reset_password_with_otp("test@example.com",code,"again123")
            with self.assertRaises(ValueError):
                auth.send_password_reset_otp("unknown@example.com")
            self.assertEqual(send.call_count,1)

    def test_smtp_message_is_sent_to_registered_recipient(self):
        with patch.object(email_sender,"get_credentials",return_value=("sender@gmail.com","x"*16)), \
             patch.object(email_sender.smtplib,"SMTP_SSL") as smtp:
            connection=smtp.return_value.__enter__.return_value
            connection.send_message.return_value={}
            email_sender.send_otp_email("test@example.com","123456")
            smtp.assert_called_once()
            self.assertEqual(smtp.call_args.args[:2],("smtp.gmail.com",465))
            connection.login.assert_called_once_with("sender@gmail.com","x"*16)
            msg=connection.send_message.call_args.args[0]
            self.assertEqual(msg["To"],"test@example.com")
            self.assertIn("123456",msg.get_content())


if __name__ == "__main__":
    unittest.main()
