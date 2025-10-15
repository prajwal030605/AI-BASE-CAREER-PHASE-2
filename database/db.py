"""
Database module for Student Career Recommendation System

This module handles database connection, schema creation, and basic database operations
using SQLite as fallback and Supabase as primary database.
"""

import sqlite3
import logging
import os
from typing import List, Dict, Optional, Tuple
from config import Config
from .supabase_db import supabase_db

# Configure logging
logger = logging.getLogger(__name__)

DATABASE_PATH = 'database/career_recommendations.db'
config = Config()

def get_db_connection():
    """
    Create and return a database connection.
    
    Returns:
        sqlite3.Connection: Database connection object
    """
    try:
        # Create database directory if it doesn't exist
        os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
        
        conn = sqlite3.connect(DATABASE_PATH)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        return conn
    except sqlite3.Error as e:
        logger.error(f"Database connection error: {e}")
        raise

def init_db():
    """
    Initialize the database with required tables.
    Uses Supabase if available, otherwise falls back to SQLite.
    """
    # Try Supabase first
    if config.USE_SUPABASE and supabase_db.is_available():
        logger.info("Initializing Supabase database")
        supabase_db.init_db()
        return
    
    # Fallback to SQLite
    logger.info("Initializing SQLite database")
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Create students table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                student_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                academic_score REAL NOT NULL CHECK (academic_score >= 0 AND academic_score <= 100),
                skills TEXT NOT NULL,
                interests TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create recommendations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recommendations (
                rec_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                recommended_career TEXT NOT NULL,
                similarity_score REAL NOT NULL CHECK (similarity_score >= 0 AND similarity_score <= 1),
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students (student_id) ON DELETE CASCADE
            )
        ''')

        # Create careers table for predefined career dataset + embeddings
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS careers (
                career_id INTEGER PRIMARY KEY AUTOINCREMENT,
                career_name TEXT NOT NULL UNIQUE,
                required_skills TEXT NOT NULL,
                required_interests TEXT NOT NULL,
                career_description TEXT,
                embedding_vector BLOB
            )
        ''')
        
        # Create indexes for better performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_students_email ON students(email)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_recommendations_student_id ON recommendations(student_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_recommendations_timestamp ON recommendations(timestamp)')
        
        conn.commit()
        logger.info("SQLite database initialized successfully")
        
    except sqlite3.Error as e:
        logger.error(f"SQLite database initialization error: {e}")
        raise
    finally:
        if conn:
            conn.close()

def add_student(name: str, email: str, academic_score: float, skills: str, interests: str) -> int:
    """
    Add a new student to the database.
    
    Args:
        name (str): Student's full name
        email (str): Student's email address
        academic_score (float): Academic score (0-100)
        skills (str): Comma-separated skills
        interests (str): Comma-separated interests
        
    Returns:
        int: The ID of the newly created student
        
    Raises:
        sqlite3.IntegrityError: If email already exists
        ValueError: If academic_score is out of range
    """
    # Try Supabase first
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.add_student(name, email, academic_score, skills, interests)
    
    # Fallback to SQLite
    if not (0 <= academic_score <= 100):
        raise ValueError("Academic score must be between 0 and 100")
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO students (name, email, academic_score, skills, interests)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, email, academic_score, skills, interests))
        
        student_id = cursor.lastrowid
        conn.commit()
        
        logger.info(f"Student added successfully: {name} (ID: {student_id})")
        return student_id
        
    except sqlite3.IntegrityError as e:
        logger.error(f"Duplicate email error: {e}")
        raise
    except sqlite3.Error as e:
        logger.error(f"Error adding student: {e}")
        raise
    finally:
        if conn:
            conn.close()

def get_student(student_id: int) -> Optional[Dict]:
    """
    Retrieve a student by ID.
    
    Args:
        student_id (int): Student ID
        
    Returns:
        Optional[Dict]: Student data or None if not found
    """
    # Try Supabase first
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.get_student(student_id)
    
    # Fallback to SQLite
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM students WHERE student_id = ?', (student_id,))
        row = cursor.fetchone()
        
        if row:
            return dict(row)
        return None
        
    except sqlite3.Error as e:
        logger.error(f"Error retrieving student {student_id}: {e}")
        raise
    finally:
        if conn:
            conn.close()

def get_all_students() -> List[Dict]:
    """
    Retrieve all students from the database.
    
    Returns:
        List[Dict]: List of all students
    """
    # Try Supabase first
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.get_all_students()
    
    # Fallback to SQLite
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM students ORDER BY created_at DESC')
        rows = cursor.fetchall()
        
        return [dict(row) for row in rows]
        
    except sqlite3.Error as e:
        logger.error(f"Error retrieving all students: {e}")
        raise
    finally:
        if conn:
            conn.close()

