# Project Specification: DevFest Cebu 2026 — Attendee & QR Pass System (`spec.md`)

**Target Repository:** `https://github.com/nashesc/python-finals.git`  
**Base Architecture:** Adapted from *School v1.0* (`Flask` + `SQLite` + `WebcamJS` + `QRCode.js` + `Html5-QRCode`)  
**Visual Theme Reference:** GDG Cebu — *DevFest Cebu 2026* & Google for Developers `{ DevFest }` 2026  

---

## 1. Executive Summary & Core Objectives

> *"Similar sa previous webcam and QR scanner app ni sir dd, but ang database instead of students, `devfest` ang ngan sa table, similar gyapon naay Auto increment ID, Idno, lastname, firstname, contact no., age, role (speaker, volunteer, participant), image. Mag add lang tag sort by role, para unique nya lahion lang ang UI."*

### 1.1 Repository & Codebase Baseline
- **GitHub Status (`nashesc/python-finals.git`):** Currently a fresh/unindexed repository ready to receive the initial project structure.
- **Architectural Continuity:** Preserves every core concept from `school_app`—session-based authentication, parameterized `dbhelper.py` CRUD wrappers, live webcam capture (`webcam.min.js`), dynamic QR pass generation (`qrcode.min.js`), and camera QR check-in (`html5-qrcode.min.js`)—while eliminating known bugs (path doubling, orphaned image files, unguarded routes, and scanner reticle clipping).
- **Key Enhancements:**
  1. **Domain Shift (`students` $\rightarrow$ `devfest`):** Tracks conference attendees with `contact_no`, `age`, and `role` (`speaker`, `volunteer`, `participant`).
  2. **Role-Based Sorting & Filtering:** Dedicated **Sort by Role** ordering (`Speaker → Volunteer → Participant` and reverse) paired with quick role filter tabs (`All`, `Speaker`, `Volunteer`, `Participant`) and live counts.
  3. **Custom DevFest Cebu 2026 UI:** Replaces the default light-blue W3.CSS skin with an obsidian dark-grid shell, glowing 4-color GDG pixel blocks, `{ DevFest }` light-blue curly-brace headings, and high-contrast stacked bento cards.

---

## 2. Project Directory Structure

```text
python-finals/
├── app.py                        # Flask application, session guards, routes & file lifecycle
├── spec.md                       # This backend & frontend technical specification
├── db/
│   ├── dbhelper.py               # Parameterized SQLite3 helper & role-sorting queries
│   └── devfest.db                # Auto-initialized SQLite database (users + devfest tables)
├── static/
│   ├── css/
│   │   ├── w3.css                # Base W3.CSS responsive grid & modal utilities
│   │   └── devfest.css           # DevFest Cebu 2026 dark-grid, pixel-accent & stacked-card theme
│   ├── imgs/                     # Auto-created; stores captured attendee photos (<idno>.png)
│   └── js/
│       ├── html5-qrcode.min.js   # Html5-QRCode (v2.3.8) for /checker QR gate scanning
│       ├── qrcode.min.js         # QRCode.js (v1.0.0) for attendee QR pass generation
│       └── webcam.min.js         # WebcamJS (v1.0.26) for live photo capture
└── templates/
    ├── base.html                 # Master layout: dark grid shell, GDG Cebu navbar, flash alerts
    ├── index.html                # Organizer login screen styled after DevFest Cebu 2026 banner
    ├── main.html                 # Attendee dashboard: role stats, sort/filter bar, table, Add/Edit modals
    ├── register.html             # Split-screen kiosk registration page with live webcam & preview
    └── checker.html              # QR gate check-in scanner with color-coded role verification pass
```

---

## 3. Backend Specification

### 3.1 Database Schema (`db/devfest.db`)
`app.py` executes `init_db()` on startup (`CREATE TABLE IF NOT EXISTS`) so the database works immediately on any machine without manual SQL setup, and seeds a default organizer account if `users` is empty.

```sql
-- Organizer / Admin authentication table
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL
);

-- DevFest Cebu 2026 attendee registry table
CREATE TABLE IF NOT EXISTS devfest (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    idno VARCHAR(10) UNIQUE NOT NULL,
    lastname VARCHAR(50) NOT NULL,
    firstname VARCHAR(50) NOT NULL,
    contact_no VARCHAR(20) NOT NULL,
    age INTEGER NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('speaker', 'volunteer', 'participant')),
    image VARCHAR(100)
);
```

