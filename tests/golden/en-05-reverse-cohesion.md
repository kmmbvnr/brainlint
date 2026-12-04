# What an index does

A table stores rows in no particular order.
To find the rows where `email = 'ann@example.com'`, the database has to read every row and check it.
This is called a full table scan, and on a table with ten million rows it can take seconds.
An index works like the index at the back of a book: a sorted list of values, each with the page where it appears.
With an index on `email`, the database looks up the value in the sorted list and jumps straight to the matching rows.
