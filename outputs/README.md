# Research outputs

Forecasts predict the next daily change in the Democratic Senate control price. Errors and changes are in percentage points. Lower error is better.

| File | Contents |
| --- | --- |
| [forecasts.csv](forecasts.csv) | Observed changes and daily forecasts from models trained through September 30 |
| [weekly.csv](weekly.csv) | Forecasts for the same dates with weekly retraining |
| [embedding_scores.csv](embedding_scores.csv) | Validation and test errors for text and price models |
| [market_forecasts.csv](market_forecasts.csv) | Daily predictions after adding race prices and other market inputs |
| [market_scores.csv](market_scores.csv) | Errors and uncertainty intervals for 48 model and feature combinations |
| [social_features.csv](social_features.csv) | Daily Reddit and TikTok counts and tone by race for the separate pooled experiment |
| [coherence.json](coherence.json) | Linear programming checks for Senate race and seat prices |
| [extensions.json](extensions.json) | Rolling correlations, event windows, exchange comparisons and seat model sensitivity |

The build also writes local copies of `analysis.json`, `venues.json` and `headlines.csv` here. Git ignores these intermediate files. Raw downloads and model weights stay in the local `cache/` directory.

[Report](https://kapoorsuvan-cpu.github.io/election-market-correlation/) · [Reproduction instructions](../README.md#reproduction)
