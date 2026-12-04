# The event loop in Python

An **event loop** lets a Python program manage many tasks that spend time waiting—for example, for a network response, a database query, or a timer.

The key idea is **cooperative multitasking**: a task runs until it reaches a point where it can’t proceed without waiting. It then gives control back to the event loop, which can run another ready task.

## A simple example

```python
import asyncio


async def greet(name):
    print(f"Hello, {name}")
    await asyncio.sleep(1)
    print(f"Goodbye, {name}")


async def main():
    await asyncio.gather(
        greet("Alice"),
        greet("Bob"),
    )


asyncio.run(main())
```

A typical output is:

```text
Hello, Alice
Hello, Bob
Goodbye, Alice
Goodbye, Bob
```

Both greetings take roughly **one second total**, not two. While each task is waiting at `asyncio.sleep(1)`, the event loop can run the other.

## What the keywords mean

- **`async def`** defines a *coroutine function*. Calling it creates a coroutine object; it doesn’t immediately run the function.
- **`await`** waits for an awaitable operation to finish. If that operation needs to wait, control can return to the event loop.
- **`asyncio.run(...)`** creates an event loop, runs the supplied coroutine, and closes the loop afterward.
- **`asyncio.gather(...)`** runs multiple awaitables concurrently and waits for all of them to finish.

Conceptually, the loop repeatedly:

1. Runs tasks that are ready to make progress.
2. Lets tasks pause when they await something that isn’t ready.
3. Watches for waiting operations to complete.
4. Resumes the corresponding tasks.

## Concurrent does not necessarily mean parallel

In the usual `asyncio` setup, Python code in these tasks runs on a **single thread**. The tasks take turns; the event loop does not automatically run Python code on multiple CPU cores.

Async is especially useful for **I/O-bound** work, where the program spends much of its time waiting. It is not automatically helpful for CPU-heavy work such as image processing or large calculations.

## Avoid blocking the loop

Because tasks share the loop’s thread, ordinary blocking code stops other tasks from progressing:

```python
import time

async def bad():
    time.sleep(5)  # Blocks the event-loop thread
```

For an async delay, use:

```python
async def better():
    await asyncio.sleep(5)  # Allows other tasks to run
```

For a blocking function that has no async equivalent, you can often move it to a worker thread with `await asyncio.to_thread(blocking_function)`. For CPU-heavy work, a separate process may be more appropriate.

**In short:** the event loop coordinates tasks that voluntarily pause while waiting, so other tasks can use that time.
