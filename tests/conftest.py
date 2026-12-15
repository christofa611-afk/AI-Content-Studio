"""Isolate tests from application credentials and persistent state."""
import os
import tempfile
import shutil
import atexit

_test_data = tempfile.mkdtemp(prefix="studio-tests-")
os.environ["STUDIO_DATA_DIR"] = _test_data
os.environ["STUDIO_CONFIG_FILE"] = os.path.join(_test_data, "config.json")
os.environ["STUDIO_API_TOKEN"] = "test-suite-token"
os.environ["STUDIO_SECURE_COOKIES"] = "false"

# Existing integration tests intentionally exercise the retained legacy API.
# Production/default behaviour is tested separately in a clean subprocess
# with this opt-in removed.
os.environ["AI_CONTENT_STUDIO_ENABLE_LEGACY_LOCAL_RUNTIME"] = "true"

atexit.register(shutil.rmtree, _test_data, ignore_errors=True)
