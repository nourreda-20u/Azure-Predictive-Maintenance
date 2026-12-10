# Changelog

Notable project changes are recorded here.

## V2.0 closeout - unreleased

- Added a config-driven scikit-learn training flow, shared trainer, model metadata, and saved artifacts.
- Added an 80/20 machine-disjoint evaluation, event metrics, and a global SHAP summary for the selected Random Forest.
- Added a three-page Streamlit historical replay app using the committed Random Forest and sample features.
- Enforced a strict purge gap greater than the 24-hour label horizon.
- Pinned the app runtime and added CI coverage for Python 3.12, artifact compatibility, and all Streamlit pages.
- Clarified the distinction between temporal test results and the separate machine holdout.

### Still pending before a public V2 release

- Re-run the baseline from the source dataset and document reproducibility. Raw and processed training data are not committed; follow [data preparation instructions](data/README.md).
- Deploy the app through the repository owner's Streamlit Community Cloud account and verify its public URL.
- Confirm the award commit and attach approved portfolio evidence.
- Create the V2 release after the team reviews and merges the release PR.
