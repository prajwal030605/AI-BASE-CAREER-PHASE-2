"""
Student Career Recommendation System
Main Flask Application Entry Point

This application provides career recommendations to students based on their skills,
interests, and academic data using BERT-based embeddings and cosine similarity.
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import logging
import os
from datetime import datetime

# Import custom modules
from database.supabase_db import supabase_db
from routes.student_routes import student_bp
from ml_model.recommender import CareerRecommender

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# Register blueprints
app.register_blueprint(student_bp, url_prefix='/api')

# Initialize database
supabase_db.init_db()

# Initialize career recommender
career_recommender = CareerRecommender()

# Set the career recommender in the routes module
from routes.student_routes import set_career_recommender
set_career_recommender(career_recommender)

@app.route('/')
def index():
    """Home page with navigation to main features."""
    return render_template('index.html')

@app.route('/add_student_form')
def add_student_form():
    """Display form to add new student."""
    return render_template('add_student.html')

@app.route('/view_recommendations')
def view_recommendations():
    """Display page to view recommendations."""
    return render_template('view_recommendations.html')

@app.route('/feedback')
def feedback():
    """Feedback page."""
    return render_template('feedback.html')

@app.route('/students')
def students_page():
    """Display all students page."""
    return render_template('students.html')

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logging.error(f"Internal server error: {error}")
    return render_template('500.html'), 500

if __name__ == '__main__':
    logging.info("Starting Student Career Recommendation System...")
    app.run(debug=True, host='0.0.0.0', port=8080)
