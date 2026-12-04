# How the JavaScript event loop works

JavaScript runs your code on a single thread, i.e. one statement at a time.
So how does a page stay responsive while it waits for the network?
The answer is the event loop.

## The queue

When an asynchronous operation finishes, e.g. a `fetch()` call, the runtime puts its callback into the task queue.
The event loop takes the next callback from the queue whenever the call stack is empty.

```js
setTimeout(() => console.log("later"), 0);
console.log("now");
```

A delay of zero schedules the timer. JavaScript finishes the current script before it runs the timer callback, so "now" prints first.
Think of a restaurant with one cook and a ticket rail: the cook never cooks two dishes at once.

## Microtasks

Promise callbacks go to a separate microtask queue, which is drained before the next task.
In short, the loop runs one task, then all microtasks, then renders.
