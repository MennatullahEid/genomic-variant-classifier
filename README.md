# Genomic Variant Pathogenicity Classifier

A machine learning pipeline that predicts whether a genomic variant is **pathogenic** or
**benign**, using real clinically-labeled data from ClinVar. Includes an interactive
Streamlit demo for testing predictions on custom variant inputs.

**Live demo:** https://genomic-variant-classifier.streamlit.app/#genomic-variant-pathogenicity-classifier

## Problem

Clinical genome sequencing generates thousands of variants per patient, but only a small
fraction are actually disease-causing. The bottleneck in modern genomics isn't
sequencing — it's interpretation. This project builds a classifier to help triage
variants by predicted pathogenicity, using the same category of evidence (variant type,
protein-level effect, functional prediction scores) that clinical geneticists use
manually.

## Data

- **Source:** [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) (NCBI) — a public,
  clinically curated database of variant classifications submitted by diagnostic labs
  and researchers worldwide, from real (de-identified) patient genetic testing.
- **Scope:** filtered to four heavily-sequenced, clinically well-characterized genes —
  **BRCA1, BRCA2, TP53, CFTR** — for dense, reliable label coverage.
- **Labels:** kept only variants classified as Pathogenic/Likely pathogenic or
  Benign/Likely benign; excluded "Uncertain significance" (VUS), a separate and harder
  problem.
- **Final dataset:** 47,865 labeled variants.

## Features

- **Variant type** (SNV, deletion, duplication, insertion, indel, microsatellite —
  one-hot encoded, rare categories grouped into "Other")
- **Protein-level change type** (missense, nonsense, frameshift, synonymous, deletion,
  duplication — parsed from HGVS notation, one-hot encoded)
- **Gene identity** (one-hot encoded)
- **Functional prediction scores** (CADD, SIFT, PolyPhen) and **gnomAD allele
  frequency** — fetched via the myvariant.info API (https://myvariant.info)

## Methodology

1. Loaded and filtered ClinVar's variant_summary.txt to the target genes and clear
   labels.
2. Engineered variant-type and protein-change-type features from raw ClinVar fields,
   validating each against sample data rather than assuming correctness.
3. Queried myvariant.info for functional annotation scores. Coverage was genuinely
   sparse for this variant set (CADD: ~24%, SIFT/PolyPhen/allele frequency: ~2–4%) — a
   real limitation of public annotation databases, handled by leaving missing values as
   NaN (which XGBoost supports natively) rather than imputing artificial values.
4. Trained an XGBoost classifier with class-weight balancing, using a stratified
   80/20 train/test split.
5. Benchmarked against a deliberately simple baseline — logistic regression on allele
   frequency alone — to confirm the full model's performance reflects genuine signal
   from feature engineering, not one dominant variable.
6. Interpreted predictions with SHAP to check the model's reasoning against known
   biology, rather than treating it as a black box.

## Results

| Model | ROC-AUC |
|---|---|
| XGBoost (full feature set) | 0.9865 |
| Logistic regression (allele frequency only, baseline) | 0.5006 |

Test set (9,573 held-out variants): 94–95% precision and recall for both classes.

SHAP findings: the model relies most heavily on protein-consequence features —
protein_nonsense and protein_frameshift push predictions toward pathogenic;
protein_synonymous pushes strongly toward benign — consistent with established
genetics knowledge, alongside cadd_score, where higher values correctly push toward
pathogenic. This suggests the model learned genuine biological patterns rather than
dataset artifacts.

## Limitations

- Functional score coverage is sparse for this gene set (see above) — the model's
  strength currently comes mostly from variant/protein-type features, not the annotation
  scores.
- ClinVar has known submission and ancestry bias — it's disproportionately built
  from clinical labs in the US/Europe, so variants common in underrepresented
  populations are more likely mislabeled or under-studied. Predictions should be
  interpreted with this in mind, especially for populations underrepresented in the
  training data.
- Scoped to four genes; performance on other genes is untested.

## Running the demo locally

pip install -r requirements.txt
streamlit run app.py

## Tech stack

Python, pandas, scikit-learn, XGBoost, SHAP, Streamlit, myvariant.info API
