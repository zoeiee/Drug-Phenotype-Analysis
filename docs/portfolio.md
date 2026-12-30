# Portfolio and interview notes

**Repository description**  
A local BBBC021 microscopy workbench for compound-held-out mechanism classification, batch-aware retrieval and fluorescence channel comparisons.

## Three evidence-backed résumé bullets

- Integrated 454,793 published CellProfiler object records and audited 744 original TIFFs from 19 plates, linking three-channel MCF-7 fields to experimental metadata.
- Evaluated 103 annotated treatments across 38 held-out compounds and 12 mechanisms. Measured 90.3% logistic accuracy on published profiles and 50.5% after additional week exclusion.
- Built a seven-view FastAPI and React workbench with synchronized microscopy, PCA and UMAP, reference exclusion and CSV exports. Verified desktop and mobile rendering and reproduced 23,896 prediction records.

## Explain the project in an interview

“I asked whether a compound's cellular appearance resembles that of other compounds with the same annotation. I removed every concentration of a test compound and used only eligible training data to fit the classifier. Ninety-three of 103 treatments were classified correctly on the published measurements. After I excluded matching weeks too, that fell to 52. Eleven treatments no longer had a positive reference, so I couldn't attribute the full change to batch effects.”

**Why was the image model weaker?** The published records have many more fields and previously segmented objects. A natural-image CNN at reduced resolution may discard small structures and use channel associations that do not transfer to fluorescence. A matched comparison with the same fields and verified masks would help separate sampling from representation.

**What is the main design tradeoff?** A narrow raw panel gave every labelled treatment a chance to be evaluated under limited storage. Most local treatments have one well. This limits inference about reproducibility and concentration trends. Repeated fields in a well cannot repair missing independent replication.

## Practice questions and answer cues

1. What is a cellular phenotype? Describe a measurable property and its experimental context.
2. What does DAPI report? DNA-associated fluorescence and nuclear organization.
3. How do actin and microtubules differ? Discuss shape, transport and the spindle.
4. Why might different targets give a shared appearance? Consider convergent cell-cycle arrest.
5. How can toxicity confound an image profile? Discuss cell loss and survivor selection.
6. Why does a 24-hour image limit interpretation? It lacks temporal ordering.
7. What does micromolar mean? One micromole per litre.
8. How could an off-target effect change with concentration? Discuss differing binding affinities without inferring them from these images.
9. Why use DMSO wells? Estimate the solvent and plate background.
10. Which replicates are independent? Distinguish field subsampling, wells and separate preparations.
11. Why can class selection inflate performance? Consider enrichment for active, distinctive phenotypes.
12. Why retain 16-bit TIFFs? Preserve dynamic range for native intensity statistics.
13. How can a swapped channel be detected? Compare filename channel, site, well, parent plate and CRC.
14. What does Otsu thresholding optimize? Separation of gray-level classes.
15. Where can contour-based segmentation fail? Crowded nuclei, fragments and low contrast.
16. What is circularity? Explain 4πA/P² and sensitivity to rough boundaries.
17. What does co-occurrence contrast measure? Intensity differences at a chosen offset.
18. Why track focus? Blur changes texture independently of treatment.
19. What does a median sacrifice? Subpopulation structure and tail information.
20. Why scale with the MAD? Outlier resistance, with a small-sample stability cost.
21. Why exclude all doses? A compound-specific signature can persist across doses.
22. How is the NSCB mask constructed? Reject any shared week and same compound before fitting.
23. What happens when no true class remains? Record missing support and count a miss if candidates exist.
24. How does cosine differ from correlation? Correlation additionally centers each vector.
25. Why can macro F1 differ from accuracy? Small classes receive equal weight.
26. What does compound balancing change? Weight compounds equally despite dose counts.
27. Why bootstrap compounds? Related wells and treatments share experimental identity.
28. How does AP differ from reciprocal rank? All relevant hits versus the first hit.
29. Why can PCA leak information? Test covariance can influence the fitted directions.
30. What does a UMAP neighborhood mean? An approximate descriptive relationship conditioned on the embedding.
31. How does a CNN build a receptive field? Compose local convolutions and downsampling.
32. Why freeze a pretrained encoder? Reduce fitting on very few labelled compounds.
33. What does global average pooling remove? Spatial position within each feature map.
34. How does the autoencoder avoid treated-image leakage? Train only on solvent fields and disclose matched-week control access.
35. Why unit-normalize fusion blocks? Prevent block length from deciding the score.
36. What would a weak match imply? Limited library support. Independent evidence would be required for novelty.
