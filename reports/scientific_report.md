# What survives a change of compound and experimental week?

## Abstract

Image-derived morphology carried information about the published mechanism annotations in this selected MCF-7 assay. Using measurements released by Ljosa and colleagues, a fixed logistic model classified 93 of 103 held-out treatments correctly. Excluding the query week as well reduced agreement to 52 of 103. On the smaller local microscopy panel, raw handcrafted cosine profiles outperformed the frozen image encoder. Neither the change under week exclusion nor the image ablations isolate causal biological mechanisms.

[All experiment tables and paired comparisons](tables.md) · [Feature mathematics](../docs/features.md) · [Sources and selection](../docs/data_sources.md)

![Measured treatment similarity, retrieval, replicate consistency and week composition](analysis.png)

## Assay and question

MCF-7 cells were exposed for 24 hours. Chromatin organization, cytoskeletal architecture and the mixture of cell-cycle states can change after perturbation. DNA, F-actin and β-tubulin fluorescence provide complementary readouts. Compounds acting on different targets can converge on the same cellular process, such as mitosis. Toxicity, uneven staining or cellular stress can also produce similar patterns. This study tests annotation agreement under experimental restrictions. See the [biological background](../docs/project_scope.md).

The inventory has 3,300 wells and 13,200 fields. All 104 annotation rows were verified in two source tables. One row is DMSO. The supervised set contains 38 compounds, 103 compound–concentration treatments and 12 classes. The other 802 non-vehicle pairs were excluded. Selected active doses can make visibly distinct classes easier to distinguish. Conclusions do not extend to arbitrarily chosen treatments.

## Two measurement panels

**S2.** We parsed 454,793 original CellProfiler objects. Of 2,528 indexed fields, two had no measured cells. We aggregated 456 retained numeric columns by object mean within each nonempty field and median across fields and wells. All 632 wells survived, including 330 DMSO wells. Our column filter and aggregation differ from the original study's 453-feature analysis. Here “published” identifies input provenance. Every performance result here was computed locally.

**Image subset.** We retrieved 744 original TIFF members across 19 plates in 10 weeks. The main panel used 228 fields in 204 wells, including 76 controls. An additional 20 repeated taxol observations supported cross-week QC. Native intensity, spatial gradients, gray-level texture, local patterns and thresholded nuclear candidates yielded 58 inputs. One control field had no acceptable contours. Plate calibration used DMSO median and MAD, a standard-deviation fallback and clipping at ten robust units. Four vehicle wells offer limited precision. Raw models rely instead on eligible-training imputation and standardization. Descriptive PCA explained 48.0% and 7.2% on axes one and two. Five-neighbor trustworthiness was .869 for PCA and .906 for UMAP. Both were fit only for exploration.

The raw representations share specimens. The S2 panel shares the 103 treatment keys but contains more wells and fields. Differences involving S2 combine measurement and sampling effects.

## Representation learning

A convolution learns local filters. Successive layers combine feature maps over a larger receptive field. Global average pooling converts each map to one number and loses spatial arrangement. Texture may be captured alongside focus and staining artifacts.

```mermaid
flowchart LR
 A[DNA / actin / tubulin] --> B[Per-field channel percentiles]
 B --> C[Aligned 128 × 160 input]
 C --> D[Frozen SqueezeNet 1.1]
 D --> E[Spatial mean · 512]
 C --> F[Control reconstruction encoder]
 F --> G[Spatial mean · 64]
 F --> H[Decoder · DMSO only]
 E --> I[Well then treatment pooling]
 G --> I
```

