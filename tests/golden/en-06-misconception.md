# Configuring the client

Create the settings once: `const settings = { retries: 3, timeout: 1000 };`.
When the user turns on slow-network mode, set `settings.timeout = 5000;` and every request after that waits longer.
The retry loop reads `settings.retries` before each attempt.
