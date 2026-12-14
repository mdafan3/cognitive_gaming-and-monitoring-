# Smriti

Smriti is a local-first cognitive gaming and monitoring app for people with dementia. It offers brain games, patient dashboards, appointment information, and optional caregiver location sharing.

## Games and appearance

The app includes six brain games: Card Match, Quick Tap, Name It, Pattern Path, Sequence Recall, and Find the Category. Completing a game unlocks the next level, with challenges scaling as levels rise. No external AI service or API key is required. The Calm Clarity theme uses a restrained, high-contrast palette and supports the system's light or dark appearance preference. The medicine screen includes a next-reminder summary and lets users mark a dose as taken; reminder alarms use a softer, less frequent tone.

The interface is available in English, Hindi, Kannada, Spanish, and Telugu. Choose a language from the selector on the home screen or sign-in screen; voice and date formatting use the selected locale where the browser supports it.

## Verified consultant contacts

The directory includes the NIMHANS Neurology Department in Bengaluru at **08026995150**, published on the [official NIMHANS Neurology page](https://www.nimhans.ac.in/departments/neurology). It also lists these Bengaluru neurologists from Narayana Health's [official neurology directory](https://www.narayanahealth.org/ocaapp/doctors/bangalore/General-Neurology):

- Dr. Kuldeep Shetty — Mazumdar Shaw Medical Centre; hospital appointment line **08067506836**.
- Dr. Vikram Huded — Mazumdar Shaw Medical Centre; hospital appointment line **08067506836**.
- Dr. Praveen Kumar S — Narayana Clinic, Jayanagar; hospital appointment line **08067506838**.
- Dr. Gopal Krishna Dash — Mazumdar Shaw Medical Centre; hospital appointment line **08067506836**.

These are official department or hospital contacts, not personal doctor numbers. Each listing links to its source. The app saves visit reminders locally; call the listed contact to ask about appointments.

## Location sharing

Browser location requires HTTPS or `localhost`. The Location screen now distinguishes permission/device errors from server-sync failures and tells you when a position is only saved on the current device. To share it with a linked caregiver, open Smriti over HTTPS (or on the same computer at `http://127.0.0.1:5058`), allow location access, and sign in through the app server. A caregiver sees the latest shared position; this is not continuous live tracking.

## Run on Windows

1. Install Python 3 if it is not already installed.
2. Double-click `run.bat` (or run it from PowerShell with `.\run.bat`).
3. Wait for the first-time package installation to finish, then open <http://127.0.0.1:5058>.
4. Keep the command window open while using the app. Press `Ctrl+C` there to stop it.

The launcher creates a local `.venv`, installs `requirements.txt` when needed, and starts the Flask app. The app serves `smriti-v2.html` itself, so no separate web server or server URL setup is required. Accounts and app data are stored in the local SQLite database `smriti.db`.

The root `index.html` redirects static file servers to the app page instead of showing a directory listing. A static server such as VS Code Live Server does not run Flask; start the backend with `run.bat` as well if you need sign-in, syncing, or other server features.

## Run manually

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5058>. The app creates and stores a random signing key in the private `instance` folder on first start. Keep that folder private; deleting its key signs all users out.

## Deploy to a live server

Deploy the project root to a Python hosting service that supports `Procfile`; it will start the app with Gunicorn using the service-provided `PORT`. The `/healthz` endpoint returns `{"status":"ok"}` for health checks. Do not deploy the HTML with VS Code Live Server alone: it does not start the Flask API.

Configure these environment variables in the hosting service:

- `SECRET_KEY`: a private random value with at least 32 characters.
- `DATABASE_URL`: a persistent PostgreSQL connection URL. The default SQLite database is suitable only for local use or hosts with persistent storage.
- `COOKIE_SECURE=1` when the service is behind HTTPS.
- `CORS_ORIGINS` only when the frontend is hosted separately; include its exact HTTPS origin. Same-origin hosting does not need CORS configuration.

For Android, use the deployed HTTPS URL as the backend URL in Smriti and include `https://appassets.androidplatform.net` in `CORS_ORIGINS`.

## Android app

Open this project folder in Android Studio and choose **Build > Build APK(s)**, or run `.\gradlew.bat assembleDebug` from PowerShell. The installable debug APK is written to `app\build\outputs\apk\debug\app-debug.apk`. Copy it to the phone and open it to install; Android may ask you to allow installs from that file source.

The APK bundles the current `smriti-v2.html` at build time and stores local app data on the phone. Allow location access when prompted. Phone reminders work while Smriti is open; Android may pause browser timers when the app is in the background. Caregiver syncing needs an HTTPS backend reachable by the phone. Set that backend URL in Smriti and configure its `CORS_ORIGINS` to include `https://appassets.androidplatform.net`; `localhost` on the phone refers to the phone, not your computer.

## Security

- Caregiver accounts now need a one-use invitation code created by the patient. Codes expire after 10 minutes; existing caregiver accounts can redeem a code from the home screen.
- Patient locations sync to the server and are available only to caregivers linked through a valid invitation.
- The admin page is disabled unless `ADMIN_KEY` is configured. It asks for the key in a form rather than putting it in the URL. Use a random value of at least 32 characters.
- Same-origin use is the default. If a separate frontend is necessary, set `CORS_ORIGINS` to only its trusted HTTPS origin(s); do not use `*`.
- For HTTPS deployments, set `COOKIE_SECURE=1`, use a production WSGI server, and set a random `SECRET_KEY` of at least 32 characters. Keep secrets out of source control.
- Browser geolocation requires HTTPS or localhost. On a phone, use an HTTPS deployment; `127.0.0.1` points to the phone itself, not the computer running Smriti.

To enable the sign-in monitor, configure an admin key before starting the server:

```powershell
$env:ADMIN_KEY = "replace-with-a-random-secret-at-least-32-characters"
$env:SECRET_KEY = "replace-with-a-different-random-secret-at-least-32-characters"
python app.py
```

Then visit <http://127.0.0.1:5058/admin> and enter the admin key. Configure `DATABASE_URL` for PostgreSQL in a hosted deployment. Do not expose Flask's development server directly to the public internet.
