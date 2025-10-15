"""
Flask API routes for Student Career Recommendation System

This module contains all the REST API endpoints for student operations,
including adding students, getting recommendations, and managing student data.
"""

from flask import Blueprint, request, jsonify, current_app
import logging
import re
from datetime import datetime
from typing import Dict, Any

from database.supabase_db import supabase_db
from ml_model.recommender import CareerRecommender
import numpy as np
import struct

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint
student_bp = Blueprint('student', __name__)

# Initialize career recommender (will be set by main app)
career_recommender = None

def set_career_recommender(recommender: CareerRecommender):
    """Set the career recommender instance."""
    global career_recommender
    career_recommender = recommender

def validate_email(email: str) -> bool:
    """
    Validate email format.
    
    Args:
        email (str): Email address to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def sanitize_input(text: str) -> str:
    """
    Sanitize user input to prevent basic injection attacks.
    
    Args:
        text (str): Input text to sanitize
        
    Returns:
        str: Sanitized text
    """
    if not text:
        return ""
    
    # Remove potentially dangerous characters
    text = re.sub(r'[<>"\';\\]', '', text)
    
    # Limit length
    text = text[:500]
    
    return text.strip()

@student_bp.route('/add_student', methods=['POST'])
def add_student_endpoint():
    """
    Add a new student to the system.
    
    Expected JSON payload:
    {
        "name": "Student Name",
        "email": "student@example.com",
        "academic_score": 85.5,
        "skills": "python, machine learning, data analysis",
        "interests": "technology, research, problem solving"
    }
    
    Returns:
        JSON response with student ID or error message
    """
    try:
        # Get JSON data
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No JSON data provided'
            }), 400
        
        # Extract and validate required fields
        required_fields = ['name', 'email', 'academic_score', 'skills', 'interests']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400
        
        # Sanitize inputs
        name = sanitize_input(data['name'])
        email = sanitize_input(data['email']).lower()
        skills = sanitize_input(data['skills'])
        interests = sanitize_input(data['interests'])
        
        # Validate email format
        if not validate_email(email):
            return jsonify({
                'success': False,
                'error': 'Invalid email format'
            }), 400
        
        # Validate academic score
        try:
            academic_score = float(data['academic_score'])
            if not (0 <= academic_score <= 100):
                return jsonify({
                    'success': False,
                    'error': 'Academic score must be between 0 and 100'
                }), 400
        except (ValueError, TypeError):
            return jsonify({
                'success': False,
                'error': 'Academic score must be a valid number'
            }), 400
        
        # Validate skills and interests
        if not skills or len(skills.strip()) < 3:
            return jsonify({
                'success': False,
                'error': 'Skills must be at least 3 characters long'
            }), 400
        
        if not interests or len(interests.strip()) < 3:
            return jsonify({
                'success': False,
                'error': 'Interests must be at least 3 characters long'
            }), 400
        
        # Add user to database
        user_id = supabase_db.add_user(name, email)
        
        # Add user details
        detail_id = supabase_db.add_user_details(user_id, academic_score, skills, interests)
        
        # Log the operation
        logger.info(f"User added successfully: {name} (ID: {user_id}, Email: {email})")
        
        return jsonify({
            'success': True,
            'message': 'User added successfully',
            'user_id': user_id,
            'detail_id': detail_id,
            'data': {
                'name': name,
                'email': email,
                'academic_score': academic_score,
                'skills': skills,
                'interests': interests
            }
        }), 201
        
    except Exception as e:
        error_msg = str(e)
        if 'UNIQUE constraint failed' in error_msg:
            return jsonify({
                'success': False,
                'error': 'Email already exists in the system'
            }), 409
        else:
            logger.error(f"Error adding student: {e}")
            return jsonify({
                'success': False,
                'error': 'Internal server error'
            }), 500

@student_bp.route('/recommend/<int:user_id>', methods=['GET'])
def get_recommendations_endpoint(user_id: int):
    """
    Get career recommendations for a specific user.
    
    Args:
        user_id (int): User ID
        
    Query Parameters:
        top_n (int): Number of recommendations to return (default: 5)
        force_refresh (bool): Force refresh recommendations (default: false)
        
    Returns:
        JSON response with recommendations or error message
    """
    try:
        # Get query parameters
        top_n = request.args.get('top_n', 5, type=int)
        force_refresh = request.args.get('force_refresh', 'false').lower() == 'true'
        
        # Validate top_n
        if not (1 <= top_n <= 20):
            return jsonify({
                'success': False,
                'error': 'top_n must be between 1 and 20'
            }), 400
        
        # Get user data
        user = supabase_db.get_user(user_id)
        if not user:
            return jsonify({
                'success': False,
                'error': f'User with ID {user_id} not found'
            }), 404
        
        # Get user details
        user_details = supabase_db.get_user_details(user_id)
        if not user_details:
            return jsonify({
                'success': False,
                'error': f'User details not found for user {user_id}'
            }), 404
        
        # Check if we should use stored recommendations
        if not force_refresh:
            stored_recommendations = supabase_db.get_recommendations(user_id)
            if stored_recommendations:
                # Convert to expected format
                recommendations = []
                for rec in stored_recommendations[:top_n]:
                    career_info = rec.get('careers', {})
                    recommendations.append({
                        'career': career_info.get('career_name', 'Unknown'),
                        'similarity_score': rec['match_score'],
                        'timestamp': rec['created_at']
                    })
                
                logger.info(f"Retrieved {len(recommendations)} stored recommendations for user {user_id}")
                
                return jsonify({
                    'success': True,
                    'user_id': user_id,
                    'user_name': user['user_name'],
                    'recommendations': recommendations,
                    'cached': True
                })
        
        # Generate new recommendations
        if not career_recommender:
            return jsonify({
                'success': False,
                'error': 'Recommendation system not available'
            }), 500
        
        # Validate user input
        is_valid, error_msg = career_recommender.validate_student_input(
            user_details['skills'], user_details['interest'], user_details['academic_score']
        )
        
        if not is_valid:
            return jsonify({
                'success': False,
                'error': f'Invalid user data: {error_msg}'
            }), 400
        
        # Get recommendations
        recommendations = career_recommender.get_career_recommendations(
            student_id=user_id,
            skills=user_details['skills'],
            interests=user_details['interest'],
            academic_score=user_details['academic_score'],
            top_n=top_n
        )
        
        if not recommendations:
            return jsonify({
                'success': False,
                'error': 'No recommendations could be generated'
            }), 500
        
        # Save recommendations to database using new schema
        supabase_db.clear_old_recommendations(user_id)
        for rec in recommendations:
            # Find career by name to get career_id
            career = supabase_db.fetch_career_by_name(rec['career'])
            if career:
                supabase_db.add_recommendation(
                    user_id=user_id,
                    career_id=career['career_id'],
                    match_score=rec['similarity_score']
                )
        
        # Log the operation
        logger.info(f"Generated {len(recommendations)} recommendations for user {user_id}")
        
        return jsonify({
            'success': True,
            'user_id': user_id,
            'user_name': user['user_name'],
            'recommendations': recommendations,
            'cached': False
        })
        
    except Exception as e:
        logger.error(f"Error getting recommendations for user {user_id}: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@student_bp.route('/get_recommendations', methods=['POST'])
def get_recommendations_by_text():
    """
    Get career recommendations directly from provided skills & interests.
    JSON body: {"skills":"...","interests":"...","top_n":5}
    """
    try:
        data = request.get_json() or {}
        skills = sanitize_input(data.get('skills', ''))
        interests = sanitize_input(data.get('interests', ''))
        top_n = int(data.get('top_n', 5))
        academic_score = float(data.get('academic_score', 0))

        if not career_recommender:
            return jsonify({'success': False, 'error': 'Recommendation system not available'}), 500

        is_valid, error_msg = career_recommender.validate_student_input(skills, interests, academic_score)
        if not is_valid:
            return jsonify({'success': False, 'error': f'Invalid input: {error_msg}'}), 400

        recs = career_recommender.get_career_recommendations(
            student_id=0,
            skills=skills,
            interests=interests,
            academic_score=academic_score,
            top_n=top_n
        )

        return jsonify({'success': True, 'recommendations': recs})
    except Exception as e:
        logger.error(f"Error in get_recommendations_by_text: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@student_bp.route('/students', methods=['GET'])
def get_all_students_endpoint():
    """
    Get all students in the system (compatibility endpoint).
    Maps to the new users endpoint but returns data in the old format.
    
    Query Parameters:
        limit (int): Maximum number of students to return (default: 100)
        offset (int): Number of students to skip (default: 0)
        
    Returns:
        JSON response with list of students in old format
    """
    try:
        # Get query parameters
        limit = request.args.get('limit', 100, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        # Get all users
        users = supabase_db.get_all_users()
        
        # Convert to old format for compatibility
        students = []
        for user in users:
            user_details = supabase_db.get_user_details(user['user_id'])
            if user_details:
                students.append({
                    'student_id': user['user_id'],
                    'name': user['user_name'],
                    'email': user['user_email'],
                    'academic_score': user_details['academic_score'],
                    'skills': user_details['skills'],
                    'interests': user_details['interest'],
                    'created_at': user['created_at']
                })
        
        # Apply pagination
        total_students = len(students)
        students = students[offset:offset + limit]
        
        # Get database stats
        stats = supabase_db.get_database_stats()
        
        logger.info(f"Retrieved {len(students)} students (total: {total_students})")
        return jsonify({
            'success': True,
            'students': students,
            'stats': {
                'student_count': total_students,
                'average_academic_score': stats.get('average_academic_score', 0),
                'recommendation_count': stats.get('recommendation_count', 0)
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error in get_all_students_endpoint: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@student_bp.route('/users', methods=['GET'])
def get_all_users_endpoint():
    """
    Get all users in the system.
    
    Query Parameters:
        limit (int): Maximum number of users to return (default: 100)
        offset (int): Number of users to skip (default: 0)
        
    Returns:
        JSON response with list of users
    """
    try:
        # Get query parameters
        limit = request.args.get('limit', 100, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        # Validate parameters
        if limit < 1 or limit > 1000:
            return jsonify({
                'success': False,
                'error': 'Limit must be between 1 and 1000'
            }), 400
        
        if offset < 0:
            return jsonify({
                'success': False,
                'error': 'Offset must be non-negative'
            }), 400
        
        # Get all users
        all_users = supabase_db.get_all_users()
        
        # Apply pagination
        users = all_users[offset:offset + limit]
        
        # Get database stats
        stats = supabase_db.get_database_stats()
        
        logger.info(f"Retrieved {len(users)} users (offset: {offset}, limit: {limit})")
        
        return jsonify({
            'success': True,
            'users': users,
            'pagination': {
                'total': len(all_users),
                'limit': limit,
                'offset': offset,
                'returned': len(users)
            },
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"Error retrieving users: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@student_bp.route('/student/<int:student_id>', methods=['GET'])
def get_student_endpoint(student_id: int):
    """
    Get a specific student by ID (compatibility endpoint).
    Maps to the new user endpoint but returns data in the old format.
    
    Args:
        student_id (int): The student ID to retrieve
        
    Returns:
        JSON response with student data in old format
    """
    try:
        # Get user data
        user = supabase_db.get_user(student_id)
        if not user:
            return jsonify({'success': False, 'error': f'Student with ID {student_id} not found'}), 404
        
        # Get user details
        user_details = supabase_db.get_user_details(student_id)
        if not user_details:
            return jsonify({'success': False, 'error': f'Student details for ID {student_id} not found'}), 404
        
        # Convert to old format
        student = {
            'student_id': user['user_id'],
            'name': user['user_name'],
            'email': user['user_email'],
            'academic_score': user_details['academic_score'],
            'skills': user_details['skills'],
            'interests': user_details['interest'],
            'created_at': user['created_at']
        }
        
        logger.info(f"Retrieved student: {user['user_name']} (ID: {student_id})")
        return jsonify({
            'success': True,
            'student': student
        }), 200
        
    except Exception as e:
        logger.error(f"Error in get_student_endpoint: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@student_bp.route('/user/<int:user_id>', methods=['GET'])
def get_user_endpoint(user_id: int):
    """
    Get a specific user by ID.
    
    Args:
        user_id (int): User ID
        
    Returns:
        JSON response with user data or error message
    """
    try:
        user = supabase_db.get_user(user_id)
        
        if not user:
            return jsonify({
                'success': False,
                'error': f'User with ID {user_id} not found'
            }), 404
        
        # Get user details
        user_details = supabase_db.get_user_details(user_id)
        
        # Combine user and details
        user_data = {
            **user,
            'details': user_details
        }
        
        logger.info(f"Retrieved user {user_id}")
        
        return jsonify({
            'success': True,
            'user': user_data
        })
        
    except Exception as e:
        logger.error(f"Error retrieving user {user_id}: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@student_bp.route('/careers', methods=['GET'])
def get_all_careers_endpoint():
    """
    Get all available careers in the system.
    
    Returns:
        JSON response with list of careers
    """
    try:
        careers = supabase_db.get_all_careers()
        
        logger.info(f"Retrieved {len(careers)} careers")
        
        return jsonify({
            'success': True,
            'careers': careers
        })
        
    except Exception as e:
        logger.error(f"Error retrieving careers: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@student_bp.route('/career/<career_name>', methods=['GET'])
def get_career_details_endpoint(career_name: str):
    """
    Get detailed information about a specific career.
    
    Args:
        career_name (str): Name of the career
        
    Returns:
        JSON response with career details or error message
    """
    try:
        career_details = supabase_db.fetch_career_by_name(career_name)
        
        if not career_details:
            return jsonify({
                'success': False,
                'error': f'Career "{career_name}" not found'
            }), 404
        
        logger.info(f"Retrieved career details for: {career_name}")
        
        return jsonify({
            'success': True,
            'career': career_details
        })
        
    except Exception as e:
        logger.error(f"Error retrieving career details for {career_name}: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@student_bp.route('/stats', methods=['GET'])
def get_system_stats_endpoint():
    """
    Get system statistics.
    
    Returns:
        JSON response with system statistics
    """
    try:
        # Get database stats
        db_stats = supabase_db.get_database_stats()
        
        # Get recommendation system stats
        rec_stats = {}
        if career_recommender:
            rec_stats = career_recommender.get_recommendation_stats()
        
        stats = {
            'database': db_stats,
            'recommendation_system': rec_stats,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info("Retrieved system statistics")
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"Error retrieving system stats: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@student_bp.route('/feedback', methods=['POST'])
def add_feedback_endpoint():
    """
    Add user feedback.
    
    Expected JSON payload:
    {
        "user_id": 1,
        "comments": "Great recommendations!",
        "rating": 5
    }
    
    Returns:
        JSON response with feedback ID or error message
    """
    try:
        # Get JSON data
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No JSON data provided'
            }), 400
        
        # Extract and validate required fields
        required_fields = ['user_id', 'comments', 'rating']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400
        
        # Validate user_id
        try:
            user_id = int(data['user_id'])
        except (ValueError, TypeError):
            return jsonify({
                'success': False,
                'error': 'User ID must be a valid integer'
            }), 400
        
        # Validate rating
        try:
            rating = int(data['rating'])
            if not (1 <= rating <= 5):
                return jsonify({
                    'success': False,
                    'error': 'Rating must be between 1 and 5'
                }), 400
        except (ValueError, TypeError):
            return jsonify({
                'success': False,
                'error': 'Rating must be a valid integer between 1 and 5'
            }), 400
        
        # Sanitize comments
        comments = sanitize_input(data['comments'])
        
        # Check if user exists
        user = supabase_db.get_user(user_id)
        if not user:
            return jsonify({
                'success': False,
                'error': f'User with ID {user_id} not found'
            }), 404
        
        # Add feedback
        feedback_id = supabase_db.add_feedback(user_id, comments, rating)
        
        # Log the operation
        logger.info(f"Feedback added successfully: User {user_id} (Feedback ID: {feedback_id})")
        
        return jsonify({
            'success': True,
            'message': 'Feedback added successfully',
            'feedback_id': feedback_id,
            'data': {
                'user_id': user_id,
                'comments': comments,
                'rating': rating
            }
        }), 201
        
    except Exception as e:
        logger.error(f"Error adding feedback: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@student_bp.route('/feedback/<int:user_id>', methods=['GET'])
def get_user_feedback_endpoint(user_id: int):
    """
    Get feedback for a specific user.
    
    Args:
        user_id (int): User ID
        
    Returns:
        JSON response with user feedback or error message
    """
    try:
        # Check if user exists
        user = supabase_db.get_user(user_id)
        if not user:
            return jsonify({
                'success': False,
                'error': f'User with ID {user_id} not found'
            }), 404
        
        # Get user feedback
        feedback = supabase_db.get_user_feedback(user_id)
        
        logger.info(f"Retrieved {len(feedback)} feedback entries for user {user_id}")
        
        return jsonify({
            'success': True,
            'user_id': user_id,
            'feedback': feedback
        })
        
    except Exception as e:
        logger.error(f"Error retrieving feedback for user {user_id}: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@student_bp.errorhandler(404)
def not_found(error):
    """Handle 404 errors for API routes."""
    return jsonify({
        'success': False,
        'error': 'API endpoint not found'
    }), 404

@student_bp.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors for API routes."""
    return jsonify({
        'success': False,
        'error': 'Method not allowed for this endpoint'
    }), 405
