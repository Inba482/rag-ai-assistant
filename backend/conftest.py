import atexit
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

_TEST_TMP_DIR = tempfile.mkdtemp(prefix="rag_test_")
_TEST_DB_PATH = os.path.join(_TEST_TMP_DIR, "test_chat_history.db")
_TEST_UPLOAD_DIR = os.path.join(_TEST_TMP_DIR, "documents")
_TEST_VECTOR_DIR = os.path.join(_TEST_TMP_DIR, "vector_store")

os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
os.environ["UPLOAD_DIR"] = _TEST_UPLOAD_DIR
os.environ["VECTOR_DB_PATH"] = _TEST_VECTOR_DIR


def assert_isolated_test_environment():
    """Fail safely if tests are ever configured to touch production storage."""
    from app.core.config import settings

    if "chat_history.db" in settings.DATABASE_URL and "test_chat_history.db" not in settings.DATABASE_URL:
        raise RuntimeError(f"SAFETY ABORT: Test attempted to use production DATABASE_URL: {settings.DATABASE_URL}")
    if os.path.normpath(settings.UPLOAD_DIR) == os.path.normpath("app/data/documents"):
        raise RuntimeError(f"SAFETY ABORT: Test attempted to use production UPLOAD_DIR: {settings.UPLOAD_DIR}")
    if os.path.normpath(settings.VECTOR_DB_PATH) == os.path.normpath("app/data/vector_store"):
        raise RuntimeError(f"SAFETY ABORT: Test attempted to use production VECTOR_DB_PATH: {settings.VECTOR_DB_PATH}")


def _cleanup_test_dir():
    try:
        from app.db.database import engine
        engine.dispose()
    except Exception:
        pass
    shutil.rmtree(_TEST_TMP_DIR, ignore_errors=True)


atexit.register(_cleanup_test_dir)
assert_isolated_test_environment()
