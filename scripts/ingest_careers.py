"""
Ingest careers from data/careers.csv, generate BERT embeddings, and upsert into DB.
"""
import os
import logging
import glob
import pandas as pd
import numpy as np
from typing import List

from ml_model.vectorizer import BERTVectorizer
from database.db import init_db, upsert_career

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

POSSIBLE_CSVS = [
    os.path.join('data', 'careers.csv'),
    os.path.join('data', 'careers_dataset.csv'),
    os.path.join('data', 'carrer.csv')  # user-provided filename
]

def numpy_to_bytes(arr: np.ndarray) -> bytes:
    return arr.astype(np.float32).tobytes()

def main():
    init_db()
    csv_path = next((p for p in POSSIBLE_CSVS if os.path.exists(p)), None)
    if not csv_path:
        # fallback to any csv in data/
        candidates = sorted(glob.glob(os.path.join('data', '*.csv')))
        csv_path = candidates[0] if candidates else None
        if not csv_path:
            logger.error(f"CSV not found. Looked for: {POSSIBLE_CSVS} and no *.csv in data/")
            return

    df = pd.read_csv(csv_path)
    # Attempt to map common alt column names
    col_map = {
        'career_name': None,
        'required_skills': None,
        'required_interests': None,
        'career_description': None
    }
    # Direct names
    for k in list(col_map.keys()):
        if k in df.columns:
            col_map[k] = k
    # Heuristics
    if col_map['career_name'] is None:
        for cand in ['Career_Name','career','title','name']:
            if cand in df.columns: col_map['career_name'] = cand; break
    if col_map['required_skills'] is None:
        for cand in ['Skills','requiredSkills','skill_list']:
            if cand in df.columns: col_map['required_skills'] = cand; break
    if col_map['required_interests'] is None:
        for cand in ['Interests','requiredInterests','interest_list']:
            if cand in df.columns: col_map['required_interests'] = cand; break
    if col_map['career_description'] is None:
        for cand in ['Description','desc','careerDescription']:
            if cand in df.columns: col_map['career_description'] = cand; break

    if any(v is None for v in col_map.values()):
        logger.error(f"CSV missing required columns after mapping. Found columns: {list(df.columns)} / mapping: {col_map}")
        return

    vectorizer = BERTVectorizer()
    texts: List[str] = []
    for _, row in df.iterrows():
        skills = str(row[col_map['required_skills']]) if pd.notna(row[col_map['required_skills']]) else ''
        interests = str(row[col_map['required_interests']]) if pd.notna(row[col_map['required_interests']]) else ''
        texts.append(f"{skills} {interests}")
    embeddings = vectorizer.generate_embeddings(texts)

    inserted = 0
    for (idx, row), emb in zip(df.iterrows(), embeddings):
        try:
            upsert_career(
                career_name=str(row[col_map['career_name']]).strip(),
                required_skills=str(row[col_map['required_skills']]).strip() if pd.notna(row[col_map['required_skills']]) else '',
                required_interests=str(row[col_map['required_interests']]).strip() if pd.notna(row[col_map['required_interests']]) else '',
                career_description=str(row[col_map['career_description']]).strip() if pd.notna(row[col_map['career_description']]) else '',
                embedding=numpy_to_bytes(emb)
            )
            inserted += 1
        except Exception as e:
            logger.error(f"Failed to upsert career at row {idx}: {e}")

    logger.info(f"Ingestion complete. Upserted {inserted} careers.")

if __name__ == '__main__':
    main()


