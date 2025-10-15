# Student Career Recommendation System

A comprehensive web application that provides personalized career recommendations to students based on their skills, interests, and academic performance using advanced machine learning algorithms.

## 🚀 Features

- **AI-Powered Recommendations**: Uses BERT-based sentence embeddings (all-MiniLM-L6-v2) and cosine similarity to match students with suitable career paths
- **Comprehensive Student Management**: Add, view, and manage student profiles with detailed information
- **Real-time Recommendations**: Generate instant career recommendations with similarity scores
- **Modern Web Interface**: Beautiful, responsive UI built with Bootstrap 5
- **RESTful API**: Complete API endpoints for all operations
- **Database Integration**: SQLite database with proper schema and relationships
- **Input Validation**: Comprehensive validation and security measures
- **Logging System**: Detailed logging for all operations and recommendations
- **Career Database**: Pre-loaded with 15+ career paths and their requirements

## 🛠️ Technology Stack

- **Backend**: Python, Flask
- **Machine Learning**: sentence-transformers (BERT), transformers, torch, scikit-learn, pandas, numpy
- **Database**: Supabase (PostgreSQL) with SQLite fallback
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5
- **Text Processing**: BERT Sentence Embeddings, Cosine Similarity
- **Cloud**: Supabase for database hosting and real-time features

## 📋 Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

## 🚀 Quick Start

### 1. Clone or Download the Project

```bash
# If using git
git clone <repository-url>
cd "DBMS AI CARRER"

# Or simply download and extract the project files
```

### 2. Set Up Supabase (Optional but Recommended)