#### Field Definitions & Constraints
| Column | SQLite Type | Constraints | Description & Example |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Internal auto-increment record ID (`1`, `2`, `3`...). |
| `idno` | `VARCHAR(10)` | `UNIQUE NOT NULL` | Numeric badge/attendee ID (`1`–`10` digits, e.g., `20260001`). Encoded in the QR code and used as the image filename (`imgs/20260001.png`). |
| `lastname` | `VARCHAR(50)` | `NOT NULL` | Attendee family name (e.g., `Dela Cruz`). |
| `firstname` | `VARCHAR(50)` | `NOT NULL` | Attendee given name (e.g., `Juan`). |
| `contact_no` | `VARCHAR(20)` | `NOT NULL` | PH mobile number, exactly 11 digits starting with `09` (e.g., `09171234567`). |
| `age` | `INTEGER` | `NOT NULL` | Attendee age (`10`–`100`). |
| `role` | `VARCHAR(20)` | `NOT NULL` | Conference role: `'speaker'`, `'volunteer'`, or `'participant'`. |
| `image` | `VARCHAR(100)` | Nullable | Relative path inside `static/` (stored as `imgs/<idno>.png`). |

*Default Seed Account (inserted if `users` has 0 rows):* `admin@gdgcebu.org` / `devfest2026`.

---

### 3.2 Database Helper Specification (`db/dbhelper.py`)
Retains all original `school_app` function signatures (`getprocess`, `postprocess`, `getall`, `getrecord`, `addrecord`, `updaterecord`, `deleterecord`) with parameterized `?` bindings, and adds a whitelisted query helper for **Role Filtering & Role Sorting**:

```python
ROLE_SORT_ORDERS: dict[str, str] = {
    "id_desc": "`id` DESC",
    "role_priority": (
        "CASE `role` "
        "WHEN 'speaker' THEN 1 "
        "WHEN 'volunteer' THEN 2 "
        "WHEN 'participant' THEN 3 "
        "ELSE 4 END ASC, `lastname` ASC, `firstname` ASC"
    ),
    "role_reverse": (
        "CASE `role` "
        "WHEN 'participant' THEN 1 "
        "WHEN 'volunteer' THEN 2 "
        "WHEN 'speaker' THEN 3 "
        "ELSE 4 END ASC, `lastname` ASC, `firstname` ASC"
    ),
    "lastname_asc": "`lastname` ASC, `firstname` ASC",
    "age_asc": "`age` ASC, `lastname` ASC",
    "age_desc": "`age` DESC, `lastname` ASC",
}

def get_attendees(role_filter: str = "all", sort_key: str = "id_desc") -> list:
    order_clause = ROLE_SORT_ORDERS.get(sort_key, ROLE_SORT_ORDERS["id_desc"])
    if role_filter in ("speaker", "volunteer", "participant"):
        sql = f"SELECT * FROM `devfest` WHERE `role`=? ORDER BY {order_clause}"
        return getprocess(sql, [role_filter])
    sql = f"SELECT * FROM `devfest` ORDER BY {order_clause}"
    return getprocess(sql, [])
```
- **Security Note:** `sort_key` is strictly mapped via `ROLE_SORT_ORDERS.get(...)` so raw user input is never interpolated into SQL `ORDER BY` clauses.

---

### 3.3 Flask Route & Endpoint Contract (`app.py`)

