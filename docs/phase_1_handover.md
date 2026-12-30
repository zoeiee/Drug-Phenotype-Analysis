# Phase 1 handover

[Provenance](data_sources.md) · [Feature definitions](features.md) · [Primer](project_scope.md) · [Reproduction](../README.md)

All 104 S2 ground-truth rows match Broad, including DMSO. Exclude vehicle to obtain 103 treatments, 38 compounds and 12 classes. The full image inventory covers 13,200 fields and 330 control wells. It contains 802 unannotated compound–dose pairs. A raw subset of 744 original channel files represents 248 fields. Of these, 228 fields from 204 wells (76 control wells) on 19 plates across all 10 weeks supply the 58-feature panel. Twenty additional taxol fields support QC. One vehicle field had no accepted nuclear contours. The supplement contains 454,793 objects from 2,526 nonempty fields, 632 wells including 330 controls, 55 plates and 10 weeks. We use 456 numeric descriptors after column filtering.

Cosine nearest neighbor, equal treatment weight, 38 held-out compound groups, 103 queries per column. Compare training-standardized profiles with additional matched vehicle normalization.

| Source | NSC | NSCB | NSC macro F1 | NSC hit@3 |
|---|---:|---:|---:|---:|
| Raw Python measurements | 50.5% | 31.1% | .496 | 69.9% |
| Vehicle normalized Python | 27.2% | 24.3% | .276 | 46.6% |
| Published measurements | 84.5% | 55.3% | .832 | 91.3% |
| Vehicle normalized published | 69.9% | 46.6% | .676 | 83.5% |

NSCB removes all same-class candidates for 6 cholesterol-lowering and 5 kinase inhibitor treatments. All eleven count as misses. Both changed eligibility and week effects can contribute. Vehicle scaling reduced accuracy. Small control samples and variable MADs are plausible contributors. Supplement coverage differs from the sparse raw panel. See outputs/phase1_metrics.csv for majority, correlation and Euclidean comparisons. The local methods differ from published protocols.

Vehicle-normalized median cosine was .736 for 25 within-treatment well pairs from six compounds, .701 for 462 cross-compound same-mechanism pairs and .379 for 7,355 different-mechanism pairs. For different mechanisms it was .458 within plate, .410 within week and .376 across weeks. The separate taxol QC comparison yielded .691 across 177 cross-week pairs from 20 wells for one dose. Shared wells make pairs dependent. Five Phase 1 tests passed. Keep the fixed split rules, supplement membership and separate panels in Phase 2.
