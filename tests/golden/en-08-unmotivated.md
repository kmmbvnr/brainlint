# Write-ahead logging

Before PostgreSQL changes a data page, one of the 8 KB blocks a table is stored in, it appends a record of the change to the write-ahead log and flushes that log to disk.
Only then does it report the commit as successful to the client.
The data page itself is written to disk later, sometimes minutes after the commit.
Why go to all this trouble?
Because the power can fail at any moment: a committed transaction must survive it, and a half-written data page would leave the table corrupted.
After a crash, PostgreSQL replays the log and repeats every change that had not reached the data pages yet.
