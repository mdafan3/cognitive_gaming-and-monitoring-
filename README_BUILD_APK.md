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

## Run the backend (optional)

The Flask + SQL backend is in `backend`. Create a virtual environment, install
`backend/requirements.txt`, and run `backend/app.py` to enable the API endpoints.
