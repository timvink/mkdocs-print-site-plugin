# Code

## Code blocks

``` py title="bubble_sort.py" linenums="1" hl_lines="2 3"
def bubble_sort(items):
    for i in range(len(items)):
        for j in range(len(items) - 1 - i):
            if items[j] > items[j + 1]:
                items[j], items[j + 1] = items[j + 1], items[j]
```

``` yaml
theme:
  features:
    - content.code.annotate # (1)!
very_long_line: "Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore magna aliqua"
```

1.  :man_raising_hand: A code annotation.

Inline code: `#!python range()`.

## Annotations

Another annotated paragraph, (1) on the code page.
{ .annotate }

1.  An annotation on the code page.

## Content tabs

=== "Python"

    ``` py linenums="1"
    print("Hello from a tab")
    ```

=== "C"

    ``` c
    printf("Hello from a tab");
    ```

## Footnotes

Code has a footnote.[^1]

[^1]: The code footnote.
