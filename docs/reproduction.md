# Reproducing the analysis

Run these commands from the repository root with Python 3.13. The commands below fetch public source data into an ignored cache. Each API has its own availability window. The first run can take several minutes.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/fetch.py
python scripts/extra.py
python scripts/waves.py
python scripts/news.py
python scripts/build.py
python scripts/venues.py
python scripts/extensions.py
python scripts/coherence.py
python tests/test_coherence.py
python scripts/compile.py
```

The shipped page freezes the results retrieved December 30, 2026 UTC. API retention, archives, ticker classification, pagination and label revisions may change. A changed sample can trigger an assertion. Recheck narrative values after refreshing. To modify just the presentation, recover the two original input objects from the shipped page before running compile.py.

```sh
python scripts/snapshot.py
python scripts/compile.py
```

## Approach and scope

- extensions.py uses the frozen input objects and cached Kalshi candles to calculate principal components, rolling and event correlations, liquidity screens, paired block bootstrap intervals, compatible correlation ranges and leave-one-bucket-out errors. The report links the event sources. The checked-in [extensions.json](../outputs/extensions.json) supports offline presentation edits. Refresh narrative values manually after changing the sample.
- Based on Vikram Ravi’s proposal *Implied Correlation in Election Markets*. The report compares price movement, model-implied outcome dependence, and a short predictive experiment. These measure different quantities.
- fetch.py, extra.py and waves.py pull [Kalshi](https://docs.kalshi.com/) historical and current candles, including hourly Senate data. panel.py aligns observations, excluding missing and invalid quotes. The House selection combines KXHOUSERACE and individual series using identifiers from the campaign archive. Race matrix CSV downloads are computed in the browser.
- models.py contains stationarity and lag tests, the one-factor Senate model and sentiment experiment. The reported sensitivity adds one baseline seat. It is a hypothetical scenario. The Senate score uses the settled top bucket for KXDSENATESEATS-27-ABOVE52. The single realized election cannot validate a correlation estimator.
- [Midterm Messaging 2026](https://doi.org/10.5281/zenodo.24150903), © 2026 Oliver Barbeau, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Candidate identifiers and X and YouTube tone labels are filtered, recoded and aggregated. Video passage scores are averaged per upload, then per day. No individual posts or transcripts are republished. The YouTube ablation reuses the original 33 evaluation days and is exploratory. news.py scores [Guardian midterm archive](https://www.theguardian.com/us-news/us-midterm-elections-2026) headlines with VADER using article URL dates.
- venues.py uses Polymarket Gamma event metadata and Data API v2 hourly prices, excluding zero-resolution snapshots. To compare Kalshi and Polymarket, mask all unavailable points in both series before computing differences. Medians use 15 distinct pairs from the six races displayed in the default Senate matrix. The exchange comparison does not establish identical settlement rules.

## Pooled Senate experiment

This exploratory analysis is separate from the published report. Run `python scripts/pooled.py` after building the panel to reproduce its results. The committed [social_features.csv](../outputs/social_features.csv) contains aggregated counts and VADER tone, keyed by state and forecast origin. Content was posted one Eastern calendar day earlier. The 25 Reddit and 23 TikTok searches used the state name followed by “Senate race 2026” on Monid's free endpoints on January 1, 2027 UTC. The rolling windows were this-year and last-6-months respectively, with caps of 25 and 20 results per search. No usernames, raw posts or keys are included. scripts/social.py documents the transformation from search outputs. Rankings and availability can change.

The model uses a single hidden layer with tanh activation and Adam. Each feature set was tuned separately, choosing 4 or 12 units, L2 penalty 0.1 or 1, and 10, 30, 60 or 100 passes by minimum pooled validation MAE over September 1–14 and 15–30. Three seeds per setting and ten final seeds. The two validation training samples stop before their respective target windows. Test dates were excluded from fitting and selection.


## Senate consistency test

[Tan and Xiao (2026)](https://arxiv.org/abs/2611.13427) fit adjusted House probabilities. Our additional feasibility test uses unnormalized Senate bid and ask intervals. Run scripts/coherence.py after fetching the daily and hourly candles. The output separates failures of the bucket sum alone (bucket), further failures after imposing race bounds (joint), and feasible observations (pass). Unavailable prices are unrestricted. Only rows with all 45 quotes enter the main table. Hourly dates are UTC end times and daily dates are Eastern trading days.

For bucket b with win limits L and U, assign probability q and joint probabilities x_i for winning race i in that bucket. Require 0 ≤ x_i ≤ q and Lq ≤ sum(x_i) ≤ Uq. Across buckets q sums to one and each race total lies in its quote. Conditional on positive q, the feasible cube slice has binary vertices because two fractional coordinates permit opposite perturbations and a single fractional coordinate cannot bind an integer sum. Thus the 360 variables represent all possible joint laws for purposes of this test.

The pair check fixes the race and two seat midpoints and drops the other eight bucket constraints. The fixed check uses race midpoints and all bucket intervals. The alt check uses a 35-seat baseline. For excess bids, minimal verifies that a solution attains the sum-of-bids lower bound on total downward adjustment with the two disputed bids unchanged. On passing dates it checks that no adjustment is needed. The enumeration test compares the compact formulation with an explicit distribution over all ten-race states.

## Text embeddings and next-day forecasts

The standalone page uses [forecasts.csv](../outputs/forecasts.csv) and [weekly.csv](../outputs/weekly.csv) with the validation and evaluation results in [embedding_scores.csv](../outputs/embedding_scores.csv). The original forecasts remain in the page for replication checks. To reproduce the embedding experiment after building the original report inputs, run the following from the repository root. The encoder uses local CPU inference after the public files are downloaded.

```sh
python -m pip install torch==2.13.0 transformers==5.14.1 tokenizers==0.22.2
mkdir -p cache/embeddings/minilm
for name in youtube bluesky; do
  curl -fLsS "https://raw.githubusercontent.com/OliverBarbeau/midterm-messaging-2026-data/main/text/$name.csv.gz" -o "cache/embeddings/$name.csv.gz"
