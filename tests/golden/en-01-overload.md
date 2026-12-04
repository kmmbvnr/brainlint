# Waiting without blocking

A web scraper spends most of its time waiting for servers to answer.
With asyncio, each download is a coroutine that suspends at every `await`, handing control back to the event loop, which uses a selector to watch the sockets and resumes whichever coroutine's future has completed.
That is why one thread can keep a hundred downloads in flight.
The rest of this article builds such a scraper step by step.
