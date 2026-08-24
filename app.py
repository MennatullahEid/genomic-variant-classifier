import streamlit as st
import joblib
import pandas as pd
import numpy as np

# Load the trained model and the exact feature column order it expects
model = joblib.load("variant_model.pkl")
feature_cols = joblib.load("feature_cols.pkl")

st.title("Genomic Variant Pathogenicity Classifier")
st.write("Select a variant's characteristics to predict pathogenic vs. benign.")

variant_type = st.selectbox("Variant Type", ["Single Nucleotide Variant", "Deletion", "Duplication", "Insertion", "Indel", "Microsatellite", "Protein only", "Other"])
protein_change = st.selectbox("Protein Change Type", ["Missense", "Nonsense", "Synonymous", "Frameshift", "Deletion", "Unknown", "Other"])
gene = st.selectbox("Gene", ["BRCA1", "BRCA2", "CFTR", "TP53"])

# Optional functional scores - leave at 0 (or check "unknown") if you don't have real values for this variant
st.write("Functional prediction scores (optional - leave unchecked if unknown)")
know_scores = st.checkbox("Enter functional scores for this variant")

if know_scores:
    cadd_score = st.number_input("CADD score (typically 0-40, higher = more damaging)", min_value=0.0, max_value=50.0, value=20.0)
    sift_score = st.number_input("SIFT score (0-1, lower = more damaging)", min_value=0.0, max_value=1.0, value=0.05)
    polyphen_score = st.number_input("PolyPhen score (0-1, higher = more damaging)", min_value=0.0, max_value=1.0, value=0.9)
    allele_freq = st.number_input("Allele frequency (gnomAD, 0-1, lower = rarer)", min_value=0.0, max_value=1.0, value=0.0001, format="%.5f")
else:
    # np.nan (not None/"NA") keeps the column numeric (float64) so XGBoost can treat it as a
    # genuinely missing value, same as it saw during training - None silently makes the whole
    # pandas column dtype "object", which XGBoost's predict_proba then rejects outright.
    cadd_score = sift_score = polyphen_score = allele_freq = np.nan

# When the button is clicked, build a one-row dataframe matching the model's expected features
if st.button("Predict"):
    # dtype=float from the start, so assigning np.nan later never upcasts a column to object
    row = pd.DataFrame([[0.0] * len(feature_cols)], columns=feature_cols, dtype=float)

    if f"type_{variant_type}" in row.columns:
        row[f"type_{variant_type}"] = 1.0
    if f"protein_{protein_change}" in row.columns:
        row[f"protein_{protein_change}"] = 1.0
    if f"gene_{gene}" in row.columns:
        row[f"gene_{gene}"] = 1.0

    row["cadd_score"] = cadd_score
    row["sift_score"] = sift_score
    row["polyphen_score"] = polyphen_score
    row["allele_freq"] = allele_freq

    # belt-and-suspenders: guarantee numeric dtype no matter what slipped through above
    score_cols = ["cadd_score", "sift_score", "polyphen_score", "allele_freq"]
    row[score_cols] = row[score_cols].apply(pd.to_numeric, errors="coerce")

    prob = model.predict_proba(row)[0][1]

    st.write(f"**Predicted probability of pathogenicity: {prob:.1%}**")
    if prob > 0.5:
        st.error("Predicted: Pathogenic")
    else:
        st.success("Predicted: Benign")