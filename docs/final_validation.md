# Final validation ledger

## Scientific checks

| Check | Outcome |
|---|---|
| Identity and provenance | Three Broad CSVs, IDR annotations, S2 ZIP and two pipelines acquired. [Manifest](../data/metadata/source_manifest.csv) records file digests. All 3,300 dose and week keys agreed with IDR. |
| Label join | 104 exact S2 and Broad rows including DMSO. Supervision restricted to 103 pairs, 38 compounds, 12 mechanisms. 802 unannotated pairs remain outside the library. |
| Published measurements | S2 MD5 matched the authors. All 2,528 field keys and channel triples linked. Verified 454,793 objects, 632 wells and two zero-object fields. No raw intensity inference from the S2 table. |
| Local TIFFs | 744 distinct SHA-256 digests, 248 matched triples, 1280 × 1024, unsigned 16-bit. Readability, site, plate, well, channel code, range and ZIP CRC checked. |
| Analytical panel | 228 fields, 204 wells, 76 vehicle wells, 19 plates and 10 weeks. Additional B11 taxol samples reserved for repeatability. No per-cell split. |
| Calibration | Plate controls, fallback scales and missing-control failure tested. Test-plate DMSO access disclosed. One DMSO image had no accepted local candidate. No expert instance validation. |
| Evaluation | 38 compound groups, fold-local imputation, scaling and PCA. No compound, identifier or label features. NSCB checks entire week sets. All queries had candidates. 92 had positives under NSCB. Empty candidate behavior tested. |
| Statistical claims | Treatment scores and compound summaries reported separately. Grouped bootstrap estimates variation across compounds. No clinical or molecular conclusions. |
| Replay | Rebuilt profiles from cached source files, re-extracted embeddings and reran all 232 method/representation/protocol combinations. The 23,896-row predictions CSV was byte-identical. |
| Application | Verified profile and channel routing, exclusion, rank alignment, metrics, validation errors and exports. The React app was built with TypeScript and Vite. |
| Browser | Chrome automation visited all seven pages at 1440 × 990 and 390 × 844. Checked channel isolation, zoom, aspect ratio, switching wells and compounds, projection, empty filters, reference selection, week exclusion, metrics, dose selection and API failure. No horizontal document overflow or uncaught page errors. |
| Testing | Five Phase 1 tests, nine total pytest tests, clean Ruff checks, successful notebook execution, production build and browser walkthrough. See local outputs/eda.ipynb, outputs/replay2.log, outputs/browser.log and reports/screenshots. |

## Residual limitations

- This execution verifies the supplied source records and their joins. It cannot validate every original annotation or registration at pixel level.
- The microscopy imagery covers a subset of sites. The public S2 profiles have different well coverage. Each panel uses all labelled treatment keys. The application shows local examples even when retrieval uses S2.
- Vehicle normalization and the control autoencoder have access to matched-week solvent data. NSCB is reference exclusion, not a prospective experiment with no access to any batch information.
- No new CellProfiler pipeline run, H1 model transfer, fine-tuning, arbitrary-image prediction, clinical analysis or public upload was performed. Missing dose causes are unavailable per observation.
- The interface is local and read-only. Browser checks cover Chrome and simulated mobile width. Real touchscreen hardware and other browsers remain unverified. The similarity cutoff is an exploratory diagnostic without a validated rejection rate.

[Full results](../reports/tables.md) · [Scientific report](../reports/scientific_report.md) · [Reproduction](../README.md)
