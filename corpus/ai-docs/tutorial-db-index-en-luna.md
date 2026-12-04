# Database indexes, explained for a front-end developer

A database index is a data structure that helps the database find rows without checking every row in a table.

Think of a table as a book and an index as the book’s index at the back. Without it, finding every mention of “React” means reading every page. With it, you can look up “React” and jump to the relevant pages.

## What happens without an index

Suppose your ORM runs:

```sql
SELECT * FROM users WHERE email = 'ada@example.com';
```

If `users` has no index on `email`, the database may check each row until it finds a match. This is called a **table scan**.

For a small table, that may be perfectly fine. For a table with millions of rows, it can be slow.

## What an index changes

If there’s an index on `email`, the database can use it to locate matching rows much faster:

```sql
CREATE INDEX users_email_idx ON users (email);
```

In an ORM, you might define the same thing in a model or migration. The ORM is just expressing a database instruction; the database does the indexing and query planning.

Indexes are especially useful for columns that appear often in:

- `WHERE` conditions
- `JOIN` conditions
- `ORDER BY` clauses
- Sometimes `GROUP BY` clauses

## Indexes have a cost

Indexes aren’t free:

- **They use storage.**
- **They make writes slower.** When a row is inserted, updated, or deleted, the database may need to update relevant indexes too.
- **They don’t help every query.** The database chooses whether to use an index. For some queries, scanning the table is faster.

So the goal isn’t “index everything.” It’s “index columns that help important queries.”

## A few common types

### Single-column index

Useful when you frequently filter or sort by one column:

```sql
CREATE INDEX orders_created_at_idx ON orders (created_at);
```

### Unique index

Enforces that no two rows have the same value, and can also make lookups faster:

```sql
CREATE UNIQUE INDEX users_email_unique ON users (email);
```

A database constraint such as `UNIQUE` commonly creates an index behind the scenes.

### Composite index

An index covering multiple columns:

```sql
CREATE INDEX orders_user_status_idx ON orders (user_id, status);
```

The **column order matters**. This index is generally useful for queries filtering by `user_id`, or by both `user_id` and `status`. It usually won’t help as much with a query filtering only by `status`.

A useful rule of thumb: put the columns your queries use first, and check the database’s documentation and query plans for details.

## How this relates to ORM queries

This ORM call:

```js
User.findOne({ where: { email } });
```

might become a SQL query that filters on `email`. The ORM doesn’t automatically make that filter fast. If the database has no suitable index, it may still scan the whole table.

Likewise, adding an index won’t fix every performance problem. The query might be slow because it returns too many rows, joins poorly, or does expensive work after fetching results.

## How to tell whether an index is helping

Use the database’s query-plan tool, often called `EXPLAIN` or `EXPLAIN ANALYZE`. It shows how the database intends to run—or actually ran—a query, including whether it used an index or scanned a table.

Don’t add indexes based only on guesswork. Look at your slow queries, inspect their plans, and test changes with realistic data.

## In short

An index is a trade-off: **faster reads for some queries, in exchange for extra storage and slower writes**. As an ORM user, you can think of indexes as database-level support for the query patterns your application uses most often.
