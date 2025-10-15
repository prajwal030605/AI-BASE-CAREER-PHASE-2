"""
Career Recommendation Engine for Student Career Recommendation System

This module implements the main recommendation logic using BERT-based embeddings
and cosine similarity to match students with suitable career paths.
"""

import logging
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
import os
from datetime import datetime

from .vectorizer import BERTVectorizer, calculate_similarity_scores
from database.db import add_recommendation, clear_old_recommendations, get_recommendations, fetch_all_careers_with_embeddings
import pickle

# Configure logging
logger = logging.getLogger(__name__)

class CareerRecommender:
    """
    Main career recommendation engine that uses BERT-based embeddings and cosine similarity
    to recommend suitable career paths for students.
    """
    
    def __init__(self, model_info_path: str = 'ml_model/bert_model_info.pkl'):
        """
        Initialize the CareerRecommender.
        
        Args:
            model_info_path (str): Path to save/load the BERT model info
        """
        self.model_info_path = model_info_path
        self.vectorizer = BERTVectorizer()
        self.career_dataset = None
        self.is_initialized = False
        
        # Initialize the system
        self._initialize_system()
    
    def _initialize_system(self) -> None:
        """
        Initialize BERT vectorizer and confirm careers exist in DB.
        """
        try:
            careers = fetch_all_careers_with_embeddings()
            logger.info(f"Loaded careers from DB: {len(careers)}")
            self.vectorizer.save_model_info(self.model_info_path)
            self.is_initialized = True
            logger.info("Career recommendation system initialized with DB-backed careers and BERT embeddings")
        except Exception as e:
            logger.error(f"Error initializing recommendation system: {e}")
            raise
    
    
    def get_career_recommendations(self, student_id: int, skills: str, interests: str, 
                                 academic_score: float, top_n: int = 5) -> List[Dict]:
        """
        Get career recommendations for a student based on their profile.
        
        Args:
            student_id (int): Student ID
            skills (str): Student's skills (comma-separated)
            interests (str): Student's interests (comma-separated)
            academic_score (float): Student's academic score (0-100)
            top_n (int): Number of top recommendations to return
            
        Returns:
            List[Dict]: List of recommended careers with similarity scores
        """
        if not self.is_initialized:
            raise ValueError("Recommendation system not initialized")
        
        try:
            # Preprocess student data
            student_text = self.vectorizer.preprocess_skills_interests(skills, interests)
            
            if not student_text or student_text.strip() == "":
                logger.warning(f"Empty or invalid student data for student {student_id}")
                return []
            
            # Load careers from DB
            careers = fetch_all_careers_with_embeddings()
            if not careers:
                logger.warning("No careers found in database")
                return []

            # If embeddings exist in DB, use them directly; else compute on the fly
            career_texts = [f"{c['career_skills']} {c['required_interest']}" for c in careers]
            similarity_scores = calculate_similarity_scores(student_text, career_texts, self.vectorizer)

            # Build response
            recommendations = []
            for i, c in enumerate(careers):
                recommendations.append({
                    'career': c['career_name'],
                    'similarity_score': similarity_scores[i],
                    'required_skills': c['career_skills'],
                    'required_interests': c['required_interest'],
                    'career_description': c.get('career_description')
                })
            
            # Sort by similarity score (descending)
            recommendations.sort(key=lambda x: x['similarity_score'], reverse=True)
            
            # Apply academic score boost (optional enhancement)
            recommendations = self._apply_academic_boost(recommendations, academic_score)
            
            # Get top N recommendations
            top_recommendations = recommendations[:top_n]
            
            # Filter out very low similarity scores
            top_recommendations = [
                rec for rec in top_recommendations 
                if rec['similarity_score'] > 0.01  # Minimum threshold
            ]
            
            # Log recommendations
            logger.info(f"Generated {len(top_recommendations)} recommendations for student {student_id}")
            for rec in top_recommendations:
                logger.info(f"  - {rec['career']}: {rec['similarity_score']:.3f}")
            
            return top_recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations for student {student_id}: {e}")
            return []
    
    def _apply_academic_boost(self, recommendations: List[Dict], academic_score: float) -> List[Dict]:
        """
        Apply a small boost to recommendations based on academic score.
        
        Args:
            recommendations (List[Dict]): List of recommendations
            academic_score (float): Student's academic score
            
        Returns:
            List[Dict]: Recommendations with academic boost applied
        """
        try:
            # Normalize academic score to 0-1 range
            normalized_score = academic_score / 100.0
            
            # Apply small boost (max 0.05) based on academic performance
            boost_factor = normalized_score * 0.05
            
            for rec in recommendations:
                # Apply boost only if similarity score is reasonable
                if rec['similarity_score'] > 0.1:
                    rec['similarity_score'] = min(1.0, rec['similarity_score'] + boost_factor)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error applying academic boost: {e}")
            return recommendations
    
    def save_recommendations_to_db(self, student_id: int, recommendations: List[Dict]) -> None:
        """
        Save recommendations to the database.
        
        Args:
            student_id (int): Student ID
            recommendations (List[Dict]): List of recommendations to save
        """
        try:
            # Clear old recommendations for this student
            clear_old_recommendations(student_id)
            
            # Save new recommendations
            for rec in recommendations:
                add_recommendation(
                    student_id=student_id,
                    recommended_career=rec['career'],
                    similarity_score=rec['similarity_score']
                )
            
            logger.info(f"Saved {len(recommendations)} recommendations to database for student {student_id}")
            
        except Exception as e:
            logger.error(f"Error saving recommendations to database: {e}")
            raise
    
    def get_stored_recommendations(self, student_id: int) -> List[Dict]:
        """
        Get stored recommendations for a student from the database.
        
        Args:
            student_id (int): Student ID
            
        Returns:
            List[Dict]: List of stored recommendations
        """
        try:
            db_recommendations = get_recommendations(student_id)
            
            # Convert to the expected format
            recommendations = []
            for rec in db_recommendations:
                recommendations.append({
                    'career': rec['recommended_career'],
                    'similarity_score': rec['similarity_score'],
                    'timestamp': rec['timestamp']
                })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error retrieving stored recommendations for student {student_id}: {e}")
            return []
    
    def get_career_details(self, career_name: str) -> Optional[Dict]:
        """
        Get detailed information about a specific career from the database.
        """
        from database.db import fetch_career_by_name
        try:
            career = fetch_career_by_name(career_name)
            return career
        except Exception as e:
            logger.error(f"Error retrieving career details for {career_name}: {e}")
            return None
    
    def get_all_careers(self) -> List[Dict]:
        """
        Get all available careers in the system.
        
        Returns:
            List[Dict]: List of all careers
        """
        try:
            return self.career_dataset.to_dict('records')
        except Exception as e:
            logger.error(f"Error retrieving all careers: {e}")
            return []
    
    def update_career_dataset(self, new_careers: List[Dict]) -> None:
        """
        Update the career dataset with new careers.
        
        Args:
            new_careers (List[Dict]): List of new career dictionaries
        """
        try:
            # Convert to DataFrame
            new_df = pd.DataFrame(new_careers)
            
            # Validate required columns
            required_columns = ['career_name', 'career_skills', 'required_interest']
            if not all(col in new_df.columns for col in required_columns):
                raise ValueError(f"New careers must have columns: {required_columns}")
            
            # Append to existing dataset
            self.career_dataset = pd.concat([self.career_dataset, new_df], ignore_index=True)
            
            # Update model info
            self.vectorizer.save_model_info(self.model_info_path)
            
            logger.info(f"Updated career dataset with {len(new_careers)} new careers")
            
        except Exception as e:
            logger.error(f"Error updating career dataset: {e}")
            raise
    
    def get_recommendation_stats(self) -> Dict:
        """
        Get statistics about the recommendation system.
        
        Returns:
            Dict: System statistics
        """
        try:
            stats = {
                'total_careers': len(self.career_dataset),
                'bert_model_name': self.vectorizer.model_name,
                'embedding_dimension': self.vectorizer.get_embedding_dimension(),
                'device': self.vectorizer.device,
                'is_initialized': self.is_initialized,
                'career_list': self.career_dataset['career'].tolist()
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting recommendation stats: {e}")
            return {}
    
    def validate_student_input(self, skills: str, interests: str, academic_score: float) -> Tuple[bool, str]:
        """
        Validate student input data.
        
        Args:
            skills (str): Student's skills
            interests (str): Student's interests
            academic_score (float): Student's academic score
            
        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        try:
            # Check if skills and interests are provided
            if not skills or not skills.strip():
                return False, "Skills cannot be empty"
            
            if not interests or not interests.strip():
                return False, "Interests cannot be empty"
            
            # Check academic score range
            if not isinstance(academic_score, (int, float)):
                return False, "Academic score must be a number"
            
            if not (0 <= academic_score <= 100):
                return False, "Academic score must be between 0 and 100"
            
            # Check minimum length
            if len(skills.strip()) < 3:
                return False, "Skills must be at least 3 characters long"
            
            if len(interests.strip()) < 3:
                return False, "Interests must be at least 3 characters long"
            
            return True, ""
            
        except Exception as e:
            logger.error(f"Error validating student input: {e}")
            return False, f"Validation error: {str(e)}"
