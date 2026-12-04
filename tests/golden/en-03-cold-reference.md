# Retrying payments safely

Before sending a payment request, the client generates an idempotency key: a random ID that names this one attempt to pay.
The client then sends the request with a timeout of ten seconds.
Networks fail in two different ways here.
Sometimes the request never reaches the server, and nothing happens.
Sometimes the server charges the card, but the response is lost on the way back.
From the client's side, both look the same: a timeout.
A good client waits before retrying, and doubles the wait after each failure.
It also adds a little randomness to the wait, so that thousands of clients do not retry at the same moment.
When the retry goes out, the server sees the same key and returns the first result instead of charging the card twice.
