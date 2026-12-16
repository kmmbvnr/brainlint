# Saving a draft

If a full disk interrupts a save, reopening the record brings back the old title even though the new one stayed on screen.

A save writes the new title to a temporary file. Only a successful write replaces the main file, which is where reopening reads the title. A failed write discards the temporary file.

The history tab shows a log of every attempt, including the name of the person editing.
