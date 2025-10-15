# Supabase Database Implementation Guide

This document provides a complete guide for implementing the new Supabase database schema for the Career Recommendation System.

## Overview

The new database structure includes:
- **5 Tables**: users, details, careers, recommendations, feedback
- **3 Triggers**: Auto-update, auto-recommendations, cascade delete
- **2 Views**: user_career_view, feedback_summary_view
- **Foreign Key Constraints**: Proper linkages between tables
- **Indexes**: Performance optimization

## 1. Database Schema

### Tables Structure

```sql
-- Users table - stores user/student details
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    user_name VARCHAR(255) NOT NULL,
    user_email VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Details table - stores additional user details
CREATE TABLE IF NOT EXISTS details (
    detail_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    academic_score DECIMAL(5,2) NOT NULL CHECK (academic_score >= 0 AND academic_score <= 100),
    skills TEXT NOT NULL,
    interest TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Careers table - stores all career information
CREATE TABLE IF NOT EXISTS careers (
    career_id SERIAL PRIMARY KEY,
    career_name VARCHAR(255) UNIQUE NOT NULL,
    career_skills TEXT NOT NULL,
    required_interest TEXT NOT NULL,
    career_description TEXT,
    embedding_vector BYTEA,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Recommendations table - stores career recommendations per user
CREATE TABLE IF NOT EXISTS recommendations (
    rec_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    career_id INTEGER NOT NULL REFERENCES careers(career_id) ON DELETE CASCADE,
    match_score DECIMAL(5,4) NOT NULL CHECK (match_score >= 0 AND match_score <= 1),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Feedback table - stores user feedback
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    comments TEXT,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

## 2. Indexes for Performance

```sql
-- Indexes for foreign keys
CREATE INDEX IF NOT EXISTS idx_details_user_id ON details(user_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_user_id ON recommendations(user_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_career_id ON recommendations(career_id);
CREATE INDEX IF NOT EXISTS idx_feedback_user_id ON feedback(user_id);

-- Indexes for frequently queried columns
CREATE INDEX IF NOT EXISTS idx_users_email ON users(user_email);
CREATE INDEX IF NOT EXISTS idx_careers_name ON careers(career_name);
CREATE INDEX IF NOT EXISTS idx_recommendations_match_score ON recommendations(match_score DESC);
CREATE INDEX IF NOT EXISTS idx_recommendations_created_at ON recommendations(created_at);
```

## 3. Triggers Implementation

### Trigger 1: Auto-update updated_at in details table

```sql
-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_details_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to call the function
CREATE TRIGGER trigger_update_details_updated_at
    BEFORE UPDATE ON details
    FOR EACH ROW
    EXECUTE FUNCTION update_details_updated_at();
```

### Trigger 2: Auto-generate recommendations (Application Logic)

```sql
-- Function for auto-generating recommendations (called from application)
CREATE OR REPLACE FUNCTION auto_generate_recommendations()
RETURNS TRIGGER AS $$
BEGIN
    -- This function will be called from the application after user creation
    -- The actual recommendation generation will be handled by the ML model
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
```

**Note**: The actual recommendation generation is handled in the application logic when a new user is added, as it requires the ML model to generate embeddings and calculate similarity scores.

### Trigger 3: Cascade delete cleanup

```sql
-- Function for additional cleanup when user is deleted
CREATE OR REPLACE FUNCTION cleanup_user_data()
RETURNS TRIGGER AS $$
BEGIN
    -- Additional cleanup logic can be added here if needed
    -- The CASCADE constraints already handle the main cleanup
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

-- Trigger to call the cleanup function
CREATE TRIGGER trigger_cleanup_user_data
    BEFORE DELETE ON users
    FOR EACH ROW
    EXECUTE FUNCTION cleanup_user_data();
```

## 4. Views Implementation

### View 1: User Career View

```sql
-- Combines users, details, and recommendations to show user name, interests, top recommended career names, and match scores
CREATE OR REPLACE VIEW user_career_view AS
SELECT 
    u.user_id,
    u.user_name,
    u.user_email,
    d.skills,
    d.interest,
    c.career_name,
    r.match_score,
    r.created_at as recommendation_date
FROM users u
LEFT JOIN details d ON u.user_id = d.user_id
LEFT JOIN recommendations r ON u.user_id = r.user_id
LEFT JOIN careers c ON r.career_id = c.career_id
ORDER BY u.user_id, r.match_score DESC;
```

### View 2: Feedback Summary View

```sql
-- Joins users and feedback to show average rating per user
CREATE OR REPLACE VIEW feedback_summary_view AS
SELECT 
    u.user_id,
    u.user_name,
    u.user_email,
    COUNT(f.feedback_id) as total_feedback,
    AVG(f.rating) as average_rating,
    MAX(f.created_at) as last_feedback_date
FROM users u
LEFT JOIN feedback f ON u.user_id = f.user_id
GROUP BY u.user_id, u.user_name, u.user_email
ORDER BY average_rating DESC NULLS LAST;
```

## 5. Row Level Security (RLS)

```sql
-- Enable RLS on all tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE details ENABLE ROW LEVEL SECURITY;
ALTER TABLE careers ENABLE ROW LEVEL SECURITY;
ALTER TABLE recommendations ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;

-- Create policies for public access (adjust based on your security requirements)
CREATE POLICY "Allow all operations on users" ON users FOR ALL USING (true);
CREATE POLICY "Allow all operations on details" ON details FOR ALL USING (true);
CREATE POLICY "Allow all operations on careers" ON careers FOR ALL USING (true);
CREATE POLICY "Allow all operations on recommendations" ON recommendations FOR ALL USING (true);
CREATE POLICY "Allow all operations on feedback" ON feedback FOR ALL USING (true);
```

## 6. Utility Functions

### Function to get user statistics

```sql
CREATE OR REPLACE FUNCTION get_user_stats()
RETURNS TABLE (
    total_users BIGINT,
    total_recommendations BIGINT,
    total_feedback BIGINT,
    avg_academic_score DECIMAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        (SELECT COUNT(*) FROM users) as total_users,
        (SELECT COUNT(*) FROM recommendations) as total_recommendations,
        (SELECT COUNT(*) FROM feedback) as total_feedback,
        (SELECT AVG(academic_score) FROM details) as avg_academic_score;
END;
$$ LANGUAGE plpgsql;
```

### Function to get top recommended careers

```sql
CREATE OR REPLACE FUNCTION get_top_careers(limit_count INTEGER DEFAULT 10)
RETURNS TABLE (
    career_name VARCHAR,
    total_recommendations BIGINT,
    avg_match_score DECIMAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        c.career_name,
        COUNT(r.rec_id) as total_recommendations,
        AVG(r.match_score) as avg_match_score
    FROM careers c
    LEFT JOIN recommendations r ON c.career_id = r.career_id
    GROUP BY c.career_id, c.career_name
    ORDER BY total_recommendations DESC, avg_match_score DESC
    LIMIT limit_count;
END;
$$ LANGUAGE plpgsql;
```

## 7. Foreign Key Constraints Summary

The following foreign key relationships are established:

1. **details.user_id** → **users.user_id** (CASCADE DELETE)
2. **recommendations.user_id** → **users.user_id** (CASCADE DELETE)
3. **recommendations.career_id** → **careers.career_id** (CASCADE DELETE)
4. **feedback.user_id** → **users.user_id** (CASCADE DELETE)

## 8. Implementation Steps

### Step 1: Execute SQL Schema
1. Open Supabase SQL Editor
2. Copy and paste the complete SQL from `database/supabase_schema.sql`
3. Execute the SQL to create all tables, triggers, views, and constraints

### Step 2: Populate Careers Table
1. Run the population script:
   ```bash
   python scripts/populate_careers.py
   ```

### Step 3: Verify Implementation
1. Check that all tables are created
2. Verify triggers are working
3. Test views with sample queries
4. Confirm foreign key constraints are in place

## 9. API Endpoints

The following API endpoints are available with the new schema:

### User Management
- `POST /api/add_student` - Add new user and details
- `GET /api/users` - Get all users
- `GET /api/user/<user_id>` - Get specific user

### Recommendations
- `GET /api/recommend/<user_id>` - Get recommendations for user
- `POST /api/get_recommendations` - Get recommendations from text input

### Careers
- `GET /api/careers` - Get all careers
- `GET /api/career/<career_name>` - Get specific career details

### Feedback
- `POST /api/feedback` - Add user feedback
- `GET /api/feedback/<user_id>` - Get user feedback

### Statistics
- `GET /api/stats` - Get system statistics

## 10. Testing Queries

### Test Views
```sql
-- Test user_career_view
SELECT * FROM user_career_view LIMIT 5;

-- Test feedback_summary_view
SELECT * FROM feedback_summary_view LIMIT 5;
```

### Test Triggers
```sql
-- Test updated_at trigger
UPDATE details SET skills = 'Updated skills' WHERE user_id = 1;
-- Check that updated_at was automatically updated
```

### Test Foreign Key Constraints
```sql
-- Test cascade delete
DELETE FROM users WHERE user_id = 1;
-- Check that related records in details, recommendations, and feedback are also deleted
```

## 11. Database Relationships Diagram

```
users (1) ←→ (1) details
  ↓
  (1) ←→ (M) recommendations ←→ (M) careers
  ↓
  (1) ←→ (M) feedback
```

## 12. Notes

- All timestamps use `TIMESTAMP WITH TIME ZONE` for proper timezone handling
- BERT embeddings are stored as `BYTEA` (binary data) in the careers table
- The system maintains backward compatibility with existing ML models
- Row Level Security is enabled but configured for public access (adjust as needed)
- All foreign key constraints use CASCADE DELETE for data integrity

This implementation provides a robust, scalable database structure that supports the career recommendation system while maintaining proper DBMS concepts and relationships.
