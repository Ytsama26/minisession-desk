"""JSON persistence for ONE server process. Keep check + update inside transaction()."""
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from threading import RLock

from data_integrity import validate_data


class StorageError(Exception):
    """Invalid storage is reported, never silently replaced with empty data."""


class JsonStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = RLock()
        with self.lock:
            if not self.path.exists():
                self._save({"users": [], "events": [], "slots": [], "bookings": []})

    def _load(self):
        try:
            with self.path.open(encoding="utf-8") as source:
                data = json.load(source)
            validate_data(data)
            return data
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
            raise StorageError("The data file could not be read.") from error

    def _save(self, data):
        temporary = None
        try:
            validate_data(data)
            # Same directory means os.replace can atomically replace the old file.
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.path.parent,
                prefix="store-", suffix=".tmp", delete=False
            ) as target:
                temporary = target.name
                json.dump(data, target, indent=2, ensure_ascii=False)
                target.flush()
                os.fsync(target.fileno())
            os.replace(temporary, self.path)
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
            raise StorageError("The data file could not be saved.") from error
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def read(self):
        with self.lock:
            return self._load()

    @contextmanager
    def transaction(self):
        # Reload under the lock; a second booking sees the first booking's update.
        with self.lock:
            data = self._load()
            yield data
            # An exception inside the with-block skips this write.
            self._save(data)
