# Closures

A closure is a function together with the variables from the scope where it was created, and those variables stay alive for as long as the function does.
For example, `make_counter()` sets `count = 0` and returns an inner function `increment` that adds one to `count`.
After `make_counter()` has returned, calling `increment()` three times gives 1, 2 and 3, because `count` is still alive inside the closure.
