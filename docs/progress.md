# Progress callback

`render_list()` takes an optional `progress_callback`, so you can report progress
while it generates a large number of strings.

The callback receives two integers, `(current, total)`: the number of strings
generated so far and the number requested. It is called after every attempt.
With `unique=True`, `current` does not go up when an attempt produces a
duplicate.

```python
def report(current, total):
    if current % 10000 == 0:
        print(f"{current} of {total}")


SG(r"[\w]{20}").render_list(100000, unique=True, progress_callback=report)
```

`render_set()` does not support a progress callback.