def add_recommendation(student_id: int, recommended_career: str, similarity_score: float) -> int:
    """
    Add a recommendation for a student.
    
    Args:
        student_id (int): Student ID
        recommended_career (str): Recommended career path
        similarity_score (float): Similarity score (0-1)
        
    Returns:
        int: The ID of the newly created recommendation
    """
    # Try Supabase first
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.add_recommendation(student_id, recommended_career, similarity_score)
    
    # Fallback to SQLite
    if not (0 <= similarity_score <= 1):
        raise ValueError("Similarity score must be between 0 and 1")
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO recommendations (student_id, recommended_career, similarity_score)
            VALUES (?, ?, ?)
        ''', (student_id, recommended_career, similarity_score))
        
        rec_id = cursor.lastrowid
        conn.commit()
        
        logger.info(f"Recommendation added: {recommended_career} for student {student_id} (score: {similarity_score:.3f})")
        return rec_id
        
    except sqlite3.Error as e:
        logger.error(f"Error adding recommendation: {e}")
        raise
    finally:
        if conn:
            conn.close()

def get_recommendations(student_id: int) -> List[Dict]:
    """
    Get all recommendations for a specific student.
    
    Args:
        student_id (int): Student ID
        
    Returns:
        List[Dict]: List of recommendations ordered by similarity score
    """
    # Try Supabase first
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.get_recommendations(student_id)
    
    # Fallback to SQLite
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM recommendations 
            WHERE student_id = ? 
            ORDER BY similarity_score DESC, timestamp DESC
        ''', (student_id,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
        
    except sqlite3.Error as e:
        logger.error(f"Error retrieving recommendations for student {student_id}: {e}")
        raise
    finally:
        if conn:
            conn.close()

def clear_old_recommendations(student_id: int):
    """
    Clear old recommendations for a student before adding new ones.
    
    Args:
        student_id (int): Student ID
    """
    # Try Supabase first
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.clear_old_recommendations(student_id)
    
    # Fallback to SQLite
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM recommendations WHERE student_id = ?', (student_id,))
        conn.commit()
        
        logger.info(f"Cleared old recommendations for student {student_id}")
        
    except sqlite3.Error as e:
        logger.error(f"Error clearing recommendations for student {student_id}: {e}")
        raise
    finally:
        if conn:
            conn.close()

def upsert_career(career_name: str, required_skills: str, required_interests: str, career_description: str, embedding: bytes) -> int:
    """
    Insert or update a career row with embedding.
    """
    # Supabase path
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.upsert_career(career_name, required_skills, required_interests, career_description, embedding)
    # Fallback to SQLite
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO careers (career_name, required_skills, required_interests, career_description, embedding_vector)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(career_name) DO UPDATE SET
                required_skills=excluded.required_skills,
                required_interests=excluded.required_interests,
                career_description=excluded.career_description,
                embedding_vector=excluded.embedding_vector
        ''', (career_name, required_skills, required_interests, career_description, embedding))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error as e:
        logger.error(f"Error upserting career {career_name}: {e}")
        raise
    finally:
        if conn:
            conn.close()

def fetch_all_careers_with_embeddings() -> List[Dict]:
    """
    Return all careers including raw embedding bytes.
    """
    # Supabase path
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.fetch_all_careers_with_embeddings()
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT career_id, career_name, required_skills, required_interests, career_description, embedding_vector FROM careers')
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        logger.error(f"Error fetching careers: {e}")
        raise
    finally:
        if conn:
            conn.close()

def fetch_career_by_name(career_name: str) -> Optional[Dict]:
    """Fetch single career by name from Supabase or SQLite."""
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.fetch_career_by_name(career_name)
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Case-insensitive compare
        cursor.execute('SELECT * FROM careers WHERE lower(career_name) = lower(?)', (career_name,))
        row = cursor.fetchone()
        return dict(row) if row else None
    except sqlite3.Error as e:
        logger.error(f"Error fetching career by name {career_name}: {e}")
        raise
    finally:
        if conn:
            conn.close()

def get_database_stats() -> Dict:
    """
    Get database statistics.
    
    Returns:
        Dict: Database statistics including student count and recommendation count
    """
    # Try Supabase first
    if config.USE_SUPABASE and supabase_db.is_available():
        return supabase_db.get_database_stats()
    
    # Fallback to SQLite
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get student count
        cursor.execute('SELECT COUNT(*) as student_count FROM students')
        student_count = cursor.fetchone()['student_count']
        
        # Get recommendation count
        cursor.execute('SELECT COUNT(*) as rec_count FROM recommendations')
        rec_count = cursor.fetchone()['rec_count']
        
        # Get average academic score
        cursor.execute('SELECT AVG(academic_score) as avg_score FROM students')
        avg_score = cursor.fetchone()['avg_score'] or 0
        
        return {
            'student_count': student_count,
            'recommendation_count': rec_count,
            'average_academic_score': round(avg_score, 2)
        }
        
    except sqlite3.Error as e:
        logger.error(f"Error getting database stats: {e}")
        raise
    finally:
        if conn:
            conn.close()
