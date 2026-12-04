"""Encrypted sender credentials, separate from bookings and browser cookies."""
import base64
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from threading import RLock

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


class VaultError(Exception):
    pass


class EmailVault:
    def __init__(self, path, secret_key):
        self.path = Path(path)
        self.lock = RLock()
        # Domain-separated key; changing SECRET_KEY requires reconnecting senders.
        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
                   info=b"minisession-email-vault-v1").derive(secret_key.encode())
        self.cipher = Fernet(base64.urlsafe_b64encode(key))

    def _read(self):
        if not self.path.exists():
            return {"accounts": {}, "pending": {}, "flows": {}, "limits": {}, "legacy_imported": False}
        try:
            data = json.loads(self.cipher.decrypt(self.path.read_bytes()))
            if not isinstance(data, dict) or any(not isinstance(data.get(k), dict)
                    for k in ("accounts", "pending", "flows", "limits")):
                raise ValueError()
            return data
        except (OSError, ValueError, InvalidToken):
            raise VaultError("Email settings could not be read. Your booking data is unchanged.") from None

    def _save(self, data):
        temporary = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            encrypted = self.cipher.encrypt(json.dumps(data).encode())
            descriptor, temporary = tempfile.mkstemp(dir=self.path.parent, prefix="email-")
            with os.fdopen(descriptor, "wb") as target:
                target.write(encrypted)
                target.flush()
                os.fsync(target.fileno())
            os.chmod(temporary, 0o600)
            os.replace(temporary, self.path)
        except (OSError, ValueError):
            raise VaultError("Email settings could not be saved. Please try again later.") from None
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def read(self):
        with self.lock:
            return self._read()

    @contextmanager
    def transaction(self):
        with self.lock:
            data = self._read()
            yield data
            self._save(data)
