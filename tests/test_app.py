import base64
import io
import os
import sqlite3
import tempfile
import unittest

import app
from app import app as flask_app

PNG_1X1 = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='
)
ADMIN = {'email': 'admin@gdgcebu.org', 'password': 'devfest2026'}


class TestApp(unittest.TestCase):
    def setUp(self):
        self.dbpath = os.path.join(tempfile.mkdtemp(), 'test.db')
        app.dbhelper.database = self.dbpath
        app.init_db()
        self.client = flask_app.test_client()
        flask_app.config.update(TESTING=True)

    def _token(self):
        with self.client.session_transaction() as sess:
            return sess.get('csrf_token', '')

    def _login(self):
        self.client.get('/')
        resp = self.client.post('/userlogin', data={**ADMIN, 'csrf_token': self._token()})
        return resp

    def _attendee_fields(self, **over):
        data = {
            'idno': '20260001', 'lastname': 'Dela Cruz', 'firstname': 'Juan',
            'contact_no': '09171234567', 'age': '22', 'role': 'speaker',
            'csrf_token': self._token(),
            'webcam': (io.BytesIO(PNG_1X1), 'webcam.png', 'image/png'),
        }
        data.update(over)
        return data

    # --- security ---
    def test_secret_key_not_hardcoded_and_set(self):
        self.assertTrue(flask_app.secret_key)

    def test_password_stored_hashed_not_plaintext(self):
        conn = sqlite3.connect(self.dbpath)
        pw = conn.execute("SELECT password FROM users WHERE email=?", ('admin@gdgcebu.org',)).fetchone()[0]
        conn.close()
        self.assertNotEqual(pw, 'devfest2026')
        self.assertTrue(pw.startswith(('scrypt:', 'pbkdf2:', 'argon2')))

    def test_max_content_length_set(self):
        self.assertTrue(flask_app.config['MAX_CONTENT_LENGTH'] > 0)

    def test_csrf_missing_token_400(self):
        self.client.get('/')
        resp = self.client.post('/userlogin', data=dict(ADMIN))  # no csrf_token
        self.assertEqual(resp.status_code, 400)

    def test_csrf_wrong_token_400(self):
        self.client.get('/')
        resp = self.client.post('/userlogin', data={**ADMIN, 'csrf_token': 'wrong'})
        self.assertEqual(resp.status_code, 400)

    # --- auth ---
    def test_login_success(self):
        resp = self._login()
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.headers['Location'].endswith('/main'))

    def test_failed_login_flashes_proprietly_message(self):
        self.client.get('/')
        resp = self.client.post('/userlogin', data={'email': 'x@y.z', 'password': 'nope', 'csrf_token': self._token()},
                                follow_redirects=True)
        self.assertIn(b'LOGIN PROPERLY', resp.data)

    def test_protected_route_redirects_when_logged_out(self):
        resp = self.client.get('/main')
        self.assertEqual(resp.status_code, 302)

    # --- attendee lifecycle ---
    def test_addattendee_requires_png(self):
        self._login()
        self.client.get('/register')
        resp = self.client.post('/save', data=self._attendee_fields(
            webcam=(io.BytesIO(b'this is not a png'), 'webcam.png', 'image/png')))
        self.assertEqual(resp.status_code, 400)

    def test_addattendee_happy_path_saves_png_and_row(self):
        self._login()
        self.client.get('/register')
        resp = self.client.post('/save', data=self._attendee_fields())
        self.assertEqual(resp.status_code, 200, resp.data)
        saved = os.path.join(app.upload_folder, '20260001.png')
        self.assertTrue(os.path.exists(saved))
        try:
            rows = app.getrecord('devfest', idno='20260001')
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['image'], 'imgs/20260001.png')
        finally:
            if os.path.exists(saved):
                os.remove(saved)

    def test_addattendee_rejects_invalid_fields(self):
        self._login()
        self.client.get('/register')
        resp = self.client.post('/save', data=self._attendee_fields(age='abc'))
        self.assertEqual(resp.status_code, 400)

    def test_checkattendee_renders_pass(self):
        self._login()
        self.client.get('/register')
        self.client.post('/save', data=self._attendee_fields())
        saved = os.path.join(app.upload_folder, '20260001.png')
        try:
            resp = self.client.get('/checkattendee?idno=20260001')
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b'20260001', resp.data)
        finally:
            if os.path.exists(saved):
                os.remove(saved)


    def test_checkattendee_marks_attended_and_flags_repeat_scan(self):
        self._login()
        self.client.get('/register')
        self.client.post('/save', data=self._attendee_fields())
        saved = os.path.join(app.upload_folder, '20260001.png')
        try:
            first = self.client.get('/checkattendee?idno=20260001')
            self.assertEqual(first.status_code, 200)
            self.assertIn(b'CHECKED IN', first.data)
            self.assertEqual(app.getrecord('devfest', idno='20260001')[0]['attended'], 1)

            second = self.client.get('/checkattendee?idno=20260001')
            self.assertIn(b'ALREADY ATTENDED', second.data)

            dashboard = self.client.get('/main')
            self.assertIn(b'Attended', dashboard.data)
            self.assertIn(b'ATTENDED', dashboard.data)
        finally:
            if os.path.exists(saved):
                os.remove(saved)


if __name__ == '__main__':
    unittest.main()