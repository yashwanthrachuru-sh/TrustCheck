"""Test setup: use a temporary database, never the real one.

This file is imported by pytest before the tests, so the environment
variables are set before `backend.config` is loaded.
"""

import os
import tempfile

_TMP_DIR = tempfile.mkdtemp(prefix="trustcheck-tests-")
os.environ["TRUSTCHECK_DB_PATH"] = os.path.join(_TMP_DIR, "test.db")
os.environ["TRUSTCHECK_SECRET_KEY"] = "test-secret-key"
