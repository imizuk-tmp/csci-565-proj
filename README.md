# CSCI 565 Final Project

Server-side web project for CSCI 565 by Ivan Miziuk and Akash.

## Plan

Stack: Django + Channels (WebSockets), deployed on Google Cloud Run. Each feature lives in its own Django app,
so we rarely edit the same files.

| Step | Who | Branch | What | Needs |
|---|---|---|---|---|
| 0 | Ivan | `ivan/skeleton` | Django + Channels project, all apps routed, Dockerfile, `GameResult` model (done) | - |
| 1 | Ivan | `ivan/game`, `ivan/deploy` | The game (`game/`), single player; deploy to Cloud Run | 0 |
| 1 | Akash | `akash/login` | Sign up / login / logout (`accounts/`, Django auth) | 0 |
| 2 | Ivan | `ivan/multiplayer` | Rooms and turns for different players over WebSockets (`game/consumers.py`) | game + login |
| 3 | Akash | `akash/leaderboard` | Leaderboard page (`leaderboard/`) reading finished games | `GameResult` |

### Shared contract: `GameResult`

The only place the game and the leaderboard meet. The game saves one row per player when a match ends;
the leaderboard only reads these rows (it can be built against fake rows before multiplayer is done).

| Field | Type | Meaning |
|---|---|---|
| `player` | FK to `User` | who played |
| `score` | integer | final score |
| `won` | boolean | won the match |
| `finished_at` | datetime | when the match ended |

Change this table first (in its own pull request) if a field has to change.

## Setup

Python 3.12+.

```
python -m venv .venv
.venv\Scripts\activate          (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          (Mac/Linux: cp .env.example .env)
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000. The Play page should say "Server link: ok" (WebSockets work).

Docker: `docker build -t game .` then `docker run -p 8080:8080 game`, open http://localhost:8080.

## Deploy

Live: https://monopoly-gamble-162764310902.us-west1.run.app

Deploy `main` from this folder (requires `gcloud` login and Docker):

```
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
  --allow-unauthenticated --max-instances 1 --port 8080 --execution-environment gen2 \
  --add-volume name=db,type=cloud-storage,bucket="$BUCKET" \
  --add-volume-mount volume=db,mount-path=/data \
  --set-env-vars "DJANGO_SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(50))'),DJANGO_DEBUG=0,DJANGO_ALLOWED_HOSTS=$HOST,DJANGO_CSRF_TRUSTED_ORIGINS=https://$HOST,DJANGO_DB_PATH=/data/db.sqlite3"
```

Open https://monopoly-gamble-162764310902.us-west1.run.app/game/ and check that "Server link: ok" appears.
`--max-instances 1` is required because the game keeps state in one server's memory.
The bucket mounted at `/data` keeps the SQLite database, so users and results survive redeploys.
To test it, sign up, redeploy, then log in with the same account.

## How we work

1. **Pull first:** `git switch main` then `git pull`
2. **New branch per task:** `git switch -c <name>/<short-task>` (e.g. `ivan/login-page`, `akash/db-models`)
3. **Commit small,** one-line messages: `Add login form`
4. **Push and open a pull request** into `main`: `git push -u origin HEAD` then `gh pr create --fill`
5. **The other person looks it over,** then **Squash and merge**. The branch is deleted automatically.

`main` is protected: no direct pushes, every change goes through a pull request.
Never commit secrets: keep keys and passwords in `.env` (ignored by git).
