import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import storage
from src.models import GROUPS, scholarship_from_dict
from src.services import ScholarshipService, BusinessError

class GroupTests(unittest.TestCase):
    def test_group_only_and_individual_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch.multiple(storage, DATA_DIR=folder, SCHOLARSHIPS_FILE=folder/'sch.json', APPLICATIONS_FILE=folder/'app.json'):
                svc = ScholarshipService()
                self.assertEqual(svc.classification_rows(), [])
                group = list(GROUPS)[1]
                for code, slots in [('A', 10), ('B', 20)]:
                    svc.add_scholarship(code, 'Same name', 100, 8, slots, '2099-01-01', group=group)
                self.assertEqual([r[2] for r in svc.classification_rows()], ["0/10", "0/20"])
                svc.update_scholarship('A', name='New name', slots=15, group=list(GROUPS)[0])
                svc = ScholarshipService()
                self.assertEqual(svc.classification_rows()[0][:3], (list(GROUPS)[0], 'New name', '0/15'))
                svc.delete_scholarship('B')
                self.assertEqual(len(svc.classification_rows()), 1)
                with self.assertRaises(BusinessError):
                    svc.add_scholarship('C', 'Invalid', 100, 8, 1, '2099-01-01', group='Invalid')
    def test_old_group_mapping(self):
        s = scholarship_from_dict(dict(code='A',name='Old',fund=100,min_gpa=8,total_slots=10,deadline='2099-01-01',category='Nghiên cứu khoa học'))
        self.assertEqual(s.group,list(GROUPS)[2])
        self.assertAlmostEqual(s.calculate_score(8,100),86)
