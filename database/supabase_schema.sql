-- =====================================================
-- Supabase Database Schema for Career Recommendation System
-- =====================================================
-- This file contains the complete database schema with tables, triggers, and views
-- Execute this in Supabase SQL Editor to set up the new database structure

-- =====================================================
-- 1. CREATE TABLES
-- =====================================================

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

-- =====================================================
-- 2. CREATE INDEXES FOR PERFORMANCE
-- =====================================================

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

-- =====================================================
-- 3. CREATE TRIGGERS
-- =====================================================

-- Trigger 1: Auto-update updated_at in details table
CREATE OR REPLACE FUNCTION update_details_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_details_updated_at
    BEFORE UPDATE ON details
    FOR EACH ROW
    EXECUTE FUNCTION update_details_updated_at();

-- Trigger 2: Auto-generate recommendations when a new user is added
-- Note: This trigger will be implemented in the application logic since it requires ML model
-- For now, we'll create a placeholder trigger that can be enhanced later
CREATE OR REPLACE FUNCTION auto_generate_recommendations()
RETURNS TRIGGER AS $$
BEGIN
    -- This function will be called from the application after user creation
    -- The actual recommendation generation will be handled by the ML model
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger 3: Cascade delete - ensure related records are deleted when user is deleted
-- This is already handled by the CASCADE constraints in the foreign key definitions
-- But we can add a trigger for additional cleanup if needed
CREATE OR REPLACE FUNCTION cleanup_user_data()
RETURNS TRIGGER AS $$
BEGIN
    -- Additional cleanup logic can be added here if needed
    -- The CASCADE constraints already handle the main cleanup
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_cleanup_user_data
    BEFORE DELETE ON users
    FOR EACH ROW
    EXECUTE FUNCTION cleanup_user_data();

-- =====================================================
-- 4. CREATE VIEWS
-- =====================================================

-- View 1: User Career View - combines users, details, and recommendations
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

-- View 2: Feedback Summary View - shows average rating per user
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

-- =====================================================
-- 5. ENABLE ROW LEVEL SECURITY (RLS)
-- =====================================================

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

-- =====================================================
-- 6. UTILITY FUNCTIONS
-- =====================================================

-- Function to get user statistics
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

-- Function to get top recommended careers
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

-- =====================================================
-- 7. SAMPLE DATA INSERTION (OPTIONAL)
-- =====================================================

-- Insert a sample career for testing (will be replaced by CSV import)
INSERT INTO careers (career_name, career_skills, required_interest, career_description) 
VALUES (
    'Software Engineer',
    'Programming, Problem Solving, Teamwork',
    'Technology, Innovation, Problem Solving',
    'Design, develop, and maintain software applications and systems.'
) ON CONFLICT (career_name) DO NOTHING;

-- =====================================================
-- SCHEMA CREATION COMPLETE
-- =====================================================
-- 
-- Next steps:
-- 1. Execute this SQL in Supabase SQL Editor
-- 2. Import career data from data/career.csv
-- 3. Update backend models to use new schema
-- 4. Test all triggers and views
-- =====================================================
