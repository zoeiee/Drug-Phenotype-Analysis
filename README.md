# PhenoAtlas · BBBC021

Can cell morphology identify related mechanisms for a compound absent from training? This local MCF-7 microscopy workbench compares published CellProfiler measurements, independently extracted image features and neural embeddings. The strongest classification result changed substantially when the query week was also excluded.

[Scientific report](reports/scientific_report.md) · [Tables](reports/tables.md) · [Validation](docs/final_validation.md) · [Biology primer](docs/project_scope.md) · [Portfolio guide](docs/portfolio.md)

| Study endpoint | Compound excluded | Compound and week excluded |
|---|---:|---:|
| S2 logistic regression · accuracy | 90.3% | 50.5% |
| S2 cosine · top 1 | 84.5% | 55.3% |
| Local handcrafted cosine · top 1 | 50.5% | 31.1% |
| Local CNN cosine · top 1 | 21.4% | 16.5% |

All rows score 103 annotated treatments from 38 compounds in 12 classes. S2 has more fields and wells. Eleven queries lack an eligible same-class match after week exclusion. These are exploratory annotation comparisons. They cannot establish molecular binding or clinical benefit.

## Open on the prepared Mac

Run the following command and visit [PhenoAtlas](http://127.0.0.1:8021/) or [the local FastAPI reference](http://127.0.0.1:8021/docs). Stop a foreground instance with Ctrl+C.

```sh
cd ~/Desktop/Drug-Phenotype-Intelligence
./run.command
```

Select a compound and an observed dose. Use the explorer to switch plates, wells, sites or channels. In the landscape, click a well to link its metadata and images. In similarity, choose a row for a synchronized comparison. A weak flag compares the top score with the bottom decile of nearest cross-compound scores inside the eligible library. Ambiguity flags a tie, missing alternative or lack of a top-three majority. These are diagnostics without calibrated probabilities. Keep compound exclusion enabled for a benchmark interpretation.

[Local screenshots](reports/screenshots/) include [overview](reports/screenshots/overview.png), [explorer](reports/screenshots/compound.png), [landscape](reports/screenshots/landscape.png), [retrieval](reports/screenshots/similarity.png), [concentrations](reports/screenshots/concentration.png), [benchmark](reports/screenshots/benchmarks.png) and [methods](reports/screenshots/methods.png). They are ignored by Git because they show copyrighted source material.

## Reproduce from source

Run each block in the repository root. Tested on arm64 macOS with Python 3.14.2, Node 26.7 and npm 11.19. The lock file records this environment. Other platforms may need the unpinned requirements.txt. Allow roughly 8 GiB free for this panel, including temporary parts and dependencies, and a reliable network for the first run. The prepared workspace uses about 5 GiB. The 45.7 GB plate archive collection alone exceeded initial free space. The downloader reads ranges and retains only selected original members.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
(cd frontend && npm ci)
mkdir -p outputs data/{features,profiles,splits} checkpoints
python -m src.data.acquire
python -m src.data.acquire --replicates 1
python -m src.data.expand
python -m src.data.supplement
```

Use the sequence above for the exact panel. The default metadata-only command regenerates the base plan. Run expand after it to restore the augmented field plan. Failed network jobs can resume by rerunning the sequence. The optional larger selections change sample coverage. Do not mix them with this audit.

```sh
export MPLCONFIGDIR="$PWD/outputs/mpl" NUMBA_CACHE_DIR="$PWD/outputs/numba"
./phase1.sh
./phase2.sh
jupyter nbconvert --to notebook --execute notebooks/01_cellular_phenotype_eda.ipynb --output-dir=outputs --output=eda
./run.command
```

The scripts use the following stage commands in order. Run only downstream steps when cached inputs are unchanged.

```sh
python -m src.feature_extraction.fields       # CRC, TIFF, preprocessing, contours and texture
python -m src.data.audit                      # inventory, identity and coverage
python -m src.profiling.profiles              # wells, vehicles, treatments, reproducibility
python -m src.feature_extraction.published    # stream S2, aggregate and calibrate
python -m src.evaluation.benchmark            # Phase 1 NSC and NSCB
python -m pytest -q tests/test_phase1.py
python -m src.profiling.eda                   # exploratory PCA and UMAP
python -m src.embeddings.extract_embeddings   # control AE and frozen CNN
python -m src.evaluation.benchmark --full     # all representations, classifiers and both exclusions
python -m src.evaluation.interpret            # dose summaries and logistic contributions
python -m src.evaluation.figures
python -m src.evaluation.report               # aggregate tables and paired bootstrap
python -m pytest -q
(cd frontend && npm run build)
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8021
```

For frontend development use a second terminal with the API running. Chrome is needed for the automated browser checks. npm test exercises the built app on port 8021. Rebuild after changing the frontend. Restart the API after regenerating study results.

```sh
cd ~/Desktop/Drug-Phenotype-Intelligence/frontend
npm test
npm run dev
```

## Research pipeline

```mermaid
flowchart LR
 A[Broad metadata] --> B[Verified acquisition panel]
 B --> C[Aligned TIFF channels]
 C --> D[Field measurements]
 C --> E[CNN embeddings]
 F[Ljosa S2 objects] --> G[Cell means by field]
 D --> H[Well profiles]
 E --> H
 G --> H
 H --> I[Optional vehicle calibration]
 I --> J[Treatment medians]
 J --> K[Compound and week exclusions]
 K --> L[Fold transforms and prediction]
 L --> M[FastAPI and React]
```

The data directory holds raw sources, TIFFs, metadata, features, profiles and splits. Source modules follow the pipeline under src. The backend and frontend directories contain the local application. configs records the study defaults. checkpoints stores local weights. outputs contains predictions, figures' inputs, caches and the executed notebook. tests, docs, reports and notebooks provide validation, interpretation and reproducibility. Start with PROJECT_PLAN.md, PROGRESS.md and DECISIONS.md when resuming.

## Attribution and use

We used [BBBC021v1](https://bbbc.broadinstitute.org/BBBC021) from [Caie et al.](https://doi.org/10.1158/1535-7163.MCT-09-1148) via the [Broad Bioimage Benchmark Collection](https://doi.org/10.1038/nmeth.2083) and [Ljosa et al. S2](https://pubs.broadinstitute.org/ljosa_jbiomolscreen_2013/). Images and ground truth © AstraZeneca Pharmaceuticals. See [data rights and coverage](docs/data_sources.md). Keep exports, images, reference labels and screenshots local unless redistribution is authorized.
