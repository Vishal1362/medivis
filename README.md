# MediTrack | Medicine Reminder and Health Tracker

Lenovo LEAP full-stack capstone · SDG 3 · Surajkumar Gond

This student demonstration schedules daily reminders in India Standard Time and records self-reported health information. Use fictitious data and a new demo password. It does not prescribe doses or interpret readings. Keep a separate reliable alarm.

## 1. Start from a clean folder on Windows

1. Stop your old Flask server with Ctrl+C. Extract the entire ZIP into a new folder. Keep app.py beside templates and static. Do not copy the old venv.
2. Use a Windows installation of Python 3.12 with the py launcher and internet for package installation. In VS Code select File > Open Folder and choose the directory containing app.py.
3. Double-click Start-Windows.bat, or select Terminal > New Terminal > dropdown > Command Prompt and run each line separately.

~~~cmd
py --version
py -m venv .venv
call .venv\Scripts\activate.bat
py -m pip install -r requirements.txt
py app.py
~~~

4. Keep that window open and visit http://127.0.0.1:5000 in Chrome or Edge. Click Create account. There are no default credentials. The database and signing key are created in instance on first start.
5. On later runs, activate the environment and run py app.py again. Ctrl+C stops the server. Use py -m unittest -v to run the six tests with temporary data.

If the terminal starts with PS, type cmd and press Enter before using the commands. For a missing file, run dir and verify app.py and requirements.txt are visible. If port 5000 is busy, run set PORT=5050 before py app.py and open http://127.0.0.1:5050. For a missing Flask or Waitress module repeat the activation and installation steps in the same terminal.

## 2. Demo walkthrough

- Register with a fictional address such as demo@example.org. Select Medicines. Enter Sample A, fictional instructions, and a time two minutes ahead in IST. Leave the last date empty for daily repetition. Add another schedule for another time.
- Open Today, click Enable alerts and allow notifications if offered. Leave the page open, awake and online. Every 15 seconds the app checks for pending reminders during their scheduled minute. It displays a banner and tries a generic browser notification. Browser permission, background throttling, sleep, disconnection or closing the tab can prevent alerts. It does not send SMS, email or server push.
- To use an external calendar, download Calendar (.ics) next to the schedule. Import the file once in a calendar app, then check its time and alert settings. Events use UTC converted from IST. Imports are independent copies. Delete old calendar events yourself when plans change. Some apps ignore embedded alarms.
- Mark taken or missed, then try Undo. Past unmarked doses stay unrecorded. Editing ends the old plan and starts a replacement. If today is logged, start the new plan tomorrow or later. Stop retires a plan while preserving logged history.
- Select Health. Choose a date and press View before editing. Save the totals for that date. History displays readings, dose states and the water chart. Change the date to review earlier records. Revisit Health to edit or delete a reading. Profile changes your display name.
- Sign out, then sign in to check saved data. Never enter real medical data for a demo.

## 3. Understand the code

Browser forms in templates/page.html send requests to Flask in app.py. Jinja renders the response. static/style.css handles phone and desktop layouts. static/app.js checks /due, requests notification permission and confirms destructive actions. Waitress serves the app. GET /ready checks database access.

SQLite tables are users (account and password hash), meds (owner, time and active dates), logs (one state per schedule and day) and health (one record per account and day). The app uses parameterized queries, account filtering, session cookies and form tokens. Local files are not encrypted by the app. The instance directory contains private records and a session signing key.

## 4. Publish source for assessment

Create an empty GitHub repository named MediTrack. With Git installed, run these in the project folder. Replace YOUR_USERNAME. Inspect the staged files before committing. Exclude personal data, .env, instance, databases, tokens and environments.

~~~cmd
git init
git add .
git status
git commit -m "Build MediTrack capstone"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/MediTrack.git
git push -u origin main
~~~

Check reviewer access to the repository in a separate browser. Open the supplied PDF in a PDF form reader, enter the real repository URL on the last page, save a copy and reopen it to check the URL. Follow your programme's authorship and AI disclosure requirements. The repository URL and hosted application URL serve different purposes.

## 5. Deploy a single-server demo

For a local Docker preview with Docker running, use the following commands from the project directory.

~~~sh
docker build -t meditrack .
docker run --rm -p 127.0.0.1:5000:5000 -v meditrack_demo:/data meditrack
~~~

For an internet-accessible demo, use a Linux server with Docker Engine and Compose v2, a domain you control pointed at the server, and inbound ports 80 and 443 available. Server and domain charges may apply. Clone the source on the server. Replace both example values before running.

~~~sh
git clone https://github.com/YOUR_USERNAME/MediTrack.git
cd MediTrack
echo DOMAIN=demo.example.org > .env
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs --tail=40
curl -f https://demo.example.org/ready
~~~

Caddy terminates HTTPS and proxies to the internal app. The supplied Compose file enables secure cookies, so use the HTTPS domain. If TLS fails, check DNS, ports and proxy logs. The readiness response should say OK. Create a demo account, add a sample record, run docker compose restart app and confirm the record remains after signing in. Test alerts again on the hosted origin.

Use git pull followed by docker compose up -d --build for updates. Stop with docker compose down. Keep the same project directory and named records volume. The -v flag on down deletes volumes. Back up /data before updates with the app stopped, keep copies private and test restoration. Use one instance with persistent storage. Ephemeral platforms can erase SQLite data.

This is a student prototype. Limit access to reviewers. Before real patient use, arrange a privacy and security review, access controls, rate limiting, verified accounts and recovery, encryption and backup policies, monitored reminder delivery and clinical validation. No public hosting or external accounts are included.
