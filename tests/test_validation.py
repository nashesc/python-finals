import unittest

from app import valid_attendee, valid_name


class TestValidName(unittest.TestCase):
    def test_accepts_typical_names(self):
        for name in ('Juan', "Dela Cruz", 'Jean-Luc', "O'Brien", 'Maria Clara'):
            self.assertTrue(valid_name(name), name)

    def test_rejects_empty_digit_only_and_too_long(self):
        for name in ('', '   '.strip(), '12345', 'a' * 51, 'Juan!'):
            self.assertFalse(valid_name(name), repr(name))

    def test_requires_at_least_one_letter(self):
        self.assertFalse(valid_name('--'))


class TestValidAttendee(unittest.TestCase):
    def test_valid_record(self):
        self.assertTrue(valid_attendee('20260001', 'Dela Cruz', 'Juan', '09171234567', '22', 'speaker'))

    def test_contact_accepts_eleven_digits_starting_09(self):
        for contact in ('09171234567', '09000000000', '09999999999'):
            self.assertTrue(valid_attendee('1', 'X', 'Y', contact, '30', 'volunteer'), contact)

    def test_idno_must_be_digits_1_to_10(self):
        for idno in ('', 'abc', '12a4', '12345678901', '+123', '-1'):
            self.assertFalse(valid_attendee(idno, 'X', 'Y', '09171234567', '22', 'speaker'), idno)

    def test_age_range_and_digits(self):
        for age in ('9', '101', 'abc', '1a', '', '-5', '22.5'):
            self.assertFalse(valid_attendee('1', 'X', 'Y', '09171234567', age, 'speaker'), age)
        self.assertTrue(valid_attendee('1', 'X', 'Y', '09171234567', '10', 'speaker'))
        self.assertTrue(valid_attendee('1', 'X', 'Y', '09171234567', '100', 'speaker'))

    def test_contact_rejects_wrong_length_prefix_and_symbols(self):
        for contact in ('', '12345', '0917123456', '091712345678', '0917123456a',
                        '19171234567', '08171234567', '+639171234567', '0917-123-4567',
                        'call me', ' 09171234567'):
            self.assertFalse(valid_attendee('1', 'X', 'Y', contact, '22', 'speaker'), repr(contact))

    def test_role_whitelist_case_insensitive(self):
        self.assertTrue(valid_attendee('1', 'X', 'Y', '09171234567', '22', 'SPEAKER'))
        self.assertFalse(valid_attendee('1', 'X', 'Y', '09171234567', '22', 'organizer'))


if __name__ == '__main__':
    unittest.main()