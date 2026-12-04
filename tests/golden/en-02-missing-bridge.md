# Why switching branches is fast

Git does not store your project as a chain of changes.
Each commit records a full snapshot of every file, and identical files are stored only once.
Therefore, switching to a branch that is a year old takes about a second, even in a large repository.
