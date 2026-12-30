# Decisions
Use the official compound and concentration pair as annotation key. Separate DMSO. Week defines batch. Avoid image selection by appearance. Fixed protocols before testing, no tuning on held-out results.

## Final choices

1. Select sites by metadata before inspecting performance. Supplement membership excludes routine taxol B11 observations. Verify the true D05 treatment from Week1 and retain routine observations for between-week QC only.
2. Keep published and local panels separate. The study independently computes measurement profiles and validates published objects. Decline cross-panel claims of architectural superiority.
3. Use a frozen ImageNet comparator plus control reconstruction, fixed hyperparameters and no supervised fine-tuning. Measure channel masks and record every result. Test-plate controls are available only where disclosed.
4. Bind locally. Ignore raw data, treatment annotations, screenshots, cached embeddings, checkpoint weights, generated exports and notebook outputs in Git. No remote publishing.
