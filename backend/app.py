"""
Resume Analyzer Backend - Flask Application
Performs keyword analysis for software developer roles and returns match percentage score.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import re
from collections import Counter
from werkzeug.utils import secure_filename
from pdf_utils import (
    validate_pdf_file,
    extract_text_from_pdf,
    validate_extracted_text,
    PDFProcessingError
)

app = Flask(__name__)
CORS(app)

# Software developer keywords and skills for ATS analysis
SOFTWARE_DEV_KEYWORDS = {
    # Programming Languages
    'python', 'java', 'javascript', 'c++', 'c#', 'ruby', 'go', 'rust', 'typescript', 'php', 'swift', 'kotlin',

    # Web Technologies
    'html', 'css', 'react', 'angular', 'vue', 'node.js', 'express', 'django', 'flask', 'spring', 'asp.net',

    # Databases
    'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'oracle', 'sqlite', 'nosql', 'database',

    # DevOps & Cloud
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins', 'git', 'ci/cd', 'devops', 'cloud',

    # Data Science & ML
    'machine learning', 'deep learning', 'data science', 'pandas', 'numpy', 'tensorflow', 'pytorch', 'scikit-learn',

    # Frameworks & Tools
    'rest api', 'graphql', 'microservices', 'agile', 'scrum', 'jira', 'linux', 'unix',

    # Soft Skills & Education
    'communication', 'teamwork', 'problem-solving', 'leadership', 'bachelor', 'master', 'computer science',
    'engineering', 'degree', 'graduate', 'internship', 'experience', 'project',

    # General Tech Terms
    'software', 'developer', 'engineer', 'programming', 'coding', 'debugging', 'testing', 'documentation',
    'design', 'architecture', 'security', 'performance', 'optimization', 'algorithm', 'data structure'
}

# Additional important terms for scoring
SENIOR_KEYWORDS = {
    'senior', 'lead', 'principal', 'architect', 'manager', 'director', 'head of', 'chief',
    '10+ years', '5+ years', 'extensive experience', 'expert', 'specialist'
}

JUNIOR_KEYWORDS = {
    'junior', 'entry', 'intern', 'fresh graduate', '0-2 years', 'beginner', 'trainee', 'associate'
}


def preprocess_text(text):
    """Preprocess resume text for analysis."""
    # Convert to lowercase
    text = text.lower()
    # Remove special characters but keep spaces
    text = re.sub(r'[^\w\s]', ' ', text)
    # Remove extra whitespace
    text = ' '.join(text.split())
    return text


def extract_keywords(text):
    """Extract keywords from text."""
    words = text.split()
    return set(words)


def find_keyword_phrases(text):
    """Find multi-word phrases that match our keywords."""
    text_lower = text.lower()
    found_phrases = []

    # Check for multi-word phrases (2-3 words)
    for keyword in SOFTWARE_DEV_KEYWORDS:
        if ' ' in keyword and keyword in text_lower:
            found_phrases.append(keyword)

    return found_phrases


def calculate_ats_score(resume_text):
    """
    Calculate ATS (Applicant Tracking System) score based on keyword matching.
    Returns a dictionary with score and details.
    """
    processed_text = preprocess_text(resume_text)
    words = processed_text.split()
    word_count = len(words)

    # Extract keywords found in resume
    found_keywords = []
    for keyword in SOFTWARE_DEV_KEYWORDS:
        if keyword in processed_text:
            found_keywords.append(keyword)

    # Find multi-word phrases
    found_phrases = find_keyword_phrases(resume_text)

    # Calculate base score (percentage of keywords matched)
    total_keywords = len(SOFTWARE_DEV_KEYWORDS)
    matched_count = len(set(found_keywords) | set(found_phrases))
    base_score = (matched_count / total_keywords) * 100

    # Bonus for senior keywords (shows experience level)
    senior_bonus = 0
    for keyword in SENIOR_KEYWORDS:
        if keyword in processed_text:
            senior_bonus += 2

    # Penalty for junior keywords if also has senior
    # (not applying penalty, just adjusting)

    # Calculate keyword density score
    if word_count > 0:
        keyword_density = (matched_count / word_count) * 100
        density_bonus = min(keyword_density * 2, 10)  # Cap at 10 points
    else:
        density_bonus = 0

    # Word count bonus (good resumes have 300-1000 words)
    if 300 <= word_count <= 1000:
        word_count_bonus = 5
    elif word_count > 1000:
        word_count_bonus = 3
    else:
        word_count_bonus = 0

    # Calculate final score (capped at 100)
    final_score = min(base_score + senior_bonus +
                      density_bonus + word_count_bonus, 100)
    final_score = round(final_score, 1)

    # Categorize the resume
    if final_score >= 80:
        category = "Excellent Match"
    elif final_score >= 60:
        category = "Good Match"
    elif final_score >= 40:
        category = "Fair Match"
    else:
        category = "Needs Improvement"

    return {
        'score': final_score,
        'category': category,
        'matched_keywords': len(set(found_keywords) | set(found_phrases)),
        'total_keywords': total_keywords,
        'word_count': word_count,
        # Top 20
        'keywords_found': sorted(list(set(found_keywords) | set(found_phrases)))[:20],
        'missing_important': get_missing_keywords(found_keywords, found_phrases)
    }


def get_missing_keywords(found_keywords, found_phrases):
    """Get important keywords that are missing from the resume."""
    found = set(found_keywords) | set(found_phrases)
    missing = []

    # Priority keywords that are important for software developers
    priority_keywords = [
        'python', 'java', 'javascript', 'sql', 'git', 'aws', 'docker',
        'react', 'node.js', 'agile', 'rest api', 'software', 'developer'
    ]

    for keyword in priority_keywords:
        if keyword not in found:
            missing.append(keyword)

    return missing[:10]  # Return top 10 missing


@app.route('/analyze', methods=['POST'])
def analyze_resume():
    """API endpoint to analyze resume text."""
    try:
        data = request.get_json()

        if not data or 'resume_text' not in data:
            return jsonify({'error': 'No resume text provided'}), 400

        resume_text = data['resume_text']

        if not resume_text or len(resume_text.strip()) < 50:
            return jsonify({'error': 'Resume text is too short (minimum 50 characters)'}), 400

        # Perform analysis
        result = calculate_ats_score(resume_text)

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'service': 'Resume Analyzer API'})


@app.route('/api/upload-resume', methods=['POST'])
def upload_resume():
    """
    API endpoint to upload and extract text from PDF resumes.
    Accepts multipart/form-data with a 'file' field containing a PDF.
    Returns extracted text as JSON.
    """
    try:
        # Check if file is present in request
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No file provided',
                'message': 'Please upload a PDF file'
            }), 400

        file = request.files['file']

        # Validate the PDF file
        is_valid, error_message = validate_pdf_file(file)
        if not is_valid:
            return jsonify({
                'success': False,
                'error': error_message,
                'message': 'File validation failed'
            }), 400

        # Extract text from PDF
        try:
            extracted_text = extract_text_from_pdf(file)
        except PDFProcessingError as e:
            return jsonify({
                'success': False,
                'error': str(e),
                'message': 'Failed to extract text from PDF'
            }), 400

        # Validate extracted text
        is_valid_text, text_error = validate_extracted_text(extracted_text)
        if not is_valid_text:
            return jsonify({
                'success': False,
                'error': text_error,
                'message': 'Extracted text validation failed'
            }), 400

        # Return success response with extracted text
        return jsonify({
            'success': True,
            'extracted_text': extracted_text,
            'message': 'Text extracted successfully',
            'text_length': len(extracted_text)
        }), 200

    except Exception as e:
        # Log the error for debugging
        print(f"Error in upload_resume: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': 'An error occurred while processing the PDF'
        }), 500


if __name__ == '__main__':
    print("Starting Resume Analyzer Backend...")
    print(f"Loaded {len(SOFTWARE_DEV_KEYWORDS)} keywords for analysis")
    app.run(debug=True, port=5000)
