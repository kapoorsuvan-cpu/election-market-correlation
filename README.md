# Implied correlation in the 2026 congressional elections

[Read the one-page report](https://kapoorsuvan-cpu.github.io/election-market-correlation/). The self-contained index.html also works offline. It is a fixed research snapshot, not a trading application. See the final section for outstanding data requests.

## Reproduction

Use Python 3.13 from this directory. The commands below fetch public source data into an ignored cache. Each API has its own availability window. The first run can take several minutes.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/fetch.py
python src/extra.py
python src/waves.py
python src/news.py
python src/build.py
python src/venues.py
python src/extensions.py
python src/compile.py
```

The shipped page freezes the results retrieved December 30, 2026 UTC. API retention, archives, ticker classification, pagination and label revisions may change. A changed sample can trigger an assertion. Recheck narrative values after refreshing. To modify just the presentation, recover the two original input objects from the shipped page before running compile.py.

```sh
python src/snapshot.py
python src/compile.py
```

## Approach and scope

- extensions.py uses the frozen input objects and cached Kalshi candles to calculate principal components, rolling and event correlations, liquidity screens, paired block bootstrap intervals, compatible correlation ranges and leave-one-bucket-out errors. The report links the event sources. The checked-in extensions.json supports offline presentation edits. Refresh narrative values manually after changing the sample.
- Based on Vikram Ravi’s proposal *Implied Correlation in Election Markets*. The report compares price movement, model-implied outcome dependence, and a short predictive experiment. These measure different quantities.
- fetch.py, extra.py and waves.py pull [Kalshi](https://docs.kalshi.com/) historical and current candles, including hourly Senate data. panel.py aligns observations, excluding missing and invalid quotes. The House selection combines KXHOUSERACE and individual series using identifiers from the campaign archive. Race matrix CSV downloads are computed in the browser.
- models.py contains stationarity and lag tests, the one-factor Senate model and sentiment experiment. The reported sensitivity adds one baseline seat. It is a hypothetical scenario. The Senate score uses the settled top bucket for KXDSENATESEATS-27-ABOVE52. The single realized election cannot validate a correlation estimator.
- [Midterm Messaging 2026](https://doi.org/10.5281/zenodo.24150903), © 2026 Oliver Barbeau, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Candidate identifiers and X and YouTube tone labels are filtered, recoded and aggregated. Video passage scores are averaged per upload, then per day. No individual posts or transcripts are republished. The YouTube ablation reuses the original 33 evaluation days and is exploratory. news.py scores [Guardian midterm archive](https://www.theguardian.com/us-news/us-midterm-elections-2026) headlines with VADER using article URL dates.
- venues.py uses Polymarket Gamma event metadata and Data API v2 hourly prices, excluding zero-resolution snapshots. To compare Kalshi and Polymarket, mask all unavailable points in both series before computing differences. Medians use 15 distinct pairs from the six races displayed in the default Senate matrix. The exchange comparison does not establish identical settlement rules.

## Pooled Senate experiment

This exploratory analysis is separate from the published report. Run `python src/pooled.py` after building the panel to reproduce its results. The committed social_features.csv contains aggregated counts and VADER tone, keyed by state and forecast origin. Content was posted one Eastern calendar day earlier. The 25 Reddit and 23 TikTok searches used the state name followed by “Senate race 2026” on Monid's free endpoints on January 1, 2027 UTC. The rolling windows were this-year and last-6-months respectively, with caps of 25 and 20 results per search. No usernames, raw posts or keys are included. src/social.py documents the transformation from search outputs. Rankings and availability can change.

The model uses a single hidden layer with tanh activation and Adam. Each feature set was tuned separately, choosing 4 or 12 units, L2 penalty 0.1 or 1, and 10, 30, 60 or 100 passes by minimum pooled validation MAE over September 1–14 and 15–30. Three seeds per setting and ten final seeds. The two validation training samples stop before their respective target windows. Test dates were excluded from fitting and selection.