done
for name in config.json tokenizer.json model.safetensors; do
  curl -fLsS "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/$name" -o "cache/embeddings/minilm/$name"
done
python scripts/embed_prepare.py
python scripts/embed_encode.py
python scripts/embed_compare.py
python scripts/compile.py
```

[MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) encodes 254-token segments with two special tokens. We pool over unpadded tokens and normalize each text vector. Transcript passages are averaged within videos before daily aggregation. Campaign texts come from the Midterm Messaging archive credited above. Headline text is recovered from the same cached Guardian archive used for the original model. All models use prices. All tone means counts and tone for X, YouTube and news. All vectors means YouTube, news and Bluesky.

September validation compares one, two or four principal components per source within each embedding model. The chart defaults to the best September embedding model. Fixed forecasts use 53 observations. Weekly forecasts keep those settings and expand training every seven days. The reported uncertainty interval uses the fixed predictions and a paired four-day circular block bootstrap against the original YouTube model. Repeated use of the test dates and selection across models limit inference.

## Additional market inputs

After the embedding steps, run the following from the repository root with the original daily candles in cache.

```sh
python scripts/market_features.py
python scripts/market_compare.py
python scripts/compile.py
```

The routine verifies all three unmodified baselines against the published forecasts before comparing new inputs. It reuses their network architecture, seeds and embedding dimensions. Prices means the four control-market features. Embeddings adds the three text sources. Tone and embeddings adds all original tone and count features and uses four components per embedding source. In [market_scores.csv](../outputs/market_scores.csv) the delta is the change in mean absolute error against the matching baseline, with paired four-day circular block bootstrap intervals. Negative values favor the added features. These intervals omit selection uncertainty. The same 33 dates were examined repeatedly.

Individual prices includes two training-window principal components each for Senate and House price levels and changes, plus chamber averages and standard deviations of daily changes and quote coverage. Levels permit three days of carry-forward. Changes require both closes. Correlations uses two components of the trailing Senate pair matrix plus median correlations between races and with chamber control for both chambers. Windows use at most 14 changes and require five matched changes. Volume and spreads use log one plus summed volume and median spreads for each control, race group and Senate seat group among usable quotes. The implied proxy uses the latest observed prices with the age of the oldest quote. Recent implied replaces estimates with missing values if any quote exceeds three days and includes an availability indicator. Missing inputs use training means or zero for empty columns. The last six comparisons within each baseline are follow-up checks after reviewing the first ten. Only the two highlighted additions to the embedding baseline are exported in [market_forecasts.csv](../outputs/market_forecasts.csv).
