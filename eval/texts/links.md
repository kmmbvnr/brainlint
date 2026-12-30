# Archive links

The site has two sections, Arts and Sport. Each page receives its section object as `section`.

To link to the archive, call `section.url("archive")` and use the returned path as the link’s `href`.

| Page | `section.url("archive")` | `url("arts.archive")` |
| --- | --- | --- |
| Arts | `/arts/archive/` | `/arts/archive/` |
| Sport | `/sport/archive/` | `/arts/archive/` |
