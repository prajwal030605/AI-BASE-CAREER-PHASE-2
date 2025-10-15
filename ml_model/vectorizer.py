"""
BERT-based Vectorizer module for Student Career Recommendation System

This module handles text preprocessing, BERT-based embeddings generation, and cosine similarity
calculations for matching student skills and interests with career requirements using
sentence-transformers library with the all-MiniLM-L6-v2 model.
"""

import re
import logging
import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
from sklearn.metrics.pairwise import cosine_similarity
import pickle
import os
import os as _os
# Avoid importing large optional backends (TensorFlow/JAX) via transformers transitively
_os.environ.setdefault('USE_TF', '0')
_os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '3')
_os.environ.setdefault('DISABLE_JAX', 'true')
_os.environ.setdefault('JAX_DISABLE_MOST_WARNINGS', '1')
_os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')

import torch
from sentence_transformers import SentenceTransformer

# Configure logging
logger = logging.getLogger(__name__)

class BERTVectorizer:
    """
    A class to handle text preprocessing and BERT-based embeddings for career recommendations.
    Uses sentence-transformers with the all-MiniLM-L6-v2 model for generating embeddings.
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", device: str = None):
        """
        Initialize the BERTVectorizer.
        
        Args:
            model_name (str): Name of the sentence-transformer model to use
            device (str): Device to run the model on ('cpu', 'cuda', or None for auto)
        """
        self.model_name = model_name
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = None
        self.is_loaded = False
        
        # Load the model
        self._load_model()
    
    def _load_model(self) -> None:
        """
        Load the sentence-transformer model.
        """
        try:
            logger.info(f"Loading BERT model: {self.model_name} on device: {self.device}")
            self.model = SentenceTransformer(self.model_name, device=self.device)
            self.is_loaded = True
            logger.info(f"Successfully loaded BERT model: {self.model_name}")
        except Exception as e:
            logger.error(f"Error loading BERT model: {e}")
            raise
    
    def preprocess_text(self, text: str) -> str:
        """
        Preprocess text by cleaning and normalizing.
        
        Args:
            text (str): Raw text input
            
        Returns:
            str: Preprocessed text
        """
        if not text or not isinstance(text, str):
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove special characters and digits, keep only letters, spaces, and common punctuation
        text = re.sub(r'[^a-zA-Z\s,.-]', ' ', text)
        
        # Remove extra whitespaces
        text = re.sub(r'\s+', ' ', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def preprocess_skills_interests(self, skills: str, interests: str) -> str:
        """
        Combine and preprocess skills and interests into a single text.
        
        Args:
            skills (str): Comma-separated skills
            interests (str): Comma-separated interests
            
        Returns:
            str: Combined and preprocessed text
        """
        # Combine skills and interests
        combined_text = f"{skills} {interests}"
        
        # Split by common delimiters and clean
        terms = re.split(r'[,;|&]', combined_text)
        cleaned_terms = [self.preprocess_text(term) for term in terms]
        
        # Remove empty terms and join
        cleaned_terms = [term for term in cleaned_terms if term]
        return ' '.join(cleaned_terms)
    
    def generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """
        Generate BERT embeddings for a list of texts.
        
        Args:
            texts (List[str]): List of preprocessed texts
            
        Returns:
            np.ndarray: BERT embeddings matrix
        """
        if not self.is_loaded:
            raise ValueError("BERT model must be loaded before generating embeddings")
        
        try:
            # Handle empty texts
            valid_texts = [text if text and text.strip() else "unknown" for text in texts]
            
            # Generate embeddings using sentence-transformers
            embeddings = self.model.encode(valid_texts, convert_to_numpy=True)
            
            logger.info(f"Generated BERT embeddings for {len(valid_texts)} texts with shape: {embeddings.shape}")
            
            return embeddings
            
        except Exception as e:
            logger.error(f"Error generating BERT embeddings: {e}")
            raise
    
    def calculate_cosine_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two embeddings.
        
        Args:
            embedding1 (np.ndarray): First embedding vector
            embedding2 (np.ndarray): Second embedding vector
            
        Returns:
            float: Cosine similarity score (0-1)
        """
        try:
            # Ensure vectors are 2D for sklearn
            if embedding1.ndim == 1:
                embedding1 = embedding1.reshape(1, -1)
            if embedding2.ndim == 1:
                embedding2 = embedding2.reshape(1, -1)
            
            similarity = cosine_similarity(embedding1, embedding2)[0][0]
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Error calculating cosine similarity: {e}")
            return 0.0
    
    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of the BERT embeddings.
        
        Returns:
            int: Embedding dimension
        """
        if not self.is_loaded:
            return 0
        
        # Generate a test embedding to get the dimension
        test_embedding = self.model.encode(["test"], convert_to_numpy=True)
        return test_embedding.shape[1]
    
    def save_model_info(self, filepath: str) -> None:
        """
        Save model information to a file (for tracking purposes).
        
        Args:
            filepath (str): Path to save the model info
        """
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            model_info = {
                'model_name': self.model_name,
                'device': self.device,
                'is_loaded': self.is_loaded,
                'embedding_dimension': self.get_embedding_dimension()
            }
            
            with open(filepath, 'wb') as f:
                pickle.dump(model_info, f)
            
            logger.info(f"Model info saved to {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving model info: {e}")
            raise
    
    def load_model_info(self, filepath: str) -> Dict:
        """
        Load model information from a file.
        
        Args:
            filepath (str): Path to load the model info from
            
        Returns:
            Dict: Model information
        """
        try:
            with open(filepath, 'rb') as f:
                model_info = pickle.load(f)
            
            logger.info(f"Model info loaded from {filepath}")
            return model_info
            
        except Exception as e:
            logger.error(f"Error loading model info: {e}")
            return {}

def create_career_dataset() -> pd.DataFrame:
    """
    Create a predefined dataset of careers with their required skills and interests.
    
    Returns:
        pd.DataFrame: DataFrame with career information
    """
    career_data = [
        {
            'career': 'Data Scientist',
            'required_skills': 'python, machine learning, statistics, data analysis, sql, pandas, numpy, scikit-learn, deep learning, data visualization',
            'required_interests': 'analytics, problem solving, mathematics, research, technology, artificial intelligence'
        },
        {
            'career': 'Software Engineer',
            'required_skills': 'programming, software development, algorithms, data structures, debugging, version control, testing, system design',
            'required_interests': 'technology, problem solving, innovation, coding, software architecture, computer science'
        },
        {
            'career': 'Web Developer',
            'required_skills': 'html, css, javascript, react, node.js, web development, frontend, backend, responsive design, api development',
            'required_interests': 'web design, user experience, technology, creativity, digital media, internet'
        },
        {
            'career': 'Machine Learning Engineer',
            'required_skills': 'python, machine learning, deep learning, tensorflow, pytorch, mlops, model deployment, data engineering, statistics',
            'required_interests': 'artificial intelligence, automation, research, technology, mathematics, innovation'
        },
        {
            'career': 'Data Analyst',
            'required_skills': 'excel, sql, data analysis, statistics, visualization, business intelligence, reporting, data cleaning, python',
            'required_interests': 'analytics, business, research, problem solving, mathematics, reporting'
        },
        {
            'career': 'DevOps Engineer',
            'required_skills': 'docker, kubernetes, aws, azure, ci/cd, linux, automation, monitoring, infrastructure, cloud computing',
            'required_interests': 'automation, cloud computing, system administration, technology, efficiency, scalability'
        },
        {
            'career': 'Cybersecurity Analyst',
            'required_skills': 'network security, penetration testing, vulnerability assessment, incident response, security tools, risk management',
            'required_interests': 'security, technology, problem solving, investigation, risk assessment, protection'
        },
        {
            'career': 'Product Manager',
            'required_skills': 'project management, product strategy, market research, user research, analytics, communication, leadership',
            'required_interests': 'business, strategy, user experience, innovation, leadership, market analysis'
        },
        {
            'career': 'UX/UI Designer',
            'required_skills': 'user experience, user interface, design thinking, prototyping, figma, adobe creative suite, wireframing, usability testing',
            'required_interests': 'design, user experience, creativity, psychology, technology, visual communication'
        },
        {
            'career': 'Business Analyst',
            'required_skills': 'business analysis, requirements gathering, process improvement, data analysis, sql, excel, project management, communication',
            'required_interests': 'business, analysis, problem solving, process improvement, data, strategy'
        },
        {
            'career': 'Mobile App Developer',
            'required_skills': 'mobile development, ios, android, react native, flutter, swift, kotlin, mobile ui, app store, api integration',
            'required_interests': 'mobile technology, app development, user experience, innovation, programming, design'
        },
        {
            'career': 'Cloud Architect',
            'required_skills': 'cloud computing, aws, azure, gcp, infrastructure design, microservices, scalability, security, cost optimization',
            'required_interests': 'cloud technology, architecture, scalability, innovation, system design, technology'
        },
        {
            'career': 'Digital Marketing Specialist',
            'required_skills': 'seo, sem, social media marketing, content marketing, analytics, google ads, facebook ads, email marketing, crm',
            'required_interests': 'marketing, digital media, creativity, analytics, social media, brand management'
        },
        {
            'career': 'Database Administrator',
            'required_skills': 'database management, sql, mysql, postgresql, oracle, performance tuning, backup, recovery, data modeling',
            'required_interests': 'data management, system administration, optimization, technology, problem solving, reliability'
        },
        {
            'career': 'AI Research Scientist',
            'required_skills': 'artificial intelligence, machine learning, deep learning, research, python, tensorflow, pytorch, mathematics, statistics',
            'required_interests': 'research, artificial intelligence, innovation, mathematics, technology, scientific discovery'
        }
    ]
    
    return pd.DataFrame(career_data)

def calculate_similarity_scores(student_text: str, career_texts: List[str], vectorizer: BERTVectorizer) -> List[float]:
    """
    Calculate similarity scores between student text and career texts using BERT embeddings.
    
    Args:
        student_text (str): Preprocessed student skills and interests
        career_texts (List[str]): List of preprocessed career requirement texts
        vectorizer (BERTVectorizer): Loaded BERT vectorizer
        
    Returns:
        List[float]: List of similarity scores
    """
    try:
        # Generate embeddings for student text
        student_embedding = vectorizer.generate_embeddings([student_text])
        
        # Generate embeddings for career texts
        career_embeddings = vectorizer.generate_embeddings(career_texts)
        
        # Calculate similarities
        similarities = []
        for i in range(len(career_texts)):
            similarity = vectorizer.calculate_cosine_similarity(
                student_embedding[0], 
                career_embeddings[i]
            )
            similarities.append(similarity)
        
        logger.info(f"Calculated {len(similarities)} similarity scores using BERT embeddings")
        
        return similarities
        
    except Exception as e:
        logger.error(f"Error calculating similarity scores: {e}")
        return [0.0] * len(career_texts)