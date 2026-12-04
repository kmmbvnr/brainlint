# Write-ahead logging

What happens to a committed transaction if the power fails a moment later?
It must survive, and if the power fails while a data page, one of the 8 KB blocks a table is stored in, is half-written, the table is corrupted.
So before PostgreSQL changes a data page, it appends a record of the change to the write-ahead log and flushes that log to disk.
Only then does it report the commit as successful to the client.
The data page itself is written to disk later, sometimes minutes after the commit.
After a crash, PostgreSQL replays the log and repeats every change that had not reached the data pages yet.
