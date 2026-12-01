import os
import sqlite3
import tempfile
import unittest

import db.dbhelper as dbhelper


class TestDbhelper(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.join(tempfile.mkdtemp(), 'test.db')
        self.old_db = dbhelper.database
        dbhelper.database = self.tmp
        conn = sqlite3.connect(self.tmp)
        conn.execute("""CREATE TABLE devfest (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idno VARCHAR(10) UNIQUE NOT NULL,
            lastname VARCHAR(50) NOT NULL,
            firstname VARCHAR(50) NOT NULL,
            contact_no VARCHAR(20) NOT NULL,
            age INTEGER NOT NULL,
            role VARCHAR(20) NOT NULL CHECK (role IN ('speaker','volunteer','participant')),
            image VARCHAR(100)
        )""")
        conn.commit()
        conn.close()

    def tearDown(self):
        dbhelper.database = self.old_db

    def _add(self, idno, lastname, firstname, role, age=30):
        return dbhelper.addrecord('devfest', idno=idno, lastname=lastname, firstname=firstname,
                                  contact_no='09171234567', age=age, role=role, image=None)

    def test_add_get_update_delete(self):
        self.assertTrue(self._add('1', 'Dela Cruz', 'Juan', 'speaker'))
        rows = dbhelper.getrecord('devfest', idno='1')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['lastname'], 'Dela Cruz')
        self.assertEqual(len(dbhelper.getall('devfest')), 1)

        self.assertTrue(dbhelper.updaterecord('devfest', id=rows[0]['id'], lastname='Santos'))
        self.assertEqual(dbhelper.getrecord('devfest', idno='1')[0]['lastname'], 'Santos')

        self.assertTrue(dbhelper.deleterecord('devfest', idno='1'))
        self.assertEqual(dbhelper.getrecord('devfest', idno='1'), [])

    def test_parameterized_query_safe(self):
        self._add('1', 'A', 'B', 'speaker')
        self.assertEqual(dbhelper.getrecord('devfest', idno="1' OR '1'='1"), [])

    def test_role_sort_order(self):
        self._add('1', 'Zed', 'P', 'participant')
        self._add('2', 'Amy', 'S', 'speaker')
        self._add('3', 'Kim', 'V', 'volunteer')
        ordered = [r['role'] for r in dbhelper.get_attendees(sort_key='role_priority')]
        self.assertEqual(ordered, ['speaker', 'volunteer', 'participant'])

    def test_role_filter(self):
        self._add('1', 'A', 'B', 'speaker')
        self._add('2', 'C', 'D', 'participant')
        rows = dbhelper.get_attendees(role_filter='speaker')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['role'], 'speaker')

    def test_sort_key_whitelist_blocks_injection(self):
        self._add('1', 'A', 'B', 'speaker')
        malicious = dbhelper.get_attendees(sort_key='id; DROP TABLE devfest')
        self.assertEqual(len(malicious), 1)
        self.assertEqual(len(dbhelper.getall('devfest')), 1)

    def test_unknown_role_filter_returns_all(self):
        self._add('1', 'A', 'B', 'speaker')
        self.assertEqual(len(dbhelper.get_attendees(role_filter='nope')), 1)


if __name__ == '__main__':
    unittest.main()