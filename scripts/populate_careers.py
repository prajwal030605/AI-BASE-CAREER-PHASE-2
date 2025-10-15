#!/usr/bin/env python3
"""
Script to populate the careers table in Supabase from career.csv data
"""

import pandas as pd
import logging
import sys
import os
from pathlib import Path

# Add the parent directory to the path so we can import our modules
sys.path.append(str(Path(__file__).parent.parent))

from database.supabase_db import SupabaseDB
from ml_model.vectorizer import BERTVectorizer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def populate_careers_table():
    """Populate the careers table from career.csv"""
    
    # Initialize database connection
    db = SupabaseDB()
    
    if not db.is_available():
        logger.error("Supabase not available. Please check your credentials.")
        return False
    
    # Read the CSV file
    csv_path = Path(__file__).parent.parent / "data" / "career.csv"
    
    if not csv_path.exists():
        logger.error(f"Career CSV file not found at {csv_path}")
        return False
    
    try:
        # Read CSV data
        df = pd.read_csv(csv_path)
        logger.info(f"Loaded {len(df)} career records from CSV")
        
        # Initialize vectorizer for embeddings
        vectorizer = BERTVectorizer()
        
        # Process each career record
        success_count = 0
        error_count = 0
        
        for index, row in df.iterrows():
            try:
                career_name = row['Career_Name']
                skills = row['Skills']
                interests = row['Interests']
                description = row['Description']
                
                # Generate embedding for the career
                career_text = f"{career_name} {skills} {interests} {description}"
                embeddings = vectorizer.generate_embeddings([career_text])
                embedding = embeddings[0].tobytes()
                
                # Insert into database
                career_id = db.upsert_career(
                    career_name=career_name,
                    career_skills=skills,
                    required_interest=interests,
                    career_description=description,
                    embedding=embedding
                )
                
                if career_id:
                    success_count += 1
                    logger.info(f"✓ Inserted career: {career_name} (ID: {career_id})")
                else:
                    error_count += 1
                    logger.warning(f"✗ Failed to insert career: {career_name}")
                
            except Exception as e:
                error_count += 1
                logger.error(f"Error processing career {index}: {e}")
                continue
        
        logger.info(f"Population complete: {success_count} successful, {error_count} errors")
        return success_count > 0
        
    except Exception as e:
        logger.error(f"Error reading CSV file: {e}")
        return False

def verify_careers_table():
    """Verify that careers were inserted correctly"""
    
    db = SupabaseDB()
    
    if not db.is_available():
        logger.error("Supabase not available")
        return False
    
    try:
        # Get all careers
        careers = db.fetch_all_careers_with_embeddings()
        logger.info(f"Found {len(careers)} careers in database")
        
        # Show sample careers
        if careers:
            logger.info("Sample careers:")
            for i, career in enumerate(careers[:5]):
                logger.info(f"  {i+1}. {career.get('career_name', 'Unknown')}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error verifying careers table: {e}")
        return False

if __name__ == "__main__":
    logger.info("Starting careers table population...")
    
    # Populate the table
    if populate_careers_table():
        logger.info("Careers table populated successfully!")
        
        # Verify the data
        logger.info("Verifying careers table...")
        if verify_careers_table():
            logger.info("Verification completed successfully!")
        else:
            logger.error("Verification failed!")
    else:
        logger.error("Failed to populate careers table!")
