<div align="center">

# 🎲 Gamble Street

**CSCI 565 final project · Django + Channels · Docker · Google Cloud Run**

[![Live demo](https://img.shields.io/badge/Live_demo-Play_now-2ea44f?style=for-the-badge&logo=googlecloud&logoColor=white)](https://monopoly-gamble-162764310902.us-west1.run.app)

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Django 5.2](https://img.shields.io/badge/Django-5.2-092E20?style=flat-square&logo=django&logoColor=white)
![Channels](https://img.shields.io/badge/WebSockets-Channels-0A66C2?style=flat-square)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?style=flat-square&logo=docker&logoColor=white)
![Cloud Run](https://img.shields.io/badge/Cloud_Run-deployed-4285F4?style=flat-square&logo=googlecloud&logoColor=white)

**By Ivan Miziuk and Akash**

</div>

---

## 🕹️ How to play

| At a glance | |
|:--|:--|
| 🎮 **Modes** | Solo vs a bot · 2-player online rooms |
| ⏱️ **Length** | 20 rounds |
| 🪙 **Start** | 10 tokens (T) · $0 |
| 🏆 **Win** | Highest worth: cash + tokens × $10 + what you paid for your tiles |

- **The board:** a ring of 24 tiles. Roll the die, move, repeat.
- **Tiles:** **T→$** sells tokens ($10 each) · **$→T** buys tokens · **Gamble** doubles or halves your
  tokens · **Event** draws a random card (money, tokens, swap places, free upgrade, storm, …).
- **Buy a tile** ($50) on any tile but Start; the other player pays you rent when they land there.
  **Upgrade** your tile ($50, up to 2 times) — each ★ adds $10 rent.
- **Play** is you vs a bot. **Online:** log in, create a room, send the code to a friend, then take
  turns (Roll, choose, Buy/Upgrade, End turn). Many rooms can run at once.
- Logged-in players' finished games go to the **Leaderboard**.

## 🗺️ Plan

Stack: Django + Channels (WebSockets), deployed on Google Cloud Run. Each feature lives in its own
Django app, so we rarely edit the same files.

| Step | Who | Branch | What | Needs | Status |
|:--:|:--|:--|:--|:--|:--:|
| 0 | Ivan | `ivan/skeleton` | Django + Channels project, all apps routed, Dockerfile, `GameResult` model | – | ✅ |
| 1 | Ivan | `ivan/*` | The game (`game/`), single player vs bot | 0 | ✅ |
| 1 | Akash | `akash/login` | Sign up / login / logout (`accounts/`, Django auth) | 0 | ✅ |
| 2 | Ivan | `ivan/multiplayer` | Online 2-player rooms and turns over WebSockets (`game/online.py`, `game/consumers.py`) | game + login | ✅ |
| 3 | Akash | `akash/leaderboard` | Leaderboard page (`leaderboard/`) reading finished games | `GameResult` | ✅ |
| 4 | Akash | `akash/deploy`, `akash/persistent-db` | Cloud Run deploy, database kept in a storage bucket | 0 | ✅ |
| 5 | Akash | `akash/style` | Styling | all | ⏳ |

### 🤝 Shared contract: `GameResult`

The only place the game and the leaderboard meet. The game saves one row per player when a match
ends; the leaderboard only reads these rows (it can be built against fake rows before multiplayer is
done).

| Field | Type | Meaning |
|:--|:--|:--|
| `player` | FK to `User` | who played |
| `score` | integer | final score |
| `won` | boolean | won the match |
| `finished_at` | datetime | when the match ended |
| `room` | FK to `Room`, empty | online room of the match (empty vs the bot) |

Other models in `game/`: **`Room`** (online game, state as JSON) and **`Seat`** (FK to `Room` and
`User`: who sits in p1/p2).

> **Contract rule:** change this table first, in its own pull request, if a field has to change.

## 🚀 Setup

Python 3.12+.

**macOS / Linux**

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

**Windows**

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py runserver
```

Open <http://127.0.0.1:8000>. To test online play, sign up two accounts in two browsers (or
`localhost` and `127.0.0.1`, which keep separate logins) and join the same room.

**Docker:**

```bash
docker build -t game .
docker run -p 8080:8080 game
```

Open <http://localhost:8080>.

## ☁️ Deploy

Live: <https://monopoly-gamble-162764310902.us-west1.run.app>

Deploy `main` from this folder (requires `gcloud` login and Docker):

```bash
export HOST=monopoly-gamble-162764310902.us-west1.run.app
export IMG=us-west1-docker.pkg.dev/chess-512523/chess/chess:latest
export BUCKET=chess-512523-monopoly-gamble-db
# Once only: create the bucket and let the Cloud Run service account use it.
gcloud storage buckets create "gs://$BUCKET" --project chess-512523 --location us-west1
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --project chess-512523 \
  --member="serviceAccount:162764310902-compute@developer.gserviceaccount.com" \
  --role="roles/storage.objectUser"
gcloud auth configure-docker us-west1-docker.pkg.dev
docker build -t "$IMG" .
docker push "$IMG"
gcloud run deploy monopoly-gamble --project chess-512523 --region us-west1 --image "$IMG" \
  --allow-unauthenticated --min-instances 1 --max-instances 1 --port 8080 --execution-environment gen2 \
  --add-volume name=db,type=cloud-storage,bucket="$BUCKET" \
  --add-volume-mount volume=db,mount-path=/data \
  --set-env-vars "DJANGO_SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(50))'),DJANGO_DEBUG=0,DJANGO_ALLOWED_HOSTS=$HOST,DJANGO_CSRF_TRUSTED_ORIGINS=https://$HOST,DJANGO_DB_PATH=/data/db.sqlite3"
```

Open <https://monopoly-gamble-162764310902.us-west1.run.app/game/> and roll once to check it works.

- `--min-instances 1 --max-instances 1` (class rule): exactly one server, always on. Online rooms
  send live updates through one server's memory (in-memory channel layer).
- The bucket mounted at `/data` keeps the SQLite database, so users and results survive redeploys.
  To test it, sign up, redeploy, then log in with the same account.

## 🌿 How we work

1. **Pull first:** `git switch main` then `git pull`
2. **New branch per task:** `git switch -c <owner>/<short-task>` (e.g. `ivan/game`, `akash/login`)
3. **Commit small,** one-line messages: `Add login form`
4. **Push and open a pull request** into `main`: `git push -u origin HEAD` then `gh pr create --fill`
5. **The other person looks it over,** then **Squash and merge**. The branch is deleted automatically.

> `main` is protected: no direct pushes, every change goes through a pull request.
> Never commit secrets: keep keys and passwords in `.env` (ignored by git).
