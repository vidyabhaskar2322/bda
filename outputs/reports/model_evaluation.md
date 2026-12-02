# Earthquake severity model evaluation

- Source: USGS FDSN Event Web Service
- Records: 265,212 (train 191,423; test 73,789)
- Validation: 25% geographic-cell holdout; cells rounded to 1 degree
- Target: Observed earthquake magnitude band (not a future event probability)

| Metric | Score |
|---|---:|
| Accuracy | 0.9408 |
| Weighted precision | 0.9387 |
| Weighted recall | 0.9408 |
| Weighted F1 | 0.9387 |

## Confusion matrix

Rows are observed classes; columns are predicted in the same order.

| Observed \ Predicted | Low Risk | Moderate Risk | High Risk | Critical Risk |
|---|---:|---:|---:|---:|
| Low Risk | 39514 | 523 | 1 | 1 |
| Moderate Risk | 886 | 28045 | 702 | 50 |
| High Risk | 94 | 1536 | 1752 | 378 |
| Critical Risk | 2 | 9 | 188 | 108 |

## Leading feature importances

| Feature | Importance |
|---|---:|
| cat__mag_type_mww | 0.2122 |
| cat__mag_type_mb | 0.1679 |
| num__latitude | 0.1426 |
| num__longitude | 0.1356 |
| cat__mag_type_ml | 0.1351 |
| num__depth_km | 0.0842 |
| cat__mag_type_md | 0.0438 |
| num__hour | 0.0386 |
| num__month | 0.0281 |
| cat__mag_type_mwr | 0.0060 |

## Limitations

This model classifies severity among earthquake records using location, depth and origin-time features. It does not predict whether/when an earthquake will occur, is not calibrated, and is not an emergency warning.
