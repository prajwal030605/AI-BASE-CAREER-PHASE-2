#!/usr/bin/env python3
"""
Script to populate the feedback table with sample data for testing purposes.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.supabase_db import supabase_db
import random
from datetime import datetime, timedelta

def populate_feedback():
    """Populate feedback table with sample data."""
    
    if not supabase_db.is_available():
        print("❌ Supabase not available")
        return False
    
    # Sample feedback data
    sample_feedback = [
        {
            "user_id": 1,
            "rating": 4,
            "comments": "Great recommendations! The data science suggestions really match my interests."
        },
        {
            "user_id": 1,
            "rating": 5,
            "comments": "Excellent system! Very accurate career suggestions."
        },
        {
            "user_id": 2,
            "rating": 3,
            "comments": "Good recommendations, but could use more variety in career options."
        },
        {
            "user_id": 4,
            "rating": 5,
            "comments": "Perfect match! The AI really understands my skills and interests."
        },
        {
            "user_id": 5,
            "rating": 4,
            "comments": "Very helpful recommendations. The machine learning careers are exactly what I was looking for."
        },
        {
            "user_id": 6,
            "rating": 2,
            "comments": "Some recommendations were not relevant to my background."
        },
        {
            "user_id": 8,
            "rating": 5,
            "comments": "Amazing! The system perfectly identified my interest in web development."
        },
        {
            "user_id": 8,
            "rating": 4,
            "comments": "Good suggestions overall. Would like to see more creative career options."
        }
    ]
    
    print("🔄 Adding sample feedback data...")
    
    success_count = 0
    for feedback in sample_feedback:
        try:
            feedback_id = supabase_db.add_feedback(
                user_id=feedback["user_id"],
                comments=feedback["comments"],
                rating=feedback["rating"]
            )
            print(f"✅ Added feedback for user {feedback['user_id']} (ID: {feedback_id})")
            success_count += 1
        except Exception as e:
            print(f"❌ Error adding feedback for user {feedback['user_id']}: {e}")
    
    print(f"\n🎉 Successfully added {success_count} feedback entries!")
    return True

def show_feedback_stats():
    """Show current feedback statistics."""
    try:
        # Get all feedback
        all_feedback = supabase_db.get_all_feedback()
        
        if not all_feedback:
            print("📊 No feedback data found")
            return
        
        # Calculate statistics
        total_feedback = len(all_feedback)
        avg_rating = sum(f['rating'] for f in all_feedback) / total_feedback
        
        print(f"\n📊 Feedback Statistics:")
        print(f"   Total feedback entries: {total_feedback}")
        print(f"   Average rating: {avg_rating:.2f}/5")
        
        # Show feedback by user
        user_feedback = {}
        for feedback in all_feedback:
            user_id = feedback['user_id']
            if user_id not in user_feedback:
                user_feedback[user_id] = []
            user_feedback[user_id].append(feedback)
        
        print(f"\n👥 Feedback by User:")
        for user_id, feedbacks in user_feedback.items():
            user_avg = sum(f['rating'] for f in feedbacks) / len(feedbacks)
            print(f"   User {user_id}: {len(feedbacks)} feedback(s), avg rating: {user_avg:.2f}/5")
            
    except Exception as e:
        print(f"❌ Error getting feedback stats: {e}")

if __name__ == "__main__":
    print("🚀 Populating Feedback Table with Sample Data")
    print("=" * 50)
    
    if populate_feedback():
        show_feedback_stats()
    else:
        print("❌ Failed to populate feedback table")

