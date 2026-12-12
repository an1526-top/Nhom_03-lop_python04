import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import storage, auth
from src.services import ScholarshipService, BusinessError
from src.models import GROUPS, TalentScholarship

class UpgradeTests(unittest.TestCase):
    def test_categories_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'data'; folder.mkdir()
            with patch.multiple(storage, DATA_DIR=folder,SCHOLARSHIPS_FILE=folder/'sch.json',APPLICATIONS_FILE=folder/'app.json'):
                svc=ScholarshipService()
                group=list(GROUPS)[2]
                svc.add_scholarship('X','Test',100,0,2,'2099-01-01','Loại mới',group=group)
                self.assertEqual(ScholarshipService().get_scholarship('X').group,group)
                with self.assertRaises(BusinessError):
                    svc.add_scholarship('Y','Test',100,0,2,'2099-01-01','loại mới',group=list(GROUPS)[0])
                svc.update_scholarship('X',category='Tài năng - năng khiếu',group=group)
                self.assertIsInstance(svc.get_scholarship('X'),TalentScholarship)
                source=Path(tmp)/'proof.pdf';source.write_bytes(b'%PDF-test')
                a=svc.submit_application('SV','Student',9,'X',90,evidence_path=str(source))
                source.unlink()
                self.assertEqual((Path(tmp)/a.evidence_path).read_bytes(),b'%PDF-test')
                self.assertEqual(ScholarshipService().applications[0].evidence_path,a.evidence_path)
    def test_otp_reset(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(auth,'USERS_FILE',Path(tmp)/'users.json'):
                auth.register('demo','old123','Demo','SV','demo@example.com')
                code=auth.send_password_reset_otp('demo@example.com')
                self.assertRegex(code,r'^\d{6}$')
                auth.reset_password_with_otp('demo@example.com',code,'new123')
                self.assertIsNotNone(auth.login('demo','new123'))
                with self.assertRaises(ValueError): auth.reset_password_with_otp('demo@example.com',code,'new456')
