# CogniStream dataset files

## Software testing cognitive-load dataset

Retrieved from [Zenodo record 21831259](https://doi.org/10.5281/zenodo.21831259), licensed **CC BY 4.0**. The study covers eight professional software testers and four software testing tasks, with baseline EEG measurements.

### Available here

- `experimental-study.zip` — the 12 MB study package.
- `experimental-study/` — extracted package, including processed EEG band-power CSV files, analysis scripts, study materials, and documentation. The CSVs under `data/` are the easiest starting point for a prototype.

The archive's processed data is useful for building an initial analysis or dashboard. The raw 40-session EDF archive (`EEG_EDF_data.zip`, about 791 MB) was not downloaded because the transfer repeatedly timed out at the available download rate. You can retrieve it from the [Zenodo record](https://zenodo.org/records/21831259) if you need raw signals.

### Citation

Farias, R. S., Tavares, D., Vivas Miranda, J. G., & Almeida, E. (2026). *Investigating Cognitive Demands in Software Testing Activities: An EEG-Based Experimental Study*. Zenodo. https://doi.org/10.5281/zenodo.21831259

Please retain this attribution and check the dataset license and study documentation before redistributing or publishing derived data. The dataset is small and collected in a controlled task study, so it should not be treated as a general measure of developers' flow or performance.
