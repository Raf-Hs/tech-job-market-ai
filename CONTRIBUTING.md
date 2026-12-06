# Contributing

Thanks for considering a contribution. This project values **traceability and
honesty about limits** over feature count.

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Unix: source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_pipeline.py --source all --continue-on-error
python -m dbt.cli.main build --project-dir dbt_project --profiles-dir dbt_project
```

## Ground rules

1. **Never commit data.** `data/` is gitignored. Do not add downloaded
   microdata, full postings or a DuckDB warehouse to the repository.
2. **No fabricated results.** If a source is inaccessible, record it in
   `config/sources.yaml` with status `inaccessible`. Do not simulate its output.
3. **Every number must be reproducible.** If you add a metric, add it to a dbt
   model (or a documented script), not to a document by hand.
4. **Classify with seeds.** Role, country, skill and SOC mappings live in
   `dbt_project/seeds/`, not as constants in Python or SQL.
5. **Keep documentation generated where possible.** `docs/DATA_SOURCES.md` and
   `docs/DATA_DICTIONARY.md` come from `scripts/generate_docs.py`.

## Analytical changes

- Weights live in `dbt_project/dbt_project.yml` under `vars`. Do not hardcode
  them in a model.
- A new index must be bounded 0-1, documented in
  `docs/ANALYTICAL_METHODOLOGY.md`, and covered by `between_bounds` or a
  singular test.
- Distinguish official statistics, postings, surveys, research estimates and
  projections in any text you write.

## Pull request checklist

- [ ] `pytest -q` passes (122 tests with a built warehouse).
- [ ] `dbt build` passes (137 nodes).
- [ ] New SQL has a documented grain and a uniqueness test if it is a fact.
- [ ] No secrets or data files in the diff.
- [ ] Documentation updated or regenerated.
- [ ] The change is described in `CHANGELOG.md` under `Unreleased`.

## Commit style

Conventional prefixes: `feat:`, `fix:`, `test:`, `docs:`, `ci:`, `chore:`.
Small, coherent commits are preferred over one large commit.
