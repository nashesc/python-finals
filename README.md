# DevFest Cebu 2026 - Attendee & QR Pass System

For educational purposes only.

## What the app is

A Flask + SQLite web app for registering DevFest Cebu 2026 attendees and checking their QR passes at the event gate. It is adapted from the class project *School v1.0*: session-based login, parameterized SQLite helpers, webcam capture (WebcamJS), QR pass generation (QRCode.js), and camera scanning (Html5-QRCode). This version changes `students` to a `devfest` table, adds `contact_no`, `age` and `role`, and uses a DevFest Cebu 2026 theme.

## What it does

- **Organizer login** - a default account is created on first run: `admin@gdgcebu.org` / `devfest2026`.
- **Dashboard** (`/main`) - counts by role, role filter tabs, sort by role / last name / age / newest, live search, and add/edit modals with webcam snap, QR badge preview and QR download.
- **Kiosk registration** (`/register`) - webcam photo plus a live badge preview before saving.
- **QR gate checker** (`/checker`) - scans a QR containing an attendee `idno`, then shows a color-coded pass banner, photo and details.
- **Data** - each attendee has `idno`, lastname, firstname, contact no., age, role (`speaker`, `volunteer`, `participant`) and a photo saved as `static/imgs/<idno>.png`. Photos are renamed or deleted along with their records.

## How to run

1. Use Python 3 with Flask installed (the project `venv` already has it).
2. From the project folder, run `venv\Scripts\python.exe app.py`.
3. Open `http://127.0.0.1:5000` and sign in with the account above.

`app.py` calls `init_db()` at startup, so `db/devfest.db` and its tables are created automatically - no manual SQL setup is needed.

## Project layout

- `app.py` - routes, authentication, validation and photo file handling.
- `db/dbhelper.py` - SQLite CRUD wrappers and the whitelisted role filter/sort queries.
- `templates/` - login, dashboard, kiosk and checker pages.
- `static/` - W3.CSS, DevFest theme CSS, camera/QR JavaScript files, and attendee photos.
- `SPEC.md` - full technical specification.