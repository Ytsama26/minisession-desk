"""Local-only runner. No hard-coded secret, no debugger, one process."""
import os
import secrets
from pathlib import Path
from app import create_app


def local_secret():
    path = Path(__file__).parent / "instance" / "session-key"
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return path.read_text().strip()
    key = secrets.token_hex(32)
    with os.fdopen(descriptor, "w") as target:
        target.write(key)
    return key


if __name__ == "__main__":
    if not os.environ.get("SECRET_KEY"):
        os.environ["SECRET_KEY"] = local_secret()
        print("Using a private local key so saved email connections survive restarts.")
    app = create_app()
    print("Open http://127.0.0.1:5000 in your browser. Press Ctrl+C to stop.")
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False, threaded=True)
