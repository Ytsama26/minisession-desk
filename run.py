"""Local-only runner. No hard-coded secret, no debugger, one process."""
import os
import secrets
from app import create_app

if __name__ == "__main__":
    if not os.environ.get("SECRET_KEY"):
        os.environ["SECRET_KEY"] = secrets.token_hex(32)
        print("Using a temporary local session key. Restarting signs users out; saved data stays.")
    app = create_app()
    print("Open http://127.0.0.1:5000 in your browser. Press Ctrl+C to stop.")
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False, threaded=True)
