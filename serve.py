"""Optional single-process server; configure SECRET_KEY and HTTPS before deployment."""
import os
from waitress import serve
from app import create_app

if __name__ == "__main__":
    serve(create_app(), host=os.environ.get("HOST", "127.0.0.1"),
          port=int(os.environ.get("PORT", "5000")), threads=4,
          url_scheme=os.environ.get("URL_SCHEME", "http"))