1. **Create a Supabase account** at [supabase.com](https://supabase.com)
2. **Create a new project** in your Supabase dashboard
3. **Copy your project URL and API key** from Settings > API
4. **Create a `.env` file** in the project root:
   ```bash
   cp .env.example .env
   ```
5. **Edit `.env`** and add your Supabase credentials:
   ```
   SUPABASE_URL=https://your-project-id.supabase.co
   SUPABASE_KEY=your-anon-key-here
   ```
6. **Create the database tables** by running the SQL from the logs or using the Supabase dashboard

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Application

```bash
python main.py
```

### 5. Access the Application

Open your web browser and navigate to:
```
http://localhost:5001
```

## 📁 Project Structure

```
DBMS AI CARRER/
├── main.py                 # Flask application entry point
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── database/
│   ├── db.py              # Database connection and operations
│   └── career_recommendations.db  # SQLite database (created automatically)
├── ml_model/
│   ├── vectorizer.py      # TF-IDF vectorization and text processing
│   ├── recommender.py     # Main recommendation engine
│   └── vectorizer.pkl     # Trained vectorizer (created automatically)
├── routes/
│   └── student_routes.py  # Flask API routes
├── templates/
│   ├── base.html          # Base template
│   ├── index.html         # Home page
│   ├── add_student.html   # Add student form
│   ├── view_recommendations.html  # View recommendations
│   ├── students.html      # All students page
│   ├── 404.html           # Error page
│   └── 500.html           # Server error page
├── static/                # Static files (CSS, JS, images)
└── logs/
    └── app.log            # Application logs
```

## 🎯 How It Works

### 1. Student Profile Creation
- Students provide their skills, interests, and academic scores
- Data is validated and stored in the SQLite database
- Skills and interests are preprocessed for machine learning

### 2. Career Matching Algorithm
- **BERT Sentence Embeddings**: Generates dense embeddings for student skills/interests and career requirements using `all-MiniLM-L6-v2`
- **Cosine Similarity**: Calculates similarity between student profile and career requirements
- **DB-backed Careers**: Careers are stored in `careers` table with BLOB embeddings
- **Academic Score Boost**: Applies a small boost based on academic performance
- **Ranking**: Returns top N recommendations sorted by similarity score

### 3. Recommendation Generation
- System compares student profile against 15+ predefined career paths
- Each career has associated required skills and interests
- Similarity scores range from 0 to 1 (0% to 100%)
- Recommendations are cached in the database for quick retrieval

## 🔧 API Endpoints

### Student Management
- `POST /api/add_student` - Add a new student
- `GET /api/students` - Get all students (with pagination)
- `GET /api/student/<id>` - Get specific student details

### Recommendations
- `GET /api/recommend/<student_id>` - Get career recommendations
- `GET /api/recommend/<student_id>?force_refresh=true` - Force refresh recommendations
- `POST /api/get_recommendations` - Get recommendations by passing `skills`, `interests`, optional `academic_score`, and `top_n` in JSON body

### Career Information
- `GET /api/careers` - Get all available careers
- `GET /api/career/<career_name>` - Get specific career details

### System Information
- `GET /api/stats` - Get system statistics

## 📊 Database Schema

### Students Table
```sql
CREATE TABLE students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    academic_score REAL NOT NULL CHECK (academic_score >= 0 AND academic_score <= 100),
    skills TEXT NOT NULL,
    interests TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Recommendations Table
```sql
CREATE TABLE recommendations (
    rec_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    recommended_career TEXT NOT NULL,
    similarity_score REAL NOT NULL CHECK (similarity_score >= 0 AND similarity_score <= 1),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students (student_id) ON DELETE CASCADE
);
```

### Careers Table
```sql
CREATE TABLE careers (
    career_id INTEGER PRIMARY KEY AUTOINCREMENT,
    career_name TEXT NOT NULL UNIQUE,
    required_skills TEXT NOT NULL,
    required_interests TEXT NOT NULL,
    career_description TEXT,
    embedding_vector BLOB
);
```

## 📥 Ingesting Careers

1. Place your CSV at `data/careers.csv` with columns: `career_name, required_skills, required_interests, career_description`.
2. Run:
```bash
python3 scripts/ingest_careers.py
```
This loads the CSV, generates BERT embeddings, and upserts rows into `careers`.

## 🎨 User Interface

### Home Page
- Welcome message and system overview
- Quick action buttons
- System statistics
- Technology stack information

### Add Student
- Comprehensive form with validation
- Real-time input validation
- Sample data helper
- Success/error feedback

### View Recommendations
- Student selection dropdown
- Detailed student information display
- Career recommendations with similarity scores
- Career details modal
- Refresh functionality

### All Students
- Searchable and filterable student list
- Pagination support
- Academic score filtering
- Quick actions for each student
- Statistics dashboard

## 🔒 Security Features

- **Input Sanitization**: All user inputs are sanitized to prevent injection attacks
- **Email Validation**: Proper email format validation
- **Data Validation**: Comprehensive validation for all fields
- **SQL Injection Prevention**: Parameterized queries
- **Error Handling**: Graceful error handling with user-friendly messages

## 📝 Logging

The system maintains detailed logs in `logs/app.log` including:
- Student registration events
- Recommendation generation requests
- API access with timestamps
- Error messages and debugging information
- System statistics and performance metrics

## 🧪 Testing the System

### 1. Add Sample Students
Use the "Fill Sample Data" button on the Add Student page or manually enter:
- **Name**: John Doe
- **Email**: john.doe@example.com
- **Academic Score**: 85.5
- **Skills**: Python, Machine Learning, Data Analysis, SQL, Statistics
- **Interests**: Technology, Research, Artificial Intelligence, Data Science

### 2. Generate Recommendations
- Navigate to "View Recommendations"
- Select the student from the dropdown
- Click "Get Recommendations"
- View the ranked career suggestions with similarity scores

### 3. Explore Career Details
- Click "View Details" on any recommendation
- See required skills and interests for each career
- Understand what makes a good match

## 🚀 Deployment

### Local Development
```bash
python main.py
```

### Production Deployment
For production deployment, consider:
- Using a production WSGI server (Gunicorn, uWSGI)
- Setting up a reverse proxy (Nginx)
- Using a production database (PostgreSQL, MySQL)
- Implementing proper environment variables for configuration
- Setting up SSL/HTTPS

## 🔧 Configuration

### Environment Variables
You can customize the application by setting these environment variables:
- `FLASK_ENV`: Set to 'production' for production deployment
- `DATABASE_PATH`: Custom database file path
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

### Customization
- **Career Database**: Modify `create_career_dataset()` in `ml_model/vectorizer.py`
- **Similarity Threshold**: Adjust minimum similarity score in `ml_model/recommender.py`
- **UI Styling**: Customize Bootstrap classes in templates
- **API Responses**: Modify response formats in `routes/student_routes.py`

## 🐛 Troubleshooting

### Common Issues

1. **Port Already in Use**
   ```bash
   # Kill process using port 5000
   lsof -ti:5000 | xargs kill -9
   ```

2. **Database Permission Errors**
   ```bash
   # Ensure write permissions in project directory
   chmod 755 database/
   ```

3. **Missing Dependencies**
   ```bash
   # Reinstall requirements
   pip install -r requirements.txt --force-reinstall
   ```

4. **Vectorizer Not Found**
   - The system will automatically create a new vectorizer on first run
   - Delete `ml_model/vectorizer.pkl` to force regeneration

## 📈 Performance Considerations

- **Model Loading**: BERT model is loaded once on server start and reused
- **Recommendation Caching**: Generated recommendations are stored in database
- **Database Indexing**: Proper indexes on frequently queried columns
- **Pagination**: Large datasets are paginated for better performance

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is open source and available under the MIT License.

## 🆘 Support

For support and questions:
- Check the troubleshooting section above
- Review the logs in `logs/app.log`
- Ensure all dependencies are properly installed
- Verify Python version compatibility (3.8+)

## 🎉 Acknowledgments

- **scikit-learn**: For TF-IDF vectorization and cosine similarity
- **Flask**: For the web framework
- **Bootstrap**: For the responsive UI components
- **Font Awesome**: For the icons

---

**Happy Career Planning! 🚀**
