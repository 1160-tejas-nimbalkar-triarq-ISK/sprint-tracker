# QPathways Sprint & Sanity Tracker

Web UI for sprint stories and sanity checkpoints. Saves to Excel (same format as SharePoint sheet).

---

## Step 1 — Push to GitHub (you, one time)

### 1.1 Create repo on GitHub
1. Go to [github.com](https://github.com) → **New repository**
2. Name: `sprint-tracker` (or any name)
3. Click **Create repository**
4. Copy the repo URL, e.g. `https://github.com/YOUR-NAME/sprint-tracker.git`

### 1.2 Upload code from your PC
Open PowerShell:

```powershell
cd C:\QAAP_Progress\Sprint_Tracker_App

git init
git add .
git commit -m "Add sprint tracker app"
git branch -M main
git remote add origin https://github.com/YOUR-NAME/sprint-tracker.git
git push -u origin main
```

### 1.3 Share this link with team
```
https://github.com/YOUR-NAME/sprint-tracker
```

That is the link teammates use to get the app.

---

## Step 2 — Teammate setup (each person, one time)

```powershell
git clone https://github.com/YOUR-NAME/sprint-tracker.git
cd sprint-tracker
pip install -r requirements.txt
python seed_from_csv.py
```

(`seed_from_csv.py` only if `data/Sanity_Sprint_Tracker.xlsx` is missing.)

---

## Step 3 — Run the app (every day)

```powershell
cd sprint-tracker
python server.py
```

Open in browser: **http://127.0.0.1:5088**

Or double-click **`launch.bat`**

---

## Step 4 — Share data via Git (team workflow)

After you **Save** in the app, push Excel to GitHub:

```powershell
git pull
git add data/Sanity_Sprint_Tracker.xlsx
git commit -m "Update sprint status"
git push
```

Before editing, teammates run **`git pull`** to get latest data.

---

## Quick reference

| Action | Command |
|--------|---------|
| Run app | `python server.py` |
| Open app | http://127.0.0.1:5088 |
| Get latest data | `git pull` |
| Share your updates | `git add data/*.xlsx` → `git commit` → `git push` |
| Share app with team | Send GitHub repo link |

---

## Features

- Sprint sheets (create `Sprint 2026.9`, etc.)
- Stories + sanity checkpoints tables
- Resizable columns, filters, live sync when server is running
- Excel download matches SharePoint format

## Excel format

| Row | Content |
|-----|---------|
| 2 | Story headers |
| 3+ | Stories |
| 26 | Checkpoint headers |
| 27+ | Checkpoints |

## Local only

- No firewall setup needed
- No external cloud services
- Each person runs on their own PC
- Data synced through **GitHub** (pull / push)
