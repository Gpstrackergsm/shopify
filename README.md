# Psy-Cho Shopify theme

This repository is the live theme for the Psy-Cho store. Shopify syncs the
`main` branch, so anything merged to `main` goes live.

## Layout

| Folder | What it holds |
| --- | --- |
| `layout/` | `theme.liquid`: page frame, tracking scripts, header and footer |
| `templates/` | One file per page or product type. Bundle pages mostly just render a snippet |
| `snippets/` | Page designs and shared pieces |
| `assets/` | CSS, JavaScript and images |
| `config/`, `locales/` | Theme settings and text |

Key shared snippets:

- `bundle-landing.liquid`: the 8-book bundle page used by 14 bundles. Each
  bundle's own snippet only lists its books, colours and text.
- `bundle-missing-book.liquid`: message shown when a bundle book is missing.
- `shop-common.liquid`: cart drawer, sticky cart bar and add-to-cart code.
- `book-card.liquid`: the book tile used in grids.

## Daily book check

`.github/workflows/check-bundle-books.yml` runs
`scripts/check_bundle_books.py` every day and after theme changes. It fails,
and GitHub emails you, if a bundle links to a product that no longer exists
in the store. Run it any time from the Actions tab, or locally:

```bash
python3 scripts/check_bundle_books.py
```

Only theme files belong here. Keep emails, product CSVs and other material
elsewhere.