| Route | Method(s) | Auth Guard | Request Payload | Behavior & Response |
| :--- | :--- | :--- | :--- | :--- |
| `/` | `GET` | Public | — | Redirects to `/main` if `session['email']` exists; otherwise renders `index.html`. |
| `/userlogin` | `POST` | Public | `form`: `email`, `password` | Queries `users`. On match, sets `session['email']`, flashes welcome message, and redirects to `/main`. |
| `/logout` | `GET` | Public | — | Clears `session`, flashes `"LOGGED OUT"`, redirects to `/`. |
| `/main` | `GET` | Required | `args` (optional): `role`, `sort` | Fetches filtered/sorted records via `get_attendees(role, sort)` + role counts (`total`, `speaker`, `volunteer`, `participant`), renders `main.html`. |
| `/register` | `GET` | Required | — | Renders split-screen kiosk registration template `register.html`. |
| `/addattendee` | `POST` | Required | `files`: `webcam`<br>`form`/`args`: `idno`, `lastname`, `firstname`, `contact_no`, `age`, `role` | Validates all fields + unique `idno` + image file. Saves `static/imgs/<idno>.png`, inserts `imgs/<idno>.png` into `devfest`. Returns `("ATTENDEE ADDED", 200)` or error text (`400`/`401`/`500`). |
| `/save` | `POST` | Required | Same as `/addattendee` | Explicit alias calling `addattendee()` so `register.html`'s `Webcam.upload(..., "/save?...")` and `url_for('save')` both work cleanly. |
| `/updateattendee` | `POST` | Required | `form`/`args`: `id`, `idno`, `lastname`, `firstname`, `contact_no`, `age`, `role`<br>`files` (optional): `webcam` | Validates fields and checks `idno` uniqueness excluding `id`. Replaces photo if new `webcam` blob is sent, or renames `<old_idno>.png` $\rightarrow$ `<new_idno>.png` if `idno` changed without a new snap. Updates `devfest` and returns `200`. |
| `/deleteattendee` | `POST` | Required | `form`: `id` | Deletes record from `devfest`, removes `static/imgs/<idno>.png` from disk if present, flashes confirmation, redirects to `/main`. |
| `/checker` | `GET` | Required | — | Renders `checker.html` with empty initial state. |
| `/checkattendee` | `GET` | Required | `args`: `idno` | Queries `getrecord('devfest', idno=idno)` and renders `checker.html` with matched attendee pass (or `ATTENDEE NOT FOUND` alert). |

---

### 3.4 Server-Side Validation & Image File Lifecycle
1. **Input Sanitization & Rules:**
   - `idno`: Must satisfy `idno.isdigit() and 1 <= len(idno) <= 10`.
   - `lastname` & `firstname`: Trimmed non-empty strings, max 50 chars, matching letters/spaces/hyphens/apostrophes.
   - `contact_no`: Normalized string matching `^09[0-9]{9}$` - exactly 11 digits starting with `09` (e.g., `09171234567`); letters, the +63 form and other lengths are rejected.
   - `age`: Parsed `int(age)` where `10 <= age <= 100`.
   - `role`: Normalized lowercase `role.lower()` checked against `{'speaker', 'volunteer', 'participant'}`.
2. **Preventing Path Doubling & Orphaned Photos:**
   - Database stores `imgs/<idno>.png` (never `static/imgs/<idno>.png`), ensuring `url_for('static', filename=attendee['image'])` always resolves cleanly to `/static/imgs/<idno>.png`.
   - On `/updateattendee`:
     - If a new photo is uploaded and `idno` changed, the old file is deleted via `os.remove()` before saving the new file.
     - If no new photo is uploaded and `idno` changed, the existing file is renamed on disk via `os.rename()` so the photo link never breaks.
   - On `/deleteattendee`: Deletes the corresponding image file from `static/imgs/` immediately after DB deletion.

---

## 4. Frontend & UI/UX Specification (GDG Cebu — DevFest Cebu 2026 Theme)

### 4.1 Visual Identity & Design Tokens
Derived directly from the **GDG Cebu — DevFest Cebu 2026** banner and the **Google for Developers `{ DevFest }` 2026** landing page:

| Design Element | Visual Reference | CSS Token & Specification |
| :--- | :--- | :--- |
| **Page Background** | Black square-tile grid wall (`DEVFEST CEBU 2026` banner) | `--bg-obsidian: #08090C` with repeating `48px × 48px` subtle grid lines (`rgba(255, 255, 255, 0.05)`). |
| **Primary Elevated Surface** | Stacked off-white card (`DevFest is returning`) | `--surface-card: #F1F3F4` with `border: 1.5px solid #1E293B`, `border-radius: 18px`, and dark text `#0F172A`. |
| **Secondary Accent Surface** | Stacked pastel sky-blue card (`{ DevFest }` hero) | `--surface-sky: #BAE6FD` with `border: 1.5px solid #0F172A`, `border-radius: 18px`. |
| **GDG 4-Color Pixel Blocks** | Corner glowing pixel rectangles (`Blue + Red` top-left, `Yellow + Green` bottom-right) | `--gdg-blue: #4285F4`, `--gdg-red: #EA4335`, `--gdg-yellow: #FBBC04`, `--gdg-green: #34A853` with `box-shadow` ambient glow. |
| **Curly-Brace Section Titles** | `{ DevFest }` light-blue braces | `.df-braces::before { content: "{ "; color: #8AB4F8; }` and `.df-braces::after { content: " }"; color: #8AB4F8; }`. |
| **Event Year Pill Tag** | White rectangular `CEBU 2026` badge | Background `#FFFFFF`, bold black text `#08090C`, `letter-spacing: 0.08em`, `border-radius: 6px`. |
| **Primary Action Buttons** | Pill-shaped `Register now` button | `--btn-blue: #1A73E8` (hover `#1557B0`), white bold label, `border-radius: 9999px`. |

