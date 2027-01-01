# Election market research handoff

This is an undergraduate research project based on Vikram Ravi’s proposal, *Implied Correlation in Election Markets*. The primary question is whether prices for individual 2026 congressional races and aggregate seat totals can reflect one coherent set of beliefs. Forecasting tomorrow’s Senate control price is a secondary experiment.

## Start here

1. Read the [project overview](README.md) and [overall findings](https://kapoorsuvan-cpu.github.io/election-market-correlation/#findings). For offline work, read the `findings`, `limits` and `requests` sections of [the report template](site/report.html). The generated page embeds large data arrays.
2. Check `git status --short --branch` and `git log -3 --oneline` in a checkout. Preserve teammates’ changes. If you only have a repository link, use the files on the linked branch and say which checks you could run.
3. Follow the teammate’s requested task. If they only shared the link, summarize the project, current evidence and open question, then ask what they want to work on. A repo link alone does not authorize publishing, fetching new datasets or spending money.

## Where to work

| Task | Start with | Check against |
| --- | --- | --- |
| Race prices, timestamps and contract mapping | [panel.py](scripts/panel.py) and [fetch.py](scripts/fetch.py) | [Data sources and methods](docs/reproduction.md#approach-and-scope) |
| Price correlations, stationarity, lead–lag and seat model | [models.py](scripts/models.py), [extensions.py](scripts/extensions.py) and [venues.py](scripts/venues.py) | [Diagnostics](outputs/extensions.json) |
| Joint consistency of 35 races and ten Senate seat ranges | [coherence.py](scripts/coherence.py) | [Results](outputs/coherence.json) and [enumeration test](tests/test_coherence.py) |
| Text embeddings and market forecasts | [embed_compare.py](scripts/embed_compare.py) and [market_compare.py](scripts/market_compare.py) | [Text scores](outputs/embedding_scores.csv) and [market scores](outputs/market_scores.csv) |
| One-page report | [Template](site/report.html), [charts](site/figures.js) and [styles](site/style.css) | [Compiler](scripts/compile.py) and [offline test](tests/test_report.py) |

See the [script index](scripts/README.md), [output dictionary](outputs/README.md) and [reproduction guide](docs/reproduction.md) for the full pipeline. Published CSVs and JSON summaries live in `outputs/`. Raw downloads, model weights and private experiments stay local.

## What the current snapshot establishes

- The August 1–November 2, 2026 panel covers 35 Senate and 426 House races. Only nine daily closes have quotes for every Senate race and seat range. These are observations of one election.
- The median correlation of Senate daily price changes was about 0.04. The November 2 fitted latent correlation was 0.53. These measure different things. The one-factor model reduced pricing error by a median 62% versus independence, but independence scored better on the final election forecast.
- Seven of nine complete closes failed because the seat bids alone exceeded 100%. Adding the race quotes created zero further failures. The other two closes admitted a joint distribution under the assumed seat mapping. The 51- and 52-seat prices alone were compatible with the race midpoints on all nine dates. Avoid claiming arbitrage or causality from these results.
- The neural network forecasts the next daily change in Democratic Senate control price, in percentage points. The fixed split uses 53 training days and 33 test days. The race-price variant lowered mean absolute error from 1.033 to 0.925 on the reused test window. It performed worse in September validation. Preserve time ordering, fit transforms on training rows only and flag any comparisons made after inspecting test results.

## Highest-priority open question

Did the ten bids actually coexist at tradeable size? The October 23 bids summed to 103.9%. Compare that date with October 25 and November 2. The [Kalshi request](https://kapoorsuvan-cpu.github.io/election-market-correlation/#requests) specifies synchronized depth, order events, timestamps, fees, outages and settlement rules. Daily and hourly candles cannot reconstruct this history. Verify party versus caucus treatment before linking contract payoffs. Keep any restricted exchange records out of Git.

## Safe local workflow

Run commands from the repository root with Python 3.13. For a read-only check of the published snapshot, run `python3 tests/test_report.py`. It builds in a temporary directory with the standard library. For the probability solver, install [the core dependencies](requirements.txt) as described in the guide and run `python3 tests/test_coherence.py`.

For presentation edits on a fresh checkout, recover the embedded inputs once, edit the files in `site/`, then compile and check the result.

```sh
python3 scripts/snapshot.py
# Make the requested changes in site/ before compiling.
python3 scripts/compile.py
python3 tests/test_report.py
git diff --check
```

**Snapshot overwrites local results.** It replaces `outputs/analysis.json` and `outputs/venues.json` with the published versions. Skip that step if working with fresh analysis. For a data refresh, follow [the reproduction guide](docs/reproduction.md) in order, including the forecasting steps when inputs change. Check the narrative, sample sizes and assumptions against regenerated outputs before publishing. Investigate failed assertions instead of removing them.

Keep the report concise and on one page. Edit its sources and regenerate [index.html](index.html) together. Check affected controls at desktop and phone widths. GitHub Pages serves the root page from `main`. When publication is requested, verify the deployed version and report what changed, what passed and what remains uncertain.
