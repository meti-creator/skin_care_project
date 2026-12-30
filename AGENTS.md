# Git workflow for this repository

When working on a requested change, manage branches, commits, merges and pushes
to GitHub automatically. The user has authorized this workflow for this project.
Follow any more specific instructions the user gives for a particular task.
Questions and discussion alone do not need a branch.

## Start a task

- Check the working tree and fetch `origin`. Continue an existing branch for
  related work. For a new task, start a fresh branch from up-to-date `main`.
  Use `git merge --ff-only origin/main` to update local `main`.
- Use short, descriptive names such as `feature/ingredient-analysis`,
  `feature/recommendation-engine`, `feature/price-comparison`,
  `feature/streamlit-dashboard`, `fix/product-matching` or `docs/git-workflow`.
- Preserve unrelated edits and local commits. Keep credentials, Telegram
  sessions, private data and generated databases out of Git.

## Finish a task

1. Make focused commits with descriptive messages. Stage specific paths,
   review the staged diff and record a short progress note in `PROGRESS.md`.
2. Run the offline tests with the project virtual environment. Check the
   branch diff against the latest `origin/main` for unrelated files and
   whitespace errors.
3. Once the work is complete, update local `main` by fast-forward, merge the
   task branch with `git merge --no-ff` and a descriptive message, then verify
   the merged result. Push with `git push origin main` without waiting for a
   separate request. Verify the remote main commit and report the result.
4. Leave incomplete work on its branch. Resolve failures within scope before
   publishing. If a conflict, branch rule or access issue blocks publication,
   preserve the work and report what remains. Never force-push, bypass branch
   protections or publish unrelated commits.
