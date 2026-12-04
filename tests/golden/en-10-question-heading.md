# Pulling changes

## Why does `git pull` sometimes create a merge commit?

`git pull` runs two commands: `git fetch` downloads new commits from the server, and `git merge` joins them into your branch.
If you committed locally while a teammate pushed to the same branch, the two histories have diverged.
Git cannot put one history after the other without rewriting commits, so it joins them with a new commit that has two parents.
That commit is the "Merge branch 'main' of …" line you see in the log.
