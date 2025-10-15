"""
Supabase database module for Student Career Recommendation System

This module handles database operations using Supabase (PostgreSQL) with the new schema:
- users: user/student details
- details: additional user details (academic_score, skills, interest)
- careers: career information with embeddings
- recommendations: career recommendations per user
- feedback: user feedback
"""

import logging
from typing import List, Dict, Optional, Tuple
from supabase import create_client, Client
from config import Config
import base64
from datetime import datetime

# Configure logging
logger = logging.getLogger(__name__)

class SupabaseDB:
    """
    Supabase database handler for student career recommendation system with new schema.
    """
    
    def __init__(self):
        """Initialize Supabase client."""
        self.config = Config()
        self.supabase: Optional[Client] = None
        
        if self.config.USE_SUPABASE:
            try:
                self.supabase = create_client(
                    self.config.SUPABASE_URL,
                    self.config.SUPABASE_KEY
                )
                logger.info("Supabase client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Supabase client: {e}")
                self.supabase = None
        else:
            logger.warning("Supabase credentials not provided, using SQLite fallback")
    
    def is_available(self) -> bool:
        """Check if Supabase is available."""
        return self.supabase is not None
    
    def init_db(self) -> None:
        """
        Initialize the database with required tables.
        Note: Tables should be created manually in Supabase dashboard or via SQL.
        """
        if not self.is_available():
            logger.warning("Supabase not available, skipping initialization")
            return
        
        try:
            # Check if tables exist by trying to query them
            self.supabase.table('users').select('*').limit(1).execute()
            self.supabase.table('details').select('*').limit(1).execute()
            self.supabase.table('careers').select('*').limit(1).execute()
            self.supabase.table('recommendations').select('*').limit(1).execute()
            self.supabase.table('feedback').select('*').limit(1).execute()
            logger.info("Supabase database tables verified")
        except Exception as e:
            logger.error(f"Database initialization error: {e}")
            logger.info("Please execute the SQL schema in your Supabase dashboard:")
            logger.info("See database/supabase_schema.sql for the complete schema")
    
    # =====================================================
    # USER MANAGEMENT METHODS
    # =====================================================
    
    def add_user(self, user_name: str, user_email: str) -> int:
        """
        Add a new user to the database.
        
        Args:
            user_name (str): User's full name
            user_email (str): User's email address
            
        Returns:
            int: The ID of the newly created user
        """
        if not self.is_available():
            raise Exception("Supabase not available")
        
        try:
            result = self.supabase.table('users').insert({
                'user_name': user_name,
                'user_email': user_email
            }).execute()
            
            user_id = result.data[0]['user_id']
            logger.info(f"User added successfully: {user_name} (ID: {user_id})")
            return user_id
            
        except Exception as e:
            logger.error(f"Error adding user: {e}")
            raise
    
    def get_user(self, user_id: int) -> Optional[Dict]:
        """Retrieve a user by ID."""
        if not self.is_available():
            raise Exception("Supabase not available")
        
        try:
            result = self.supabase.table('users').select('*').eq('user_id', user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error retrieving user {user_id}: {e}")
            raise
    
    def get_all_users(self) -> List[Dict]:
        """Retrieve all users from the database."""
        if not self.is_available():
            raise Exception("Supabase not available")
        
        try:
            result = self.supabase.table('users').select('*').order('created_at', desc=True).execute()
            return result.data
        except Exception as e:
            logger.error(f"Error retrieving all users: {e}")
            raise
    
    # =====================================================
    # USER DETAILS METHODS
    # =====================================================
    
    def add_user_details(self, user_id: int, academic_score: float, skills: str, interest: str) -> int:
        """
        Add user details to the database.
        
        Args:
            user_id (int): User ID
            academic_score (float): Academic score (0-100)
            skills (str): Comma-separated skills
            interest (str): User interests
            
        Returns:
            int: The ID of the newly created detail record
        """
        if not self.is_available():
            raise Exception("Supabase not available")
        
        if not (0 <= academic_score <= 100):
            raise ValueError("Academic score must be between 0 and 100")
        
        try:
            result = self.supabase.table('details').insert({
                'user_id': user_id,
                'academic_score': academic_score,
                'skills': skills,
                'interest': interest
            }).execute()
            
            detail_id = result.data[0]['detail_id']
            logger.info(f"User details added successfully for user {user_id} (Detail ID: {detail_id})")
            return detail_id
            
        except Exception as e:
            logger.error(f"Error adding user details: {e}")
            raise
    
    def get_user_details(self, user_id: int) -> Optional[Dict]:
        """Get user details by user ID."""
        if not self.is_available():
            raise Exception("Supabase not available")
        
        try:
            result = self.supabase.table('details').select('*').eq('user_id', user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error retrieving user details for user {user_id}: {e}")
            raise
    
    # =====================================================
    # RECOMMENDATIONS METHODS
    # =====================================================
    
    def add_recommendation(self, user_id: int, career_id: int, match_score: float) -> int:
        """
        Add a recommendation for a user.
        
        Args:
            user_id (int): User ID
            career_id (int): Career ID
            match_score (float): Match score (0-1)
            
        Returns:
            int: The ID of the newly created recommendation
        """
        if not self.is_available():
            raise Exception("Supabase not available")
        
        if not (0 <= match_score <= 1):
            raise ValueError("Match score must be between 0 and 1")
        
        try:
            result = self.supabase.table('recommendations').insert({
                'user_id': user_id,
                'career_id': career_id,
                'match_score': match_score
            }).execute()
            
            rec_id = result.data[0]['rec_id']
            logger.info(f"Recommendation added: Career {career_id} for user {user_id} (score: {match_score:.3f})")
            return rec_id
            
        except Exception as e:
            logger.error(f"Error adding recommendation: {e}")
            raise
    
    def get_recommendations(self, user_id: int) -> List[Dict]:
        """
        Get all recommendations for a specific user.
        
        Args:
            user_id (int): User ID
            
        Returns:
            List[Dict]: List of recommendations with career details ordered by match score
        """
        if not self.is_available():
            raise Exception("Supabase not available")
        
        try:
            result = self.supabase.table('recommendations').select('''
                *,
                careers:career_id (
                    career_name,
                    career_description
                )
            ''').eq('user_id', user_id).order('match_score', desc=True).execute()
            return result.data
            
        except Exception as e:
            logger.error(f"Error retrieving recommendations for user {user_id}: {e}")
            raise
    
    def clear_old_recommendations(self, user_id: int):
        """
        Clear old recommendations for a user before adding new ones.
        
        Args:
            user_id (int): User ID
        """
        if not self.is_available():
            raise Exception("Supabase not available")
        
        try:
            self.supabase.table('recommendations').delete().eq('user_id', user_id).execute()
            logger.info(f"Cleared old recommendations for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error clearing recommendations for user {user_id}: {e}")
            raise
    
    # =====================================================
    # FEEDBACK METHODS
    # =====================================================
    
    def add_feedback(self, user_id: int, comments: str, rating: int) -> int:
        """
        Add user feedback.
        
        Args:
            user_id (int): User ID
            comments (str): Feedback comments
            rating (int): Rating (1-5)
            
        Returns:
            int: The ID of the newly created feedback
        """
        if not self.is_available():
            raise Exception("Supabase not available")
        
        if not (1 <= rating <= 5):
            raise ValueError("Rating must be between 1 and 5")
        
        try:
            result = self.supabase.table('feedback').insert({
                'user_id': user_id,
                'comments': comments,
                'rating': rating
            }).execute()
            
            feedback_id = result.data[0]['feedback_id']
            logger.info(f"Feedback added for user {user_id} (ID: {feedback_id})")
            return feedback_id
            
        except Exception as e:
            logger.error(f"Error adding feedback: {e}")
            raise
    
    def get_user_feedback(self, user_id: int) -> List[Dict]:
        """Get all feedback for a specific user."""
        if not self.is_available():
            raise Exception("Supabase not available")
        
        try:
            result = self.supabase.table('feedback').select('*').eq('user_id', user_id).order('created_at', desc=True).execute()
            return result.data
        except Exception as e:
            logger.error(f"Error retrieving feedback for user {user_id}: {e}")
            raise
    
    def get_all_feedback(self) -> List[Dict]:
        """Get all feedback from all users."""
        if not self.is_available():
            raise Exception("Supabase not available")
        
        try:
            result = self.supabase.table('feedback').select('''
                *,
                users:user_id (
                    user_name,
                    user_email
                )
            ''').order('created_at', desc=True).execute()
            return result.data
        except Exception as e:
            logger.error(f"Error retrieving all feedback: {e}")
            raise
    
    # =====================================================
    # DATABASE STATISTICS
    # =====================================================
    
    def get_database_stats(self) -> Dict:
        """
        Get database statistics.
        
        Returns:
            Dict: Database statistics including user count and recommendation count
        """
        if not self.is_available():
            raise Exception("Supabase not available")
        
        try:
            # Get user count
            users_result = self.supabase.table('users').select('user_id', count='exact').execute()
            user_count = users_result.count
            
            # Get recommendation count
            recs_result = self.supabase.table('recommendations').select('rec_id', count='exact').execute()
            rec_count = recs_result.count
            
            # Get feedback count
            feedback_result = self.supabase.table('feedback').select('feedback_id', count='exact').execute()
            feedback_count = feedback_result.count
            
            # Get average academic score
            try:
                details_result = self.supabase.table('details').select('academic_score').execute()
                if details_result.data:
                    avg_score = sum(d['academic_score'] for d in details_result.data) / len(details_result.data)
                else:
                    avg_score = 0
            except:
                avg_score = 0
            
            return {
                'user_count': user_count,
                'recommendation_count': rec_count,
                'feedback_count': feedback_count,
                'average_academic_score': round(avg_score, 2)
            }
            
        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return {
                'user_count': 0,
                'recommendation_count': 0,
                'feedback_count': 0,
                'average_academic_score': 0
            }

    # =====================================================
    # CAREERS METHODS
    # =====================================================
    
    def upsert_career(self, career_name: str, career_skills: str, required_interest: str, career_description: str, embedding: bytes) -> int:
        """
        Insert or update a career in the database.
        
        Args:
            career_name (str): Name of the career
            career_skills (str): Required skills for the career
            required_interest (str): Required interests for the career
            career_description (str): Description of the career
            embedding (bytes): BERT embedding vector for the career
            
        Returns:
            int: The ID of the career record
        """
        if not self.is_available():
            raise Exception("Supabase not available")
        try:
            # PostgREST expects bytea as base64-encoded string
            b64 = base64.b64encode(embedding).decode('ascii') if embedding is not None else None
            result = self.supabase.table('careers').upsert({
                'career_name': career_name,
                'career_skills': career_skills,
                'required_interest': required_interest,
                'career_description': career_description,
                'embedding_vector': b64
            }, on_conflict='career_name').execute()
            # Return inserted/updated id if available
            if result.data:
                return result.data[0].get('career_id') or 0
            return 0
        except Exception as e:
            logger.error(f"Supabase upsert_career failed for {career_name}: {e}")
            raise

    def fetch_all_careers_with_embeddings(self) -> List[Dict]:
        """Fetch all careers with their embeddings."""
        if not self.is_available():
            raise Exception("Supabase not available")
        try:
            result = self.supabase.table('careers').select('*').execute()
            return result.data or []
        except Exception as e:
            logger.error(f"Supabase fetch_all_careers_with_embeddings failed: {e}")
            raise

    def fetch_career_by_name(self, career_name: str) -> Optional[Dict]:
        """Fetch a career by name."""
        if not self.is_available():
            raise Exception("Supabase not available")
        try:
            # Try exact case-sensitive match first
            result = self.supabase.table('careers').select('*').eq('career_name', career_name).limit(1).execute()
            if result.data:
                return result.data[0]
            # Fallback to case-insensitive match
            result = self.supabase.table('careers').select('*').ilike('career_name', career_name).limit(1).execute()
            if result.data:
                return result.data[0]
            return None
        except Exception as e:
            logger.error(f"Supabase fetch_career_by_name failed for {career_name}: {e}")
            raise
    
    def get_career(self, career_id: int) -> Optional[Dict]:
        """Get a career by ID."""
        if not self.is_available():
            raise Exception("Supabase not available")
        try:
            result = self.supabase.table('careers').select('*').eq('career_id', career_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error retrieving career {career_id}: {e}")
            raise
    
    def get_all_careers(self) -> List[Dict]:
        """Get all careers."""
        if not self.is_available():
            raise Exception("Supabase not available")
        try:
            result = self.supabase.table('careers').select('*').order('career_name').execute()
            return result.data
        except Exception as e:
            logger.error(f"Error retrieving all careers: {e}")
            raise

# Global instance
supabase_db = SupabaseDB()
