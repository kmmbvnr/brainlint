# Archive links

The site has two sections, Arts and Sport. Each page receives its section object as `section`.

To link to the archive, call `section.url("archive")` and use the returned path as the link’s `href`.

On an Arts page, `section.url("archive")` returns `/arts/archive/`. The shorter call `url("arts.archive")` gives you the same path on that page.
