# GaitTrace Cloud recorder add-on

Adds a private mobile recording and cloud-monitor page. Does not overwrite the
existing local FastAPI dashboard, BLE firmware, recordings or research website.

## Install
1. From the GaitTrace repository root, unpack the contents of this ZIP (not an
   enclosing folder). It adds only cloud.html/cloud.js/cloud-core.js under
   gaittrace_app/static and import_cloud.py under gaittrace_app.
2. Review the Firebase configuration in cloud.js against the code shown in
   your Firebase web app registration. The API key is public web configuration,
   not a service account key. Never add your password or private credentials.
3. Firebase console → Authentication → Settings → Authorized domains: add
   addiekochanik-main.github.io if not already present.
4. Verify the Firestore rules only grant access to the specific authorized UID
   under /users/{userId}/... and that production mode is not left open.
5. Commit the four new code files and push main. GitHub Pages must be set to
   publish from main, root. The URL after deployment:
   https://addiekochanik-main.github.io/gaittrace/gaittrace_app/static/cloud.html

## First test (no actual experiment)
1. Open the link on your Mac (any modern browser) and on your iPhone in Bluefy.
   Sign in using the same Firebase account. Don't connect the Mac via Bluetooth.
2. Turn off Wi-Fi on your iPhone and verify cellular data and Bluetooth are on.
3. Disconnect any existing Mac BLE logger. On the phone, connect GaitTrace-V2.
   Verify acceleration and gyroscope signals change with movement.
4. Select P01 and Test, start, select Normal/Slow/Standing as appropriate.
5. On Mac select the active cloud session and click Monitor selected.
   Confirm new samples and both charts update as the wearable moves.
6. Stop & save once on the phone. Wait for no pending cloud writes and verify
   the Mac shows the session as complete. Download it; also download the local
   phone backup. Verify sample counts, raw values and condition labels.
7. Test a cellular dropout with screen awake, then retry upload if needed.
   Do not assume the browser survives screen lock, app switching or termination.

Keep the phone browser open and screen awake during an actual trial. The
wearable firmware has no onboard recording in its current implementation;
samples never received during disconnection cannot be recovered. A BLE
disconnect stops the current session and marks it interrupted. Start a new
session after reconnecting. Local backup is IndexedDB; it is not a guaranteed
permanent archive. Export backups immediately after each trial.

## Import to existing local dashboard and ML analysis
On the Mac, download a finished cloud session using the Cloud sessions panel,
then run from the repository root:

    source .venv/bin/activate
    python -m gaittrace_app.import_cloud ~/Downloads/<your-session-file>.json

Replace the placeholder with your actual filename, or drag the downloaded
file into Terminal after typing the command prefix. It creates the original
samples.csv, events.csv and session.json in recordings/platform/P01 or P02.
Refresh the existing local dashboard to see the session in Sessions and
Analysis. No existing session will be overwritten. Test and interrupted
sessions are excluded from analysis. Use only consented participant data and
never commit recordings to the public repository.

Cloud sync and direct BLE are implemented but real wearable/iPhone/cellular
testing must be done before relying on them. The Mac's original local mode
and analysis remain separate from this browser cloud monitor; cloud recordings
must be downloaded/imported for local Python model processing. Cloud graph
updates are batched approximately every two seconds, not a guaranteed latency.
