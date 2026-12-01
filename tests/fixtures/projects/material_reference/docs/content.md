# Content

## Annotations

Lorem ipsum dolor sit amet, (1) consectetur adipiscing elit.
{ .annotate }

1.  :man_raising_hand: An annotation on the content page.

## Content tabs

=== "Python"

    Python tab, linked to the tab on the home page.

=== "JavaScript"

    JavaScript tab, linked to the tab on the home page.

## Data tables

| Method      | Description                          | A very long column header that makes the table wide | Another very long column header | Yet another long column |
| ----------- | ------------------------------------ | --------------------------------------------------- | ------------------------------- | ----------------------- |
| `GET`       | :material-check: Fetch resource      | some_very_long_unbreakable_value_in_a_table_cell_xx | value                           | value                   |
| `PUT`       | :material-check-all: Update resource | value                                               | value                           | value                   |
| `DELETE`    | :material-close: Delete resource     | value                                               | value                           | value                   |

## Diagrams

``` mermaid
graph LR
  A[Start] --> B{Error?};
  B -->|Yes| C[Hmm...];
  B -->|No| E[Yay!];
```

## Grids

<div class="grid cards" markdown>

-   :material-clock-fast:{ .lg .middle } __Set up in 5 minutes__

    ---

    Install with `pip` and get up and running.

-   :fontawesome-brands-markdown:{ .lg .middle } __It's just Markdown__

    ---

    Focus on your content.

-   :material-format-font:{ .lg .middle } __Made to measure__

    ---

    Change the colors and fonts.

</div>

## Images

![Light image](images/light.png#only-light)
![Dark image](images/dark.png#only-dark)

![Lazy image](images/light.png){ loading=lazy }

/// caption
An image with a caption
///

<figure markdown="span">
  ![Figure image](images/light.png){ width="120" }
  <figcaption>A figure caption</figcaption>
</figure>

## Code

``` py linenums="1"
print("Hello from the content page")
```

## Footnotes

Content has a footnote.[^1]

[^1]: The content footnote.
