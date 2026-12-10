# CSCI 565 Final Project

Server-side web project for CSCI 565 by Ivan Miziuk and Akash.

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
