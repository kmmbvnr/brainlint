# Значение по умолчанию в Python

Напишем функцию, которая добавляет тег в список; сам список можно не передавать.

```python
def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags

print(add_tag("python"))  # ['python']
print(add_tag("django"))  # ['python', 'django']
```

Теперь добавим в функцию проверку, чтобы пустой тег не попадал в список.
Для этого достаточно строки `if not tag: return tags` в начале функции.