The frozen [TorchVision SqueezeNet 1.1](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.squeezenet1_1.html) uses IMAGENET1K_V1 weights, with no documented BBBC021 training. Exact overlap has not been independently ruled out. The [TorchVision code license](https://github.com/pytorch/vision/blob/main/LICENSE) does not establish redistribution rights for all weight training data. Weights remain local. Channel slots are DNA, actin and tubulin in that order, rescaled to [−1,1]. This mapping has no biological RGB interpretation. Masked channels are set to the midpoint. No encoder fine-tuning was attempted given only 38 independent compounds.

The control-only encoder uses three stride-two convolutions (16, 32, 64, ReLU) and a mirrored transposed-convolution decoder. Adam at .002 optimized reconstruction MSE for eight epochs on 80 control fields with input range [0,1]. All weeks' controls are available, including the query week. This is a control-adapted experiment. No held-out treated images entered training. The fixed fusion concatenates separately standardized, unit-length DMSO-handcrafted and frozen blocks, yielding 570 dimensions. PCA uses 12 training components of the vehicle profile. CNN mean and median pooling agreed because there were at most two treated fields per well and two wells per treatment in this panel.

## Evaluation

NSC removes all doses and children of each query compound in 38 folds. NSCB also removes every shared experimental week before fitting. No transformations use target labels except supervised classifiers. Fixed settings avoid tuning on this small benchmark. We compare a training majority, cosine, correlation, Euclidean distance, a three-neighbor cosine vote, balanced L2 logistic regression (inverse penalty .1), balanced RBF SVM (C = 1) and 80 balanced forest trees. A tree ensemble probes nonlinear effects but may be unstable with this few compounds. Rankings count treatment references. The first match determines top-1. Results reflect repeated use of the same evaluation set for exploration, without independent model selection or external validation.

| S2 endpoint | NSC | NSCB |
|---|---:|---:|
| Logistic accuracy | 90.3% | 50.5% |
| Logistic macro F1 | .887 | .385 |
| Logistic balanced accuracy | 88.9% | 45.4% |
| Logistic compound mean | 86.2% | 44.5% |
| Cosine top-1 | 84.5% | 55.3% |
| Cosine hit@3 / hit@5 | 91.3% / 96.1% | 62.1% / 67.0% |
| Cosine MRR / mAP | .889 / .714 | .610 / .540 |

For S2 logistic NSC the median compound accuracy was 100%, standard deviation 27.6 percentage points and compound bootstrap interval 77.2–94.1%. For NSCB the median was 50%, standard deviation 41.5 points and interval 31.6–57.2%. Each interval resamples 38 compound means 2,000 times with predictions fixed. Related folds, shared batches and exploratory comparisons limit inference. No significance claim is made.

## What changed with the week restriction?

Average eligible references fell from 99.5 to 86.7. All 103 queries retained candidates. Only 92 retained positives, covering 10 classes. Six cholesterol-lowering and five kinase inhibitor treatments have no possible correct cross-week match. Counting all queries gives 57/103 for S2 cosine. Restricting descriptively to supported queries gives 57/92 (62.0%). Candidate loss and shifts in imaging conditions both matter. Formal attribution to batch alone would require a crossed experiment.

For raw-panel vehicle profiles, the median cosine across 25 same-treatment well pairs was .736. Distinct compounds within a class gave .701 across 462 pairs, versus .379 across 7,355 different-class pairs. Among different classes, the median was .458 within a plate and .376 across weeks. The 177 cross-week QC pairs share only 20 wells from one taxol treatment. See [Phase 1](../docs/phase_1_handover.md) for denominators. Raw unscaled cosines were uniformly high, including .928 across different classes. Normalization lowered absolute repeat similarity but increased its separation from unrelated pairs.

## Image ablations and interpretation

Handcrafted NSC cosine accuracy was 50.5%, falling to 27.2% after vehicle calibration. The analogous S2 change was 84.5% to 69.9%. PCA on vehicle features reached 30.1%, frozen CNN 21.4%, control reconstruction 11.7% and fusion 34.0%. Fusion gained 6.8 percentage points over vehicle features but lost 16.5 points to raw handcrafted features. Its paired compound gain over vehicle features had a bootstrap interval spanning −2.2 to +15.9 points.

Single-channel frozen CNN cosine yielded 25.2% for DNA, 24.3% for actin and 17.5% for tubulin. DNA plus tubulin reached 27.2%. For Aurora kinase inhibitors, DNA alone matched 9 of 12 treatments while all three channels matched 3. For protein synthesis, actin alone matched 5 of 8 and DNA alone matched 3. These small, correlated subsets cannot determine channel specificity. See the tables for all seven masks on both representations.

For each held-out vehicle logistic prediction we record six largest absolute products of standardized inputs and predicted-class coefficients. Five-pixel actin contrast appeared 30 times and tubulin correlation at that offset appeared 25 times. Correlated texture descriptors share signal. Their contributions are specific to a fitted logit.

## Observed concentration variation

31 compounds have multiple labelled concentrations. For taxol at 0.3, 1 and 3 µM, the Euclidean norms of DMSO deviations were 47.05, 51.23 and 45.88. Median candidate area was 1,079.5, 1,268.5 and 969.25 px². The nearest vehicle-normalized cosine annotation changed from actin disruptors to microtubule stabilizers and back. Each dose is supported by only one local analysis well. This nonmonotonic example illustrates why morphology alone cannot establish potency. The interface lists inventory doses omitted from the analysed panel.

## Research software and limits

The [local application](../README.md) links metadata, matched channels, descriptive projections, exclusion-aware retrieval, concentrations and downloadable predictions. A training-library bottom-decile diagnostic flags weak matches. Ties and neighborhood disagreement are separately checked. These flags lack external calibration for unknown mechanisms.

Local CPU inference and reconstruction training took about four seconds together. A full classifier and retrieval sweep took about 26 seconds on the M4. Downloads, package installation and the initial UMAP compilation are separate costs. Future work should expand raw sampling across wells, verify segmentation against independent labels and prospectively test another assay with mechanisms deliberately repeated across weeks. A full flat-field correction study requires denser control sampling. No clinical use is supported.

## References

[Caie et al., 2010](https://doi.org/10.1158/1535-7163.MCT-09-1148) · [BBBC collection, 2012](https://doi.org/10.1038/nmeth.2083) · [Ljosa et al., 2013](https://doi.org/10.1177/1087057113503553) · [Supplementary measurements](https://pubs.broadinstitute.org/ljosa_jbiomolscreen_2013/) · [BBBC021](https://bbbc.broadinstitute.org/BBBC021) · [IDR0035](https://idr.openmicroscopy.org/study/idr0035/)
