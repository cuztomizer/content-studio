# Storyline records

One JSON file per comic storyline, named `<id>.json`, following [`schemas/storyline.schema.json`](../schemas/storyline.schema.json). The field guide, lane-by-lane search examples and the rules (own words, verification levels, public numbers only) are in [`docs/STORYLINE_BANK.md`](../docs/STORYLINE_BANK.md).

After editing a record:

```
python3 scripts/storylines.py validate
python3 scripts/storylines.py build
```

Commit the record together with the rebuilt `docs/storylines.json` and `wiki/storylines/` pages. CI fails when they are stale.
