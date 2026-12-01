import os
import tempfile

os.environ.setdefault('SECRET_KEY', 'test-secret')
os.environ.setdefault('DEVFEST_DB', os.path.join(tempfile.mkdtemp(prefix='devfest_test_'), 'test.db'))