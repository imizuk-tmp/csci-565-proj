# CSCI 565 Final Project

Server-side web project for CSCI 565 by Ivan Miziuk and Akash.

## Plan

Stack: Django + Channels (WebSockets), deployed on Google Cloud Run. Each feature lives in its own Django app,
so we rarely edit the same files.

| Step | Who | Branch | What | Needs |
|---|---|---|---|---|
| 0 | Ivan | `ivan/skeleton` | Django + Channels project, Dockerfile, hello page live on Cloud Run, `GameResult` model | - |
| 1 | Ivan | `ivan/game` | The game (`game/`), single player, deployed | 0 |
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

_Add run steps here once the stack is set up._

## How we work

1. **Pull first:** `git switch main` then `git pull`
2. **New branch per task:** `git switch -c <name>/<short-task>` (e.g. `ivan/login-page`, `akash/db-models`)
3. **Commit small,** one-line messages: `Add login form`
4. **Push and open a pull request** into `main`: `git push -u origin HEAD` then `gh pr create --fill`
5. **The other person looks it over,** then **Squash and merge**. The branch is deleted automatically.

`main` is protected: no direct pushes, every change goes through a pull request.
Never commit secrets: keep keys and passwords in `.env` (ignored by git).
