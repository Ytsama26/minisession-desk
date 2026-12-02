# Deployment instructions

Prepared December 1, 2026. A live URL has not been supplied or verified. The course scope requires a live application; a local build alone does not satisfy it.

Use one service instance, one Waitress process, HTTPS at the host proxy and a persistent writable directory. The JSON lock does not coordinate multiple processes. Run `python serve.py` publicly, not the development runner. Retain JSON storage as required by the course.

| Setting | Production value |
| --- | --- |
| Build command | `pip install -r requirements.txt` |
| Start command | `python serve.py` |
| `HOST` | `0.0.0.0` on the managed host |
| `PORT` | Host-provided value |
| `SECRET_KEY` | Random secret in the host environment, never source control |
| `DATA_PATH` | `/var/data/minisession/data.json` on persistent storage |
| `COOKIE_SECURE` | `1` |
| `URL_SCHEME` | `https` behind the HTTPS-only host proxy |
| `TRUSTED_HOSTS` | Exact deployed hostname, no scheme or path; comma-separated if multiple |
| Health check | `/health` |
| Replicas / workers | One process, one service instance |

Generate a secret locally with `python -c "import secrets; print(secrets.token_hex(32))"` and put it only in host secret settings. `.env.example` is a reference; the app does not automatically load it.

## Render option

Render is a documented option, not a selected or purchased service. Persistent disks require paid compute. Check current pricing before choosing a plan. Free web services lose local file changes on restart/redeploy and are unsuitable for this JSON-backed submission.

1. Connect a Python web service to https://github.com/Ytsama26/minisession-desk.
2. Select Python 3.12 and use the build/start commands above. Keep one service instance.
3. Attach a persistent disk at `/var/data` and set `DATA_PATH` as above.
4. Set the permanent secret, HTTPS/cookie settings and deployed hostname. Use the platform's `PORT`.
5. Deploy, verify HTTPS and `/health`, then create a fictional event and booking.
6. Restart/redeploy. Sign in again and confirm the records remain and the copied public URL uses HTTPS.
7. Test address lookup from the deployed server; outbound HTTPS to Photon and OSRM must work. Unknown addresses must fail gracefully.
8. Test a stale duplicate booking, another owner's forbidden access and public privacy. Record the URL and results in the submission checklist/report.
9. Keep regular private off-host backups. No paid service was provisioned in this audit.

## Portable container

The Dockerfile uses Python 3.12 and a non-root user. Build with `docker build -t minisession-desk .`. Run one container with a persistent volume mounted at `/var/data/minisession`, a secret environment variable and the settings above. Ensure the mounted path is writable by the container user. Expose it through an HTTPS proxy. The image has not been built in this workspace; verify it on the chosen host.

## Official documentation checked December 1, 2026

- https://render.com/docs/web-services
- https://render.com/docs/disks
- https://render.com/docs/free
- https://flask.palletsprojects.com/en/stable/deploying/waitress/

These instructions prepare deployment; they are not evidence that a public site exists.
