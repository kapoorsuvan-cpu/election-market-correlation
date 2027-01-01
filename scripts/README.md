# Analysis scripts

Run scripts from the repository root. See the [reproduction guide](../docs/reproduction.md) for dependencies and command order.

| Stage | Scripts |
| --- | --- |
| Collect Kalshi markets | [fetch](fetch.py), [extra](extra.py), [waves](waves.py) |
| Prepare prices and headlines | [panel](panel.py), [news](news.py) |
| Estimate dependence and compare exchanges | [models](models.py), [build](build.py), [venues](venues.py), [extensions](extensions.py) |
| Test Senate price consistency | [coherence](coherence.py) |
| Prepare text and train neural networks | [embed_prepare](embed_prepare.py), [embed_encode](embed_encode.py), [embed_compare](embed_compare.py) |
| Compare market inputs | [market_features](market_features.py), [market_compare](market_compare.py) |
| Explore social data separately | [social](social.py), [pooled](pooled.py) |
| Recover the snapshot and build the report | [snapshot](snapshot.py), [compile](compile.py) |
