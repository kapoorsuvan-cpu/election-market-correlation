# Implied correlation in the 2026 congressional elections

[Read the interactive report](https://kapoorsuvan-cpu.github.io/election-market-correlation/) · [Browse the results](outputs/) · [Reproduce the analysis](docs/reproduction.md)

Can prices for individual Senate races explain how traders priced the total number of Democratic seats? We compare Kalshi race and seat contracts, check whether their quotes can fit a single probability distribution, and test forecasts of daily changes in Senate control prices.

**Joining the project or using an AI coding tool?** Start with the [research handoff](AGENTS.md) for the code map, current findings, open questions and local checks.

## Main findings

- A shared factor reduced median pricing error by 62% relative to independence across nine complete daily closes.
- On seven of those dates, Senate seat bids alone exceeded 100%. The other two dates admitted a joint distribution consistent with all 45 quotes under our seat-count assumptions.
- Closing quotes cannot establish whether the prices were available simultaneously at tradeable size.

## Repository guide

| Folder | Contents |
| --- | --- |
| [scripts/](scripts/) | Data collection, market analysis, forecasting and report generation |
| [outputs/](outputs/) | CSV forecasts, model scores, social features and JSON diagnostics |
| [site/](site/) | Report template, charts and styles |
| [tests/](tests/) | Probability checks and offline report build test |
| [docs/](docs/reproduction.md) | Data sources, methods, environment setup and reproduction steps |

## Reproduction

Open [index.html](index.html) offline or use the [full instructions](docs/reproduction.md) to regenerate the results. To rebuild the published snapshot without API calls, run these commands from the repository root with Python 3.13.

```sh
python3 scripts/snapshot.py
python3 scripts/compile.py
```

The snapshot command replaces the local analysis and venue JSON files in `outputs/` with the versions embedded in the report. To check the build without changing local files, run `python3 tests/test_report.py`.

Campaign data adapted from [Midterm Messaging 2026](https://doi.org/10.5281/zenodo.24150903) by Oliver Barbeau under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [methods and sources](docs/reproduction.md#approach-and-scope) for transformations and limitations.
