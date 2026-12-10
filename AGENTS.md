# Instructions for AI coding assistants

Read this before changing anything. The plan, owners and the `GameResult` contract are in `README.md`.

## Project
- CSCI 565 (server-side web) final project by **Ivan** and **Akash**: a browser game with login,
  multiplayer and a leaderboard.
- Stack: Django + Django Channels (WebSockets), Docker, deployed on Google Cloud Run.
- Game: TBD (update this line when chosen).

## Who owns what
Ask your human which person you are working for, then stay inside that person's area.

| Area | Owner | Folder |
|---|---|---|
| Project setup, settings, Dockerfile, deploy | Ivan | project package, `Dockerfile` |
| Game (single player) + multiplayer | Ivan | `game/` |
| Sign up / login / logout | Akash | `accounts/` |
| Leaderboard | Akash | `leaderboard/` |

- Do not edit the other person's folder. If you need a change there, say so and stop.
- `GameResult` (see `README.md`) is the shared contract. Do not change its fields inside a feature branch;
  a field change is its own small pull request, agreed by both people.

## Git workflow (required)
1. Start from fresh main: `git switch main` then `git pull`.
2. One branch per task: `<owner>/<short-task>`, e.g. `ivan/game`, `akash/login`.
3. Small commits, **one short line** each (`Add login form`). No message body.
4. Push and open a pull request into `main`: `git push -u origin HEAD`, then `gh pr create --fill`.
5. `main` is protected: never push to it directly, never force push. Merge is **squash only**.
6. Only commit or push when your human asks you to.

## Commits must look like the human's own work
- No `Co-Authored-By` trailers, no AI names or emails in commits, PR text or committed files.
- Commit only files the app needs to run (code, templates, static files, migrations, `requirements.txt`,
  `Dockerfile`). Keep personal notes, scratch scripts and AI chat logs out of the repo.

## Code rules
- Each feature is its own Django app; register it in `INSTALLED_APPS` and include its `urls.py` from the
  project `urls.py` (that one-line include is the only allowed edit outside your folder).
- Use Django's built-in `User` and auth views; no custom user model.
- Secrets and settings come from environment variables (`.env` locally, never committed).
- Commit migrations together with the model change that needs them.
- Keep the app runnable after every merge: `python manage.py runserver` must start and the home page must load.
- When you add a run step, update the **Setup** section of `README.md` in the same pull request.

## Before opening a pull request
- `python manage.py check` passes and `python manage.py makemigrations --check` reports no missing migrations.
- You opened the changed pages in a browser and they work.
- The PR description says what changed and how to test it (template in `.github/`).
