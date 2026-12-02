# Forecasts and observed prices

All triples are ordered home, draw, away for the regulation-time 1X2 market. An observed market identifies its bookmaker, source capture and observation time. Decimal prices must be finite and above one. Raw implied probability is the reciprocal price. Overround is the sum of those reciprocals minus one. Dividing each reciprocal by that sum gives the normalized market probabilities.

DragonHydra fits donor league frequencies with additive smoothing, same-day batched K=20 Elo and venue-conditioned independent goal rates with team shrinkage. A regularized attack/defence Poisson log-link model adds home and away scoring rates. The Dixon–Coles variant estimates a low-score correlation on the training rows and adjusts the four low-score cells subject to positivity. The ensemble averages available model triples. Fair odds are reciprocals of the ensemble probabilities. Model–market deltas are differences in probability, measured in percentage points.

Unknown teams can use the observed league baseline. Missing league history or a fixture on or before the training cutoff yields NOT_AVAILABLE. Probabilities remain pre-match estimates during in-play viewing. Model agreement describes component spread. It does not measure out-of-sample accuracy. The optional simulation samples the ensemble with a reproducible seed. Price changes compare distinct time-stamped observations from the same bookmaker and source.

MODEL-MANIFEST.json records the training sources, cutoffs and counts. Refresh the compact parameter pack with tools/train.py. The current build does not claim profitability or calibrated in-play skill.

