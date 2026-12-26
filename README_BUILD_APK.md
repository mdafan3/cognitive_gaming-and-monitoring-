# SmritiCare APK

## Build the Android app

Open `android_studio_app` in Android Studio and allow Gradle sync to finish.
Choose **Build > Build Bundle(s) / APK(s) > Build APK(s)**. The debug APK is
created at `android_studio_app/app/build/outputs/apk/debug/app-debug.apk`.

If Gradle 9.6.0 is installed, you can also build from a terminal in
`android_studio_app` with:

```text
gradle assembleDebug
```

Install the resulting APK on your Android phone, or copy it to the phone and
open it to install. Android may ask you to allow installation from that source.

The app loads its interface from the bundled `app/src/main/assets/index.html`.
Some interface features use external services and require an internet connection.

## Configure the private backend

The app does not contain database credentials or a Groq API key. Sign-in,
per-account app data, and owner audit logs are served by the Flask backend in
`backend`; users cannot connect to PostgreSQL directly. Use a managed
PostgreSQL service and keep its connection string in the backend host's secret
store, never in the Android app.

### Deploy on Railway

The repository includes Railway configuration at its root. In Railway, create
a project from this repository, add a PostgreSQL service, and deploy the API
service from the repository root. Railway will use `railway.json`, install
dependencies from the root `requirements.txt`, start `python backend/app.py`,
and check `/api/health`.

The workspace also includes a Railway MCP connection in `.vscode/mcp.json`.
Reload VS Code and complete Railway's OAuth prompt to make Railway tools
available to Copilot. This only connects the editor; it does not create or
deploy cloud services until you authorize those actions.

Configure these backend environment variables in the hosting provider:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Private PostgreSQL connection string (use the provider's SSL connection URL). |
| `SMRITICARE_SECRET_KEY` | Long, random secret used to sign login tokens. |
| `SMRITICARE_OWNER_EMAIL` | Email reserved for the app owner account. |
| `SMRITICARE_OWNER_PASSWORD` | Initial owner password; at least 12 characters. |
| `GROQ_API_KEY` | Groq API key; keep this only in the backend secret store. |
| `GROQ_MODEL` | Optional Groq model override; defaults to `openai/gpt-oss-20b`. |
| `SMRITICARE_ALLOWED_ORIGINS` | Comma-separated CORS origins. Include `null` for the packaged Android WebView and the exact HTTPS origin for any hosted web client. |

On the Railway API service, add `DATABASE_URL` using Railway's reference to
the PostgreSQL service's `DATABASE_URL` variable. Add the remaining secrets
from the table in the service's Variables panel. Generate a strong signing
secret locally with `python -c "import secrets; print(secrets.token_urlsafe(48))"`;
do not commit it. The owner password must be at least 12 characters. Add your
Groq key only as `GROQ_API_KEY` in Railway's Variables panel.

The app uses Waitress and creates its tables and initial owner account on
first startup. Deploy it behind HTTPS; do not expose the PostgreSQL service
publicly. The server binds to Railway's assigned `PORT` (or port 5000 locally).
After deployment,
`https://<your-api-host>/api/health` should return `{"status":"ok"}`.
The owner can view login audit events in the app, while normal users only
access their own app state through authenticated API requests.

## Point the APK at the backend

After deploying the backend, set `window.SMRITICARE_API_BASE_URL` in
`android_studio_app/app/src/main/assets/api-config.js` to its HTTPS base URL
(for example, `https://api.your-domain.example`). This value is not a secret.
Rebuild the APK after changing it. The Groq key and database URL must never be
added to `api-config.js` or any Android asset.

SmritiAI sends the text the user enters to Groq through the backend. It does
not send the user's saved profile or location as hidden context. Google Maps
navigation opens a directions URL and does not require an embedded Maps API key.