#### Role Badge Color Mapping
Every `role` value renders as a distinct high-contrast pill badge across `main.html`, `register.html`, and `checker.html`:
- **`SPEAKER`:** Google Red (`#EA4335`) background with white text (`#FFFFFF`) — high-visibility VIP highlight.
- **`VOLUNTEER`:** Google Green (`#34A853`) background with white text (`#FFFFFF`) — event crew highlight.
- **`PARTICIPANT`:** Google Blue (`#4285F4`) background with white text (`#FFFFFF`) — standard attendee pass.

---

### 4.2 Page-by-Page Frontend Specification

#### A. Master Layout (`templates/base.html`)
- **Typography:** Loads Google Fonts `Space Grotesk` (display headings), `Plus Jakarta Sans` (body/forms), and `JetBrains Mono` (ID numbers, age, contact numbers, timestamps) alongside `static/css/w3.css` and `static/css/devfest.css`.
- **Sticky Top Navigation Bar:**
  - Dark translucent obsidian bar (`rgba(8, 9, 12, 0.92)`, `backdrop-filter: blur(10px)`, bottom border `1px solid rgba(255,255,255,0.12)`).
  - Left Brand Lockup: 4-color GDG `<>` bracket emblem + `GDG Cebu` + `DEVFEST` + white `CEBU 2026` badge.
  - Right Menu Links (`{% block menu %}`): Pill-shaped buttons for `DASHBOARD` (`/main`), `KIOSK REGISTER` (`/register`), `QR CHECKER` (`/checker`), and `LOGOUT` (`/logout`).
- **Flash Notifications:** Styled as centered pill banners with crisp borders (`#BAE6FD` info / `#FBBC04` warning).

#### B. Organizer Login (`templates/index.html`)
- **Layout:** Centered split/stacked hero container framed by subtle glowing GDG pixel blocks (Blue/Red top-left, Yellow/Green bottom-right).
- **Left Hero Panel:** Displays `{ DevFest }`, bold `DEVFEST CEBU 2026` modular headline, white `CEBU 2026` badge, and event subtitle (`Community-Driven Tech Conference • Attendee & QR Pass Portal`).
- **Right Stacked Login Card (`#F1F3F4` + `#BAE6FD` offset backing):**
  - `Email` and `Password` inputs with `1.5px` dark borders.
  - Full-width pill-shaped Google Blue `SIGN IN TO CONSOLE` submit button.

#### C. Main Attendee Dashboard (`templates/main.html`)
1. **Top KPI Stat Strip (4 Outlined Bento Stat Cards):**
   - Styled after the right-hand rounded stat boxes (`+115 Countries`, `+500 Cities`, `+700 Events`) in the `{ DevFest }` reference:
     - **Total Registered** (White outline)
     - **Speakers** (Google Red `#EA4335` accent)
     - **Volunteers** (Google Green `#34A853` accent)
     - **Participants** (Google Blue `#4285F4` accent)
2. **Role Filter, Sort by Role & Search Control Bar:**
   - **Role Filter Tabs:** `ALL`, `SPEAKER`, `VOLUNTEER`, `PARTICIPANT` (clicking triggers `/main?role=<role>&sort=<current_sort>` and highlights active pill).
   - **Sort By Dropdown (`#sortSelect`):**
     - `Role: Speaker → Volunteer → Participant` (`role_priority`)
     - `Role: Participant → Volunteer → Speaker` (`role_reverse`)
     - `Registration Order: Newest First` (`id_desc`)
     - `Last Name: A → Z` (`lastname_asc`)
     - `Age: Youngest → Oldest` (`age_asc`)
     - `Age: Oldest → Youngest` (`age_desc`)
   - **Instant Search Input:** Client-side live filter matching `idno`, `lastname`, `firstname`, or `contact_no` without page reload.
   - **Primary CTA:** `+ ADD ATTENDEE` pill button (`#1A73E8`).
3. **Attendee Data Table (Inside `#F1F3F4` Rounded Bento Card):**
   - **Desktop Columns (`> 720px`):** `ID`, `Photo` (`48×48px` rounded-square avatar with fallback initials), `ID No.`, `Lastname`, `Firstname`, `Contact No.`, `Age`, `Role` (color-coded pill), `Actions` (`Edit / QR Pass` button + `Delete` button).
   - **Mobile Columns (`<= 720px`):** `Photo`, `Attendee` (`ID No.` + `Lastname, Firstname` + `Contact • Age`), `Role`, `Actions`.
