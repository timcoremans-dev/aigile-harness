# Example maps

One file per story, named after its key: `examples/<KEY>-<n>.md`. The file is the master
copy; the post-it board is generated from it.

Card IDs make the map traceable. Every green example gets at least one Gherkin scenario,
tagged with the example's ID (for example `@ex-SGM-12-R1-E2`), and CI checks that none is
missing.

Gates:

- Any open red question blocks writing Gherkin.
- More than 6 rules: the facilitator proposes a split.
- The PO approves the map before Gherkin is written.

Copy `_template.md` to start a new map.