4. **Add Attendee Modal (`#addmodal`) & Edit/QR Pass Modal (`#editmodal`):**
   - **Webcam Lifecycle:** Attaches `Webcam.attach('#camera')` only when opened and always calls `Webcam.reset()` on `closeadd()` / `closeedit()` so the camera LED turns off cleanly.
   - **Webcam Config:** `width: 320, height: 240, dest_width: 320, dest_height: 240, image_format: 'png'`.
   - **Snap State Machine:**
     - Add Modal: `SNAP` (blue) $\leftrightarrow$ `RETAKE` (yellow `#FBBC04`).
     - Edit Modal: Displays existing photo first with `CHANGE PHOTO` (yellow) $\rightarrow$ live camera `SNAP` (blue) $\rightarrow$ `RETAKE` (yellow).
   - **Form Fields:** `IDNO` (numeric 1–10), `LASTNAME`, `FIRSTNAME`, `CONTACT NO.`, `AGE` (number `10`–`100`), `ROLE` (`<select>`: `speaker`, `volunteer`, `participant`).
   - **QR Pass Preview (Edit Modal):** Renders a crisp `QRCode` encoding `idno` inside a mini **DevFest Cebu 2026 Digital Badge** card with a `DOWNLOAD QR` button.

#### D. Kiosk Registration Page (`templates/register.html`)
- **Split-Screen Two-Column Layout:**
  - **Left Card (`#F1F3F4`):** Live `4:3` webcam feed + validated form (`idno`, `lastname`, `firstname`, `contact_no`, `age`, `role`) + `SNAP PHOTO` button.
  - **Right Card (`#BAE6FD` Sky Blue Preview Pass):** Displays snapped portrait (`#picture`) and live-populated badge summary table (`IDNO`, `LASTNAME`, `FIRSTNAME`, `CONTACT NO.`, `AGE`, `ROLE`) + `CONFIRM & SAVE` button calling `Webcam.upload(..., "/save?...")`.

#### E. QR Gate Check-In Scanner (`templates/checker.html`)
- **Left Panel (`{ QR Gate Scanner }`):**
  - Embeds `Html5QrcodeScanner("reader", { fps: 10, qrbox: responsive70Pct })`.
  - Includes `ResizeObserver(syncQrBox)` to keep the shaded scan reticle centered on mobile/desktop resizes and `isRedirecting` lock to prevent duplicate redirects while navigating to `/checkattendee?idno=...`.
- **Right Panel (`{ Attendee Pass Verification }`):**
  - Displays a full-bleed **Role Status Banner** at the top of the card when scanned:
    - Red banner: `VERIFIED SPEAKER — VIP ACCESS`
    - Green banner: `VERIFIED VOLUNTEER — EVENT CREW`
    - Blue banner: `VERIFIED PARTICIPANT — GENERAL PASS`
    - Dark Red alert: `ATTENDEE NOT FOUND — INVALID QR`
  - Shows large `4:3` attendee photo and structured details (`IDNO`, `LASTNAME`, `FIRSTNAME`, `CONTACT NO.`, `AGE`, `ROLE`).

---

## 5. Team Task Split & Implementation Checklist

| Phase | Owner | Deliverables |
| :--- | :--- | :--- |
| **1. Repo & Static Assets** | Both | Clone `nashesc/python-finals.git`, copy `w3.css`, `webcam.min.js`, `qrcode.min.js`, and `html5-qrcode.min.js` from `school_app` into `static/`. |
| **2. Backend & DB Layer** | Partner A (Backend) | Implement `db/dbhelper.py` (`get_attendees` with role filter & sort) and `app.py` (`init_db`, auth routes, `/main`, `/addattendee`, `/save`, `/updateattendee`, `/deleteattendee`, `/checker`, `/checkattendee`). |
| **3. DevFest UI & Templates** | Partner B (Frontend) | Build `static/css/devfest.css` and Jinja2 templates (`base.html`, `index.html`, `main.html`, `register.html`, `checker.html`) matching the DevFest Cebu 2026 visual tokens. |
| **4. QA & Demo Prep** | Both | Test adding/editing/deleting attendees across all 3 roles (`speaker`, `volunteer`, `participant`), verify **Sort by Role** and **Filter by Role**, download a QR code from Edit modal, and scan it via `/checker`. |