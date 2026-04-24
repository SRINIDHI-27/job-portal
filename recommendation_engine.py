import pandas as pd
import numpy as np
import re
import nltk

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Download stopwords (only first time)
nltk.download('stopwords', quiet=True)
from nltk.corpus import stopwords

STOP_WORDS = set(stopwords.words('english'))

SKILLS_DB = [
    # Programming
    "python", "java", "c++", "c", "javascript", "typescript",
    
    # Web
    "html", "css", "react", "angular", "nodejs", "express",
    
    # Backend
    "django", "flask", "spring", "fastapi",
    
    # Data / AI
    "machine learning", "deep learning", "nlp",
    "pandas", "numpy", "scikit-learn",
    "tensorflow", "keras", "pytorch",
    
    # Database
    "sql", "mysql", "postgresql", "mongodb",
    
    # Cloud / DevOps
    "aws", "azure", "gcp", "docker", "kubernetes",
    
    # Tools
    "git", "linux", "excel", "power bi",
    
    # Others
    "rest api", "api", "microservices"
]
# ---------------- TEXT CLEANING ----------------
def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    words = text.split()
    words = [w for w in words if w not in STOP_WORDS]
    return " ".join(words)


# ---------------- SAFE TEXT PREPARATION ----------------
def prepare_text(df):
    # Ensure required columns exist
    required_cols = ['title', 'description']
    for col in required_cols:
        if col not in df.columns:
            df[col] = ""

    # Fill null values
    df['title'] = df['title'].fillna('')
    df['description'] = df['description'].fillna('')

    # Create combined text
    df['text'] = df['title'] + " " + df['description']

    # Clean text
    df['text'] = df['text'].apply(clean_text)

    # Remove empty rows
    df = df[df['text'].str.strip() != ""]

    # Final fallback (avoid empty vocabulary crash)
    if df.empty:
        df = pd.DataFrame([{
            "title": "Fallback Job",
            "company": "Demo",
            "location": "Remote",
            "description": "python developer machine learning",
            "skills": "python machine learning",
            "text": "python developer machine learning"
        }])

    return df


# ---------------- VECTORIZE ----------------
def init_model(df):

    df = prepare_text(df)

    vectorizer = TfidfVectorizer(max_features=3000)
    tfidf = vectorizer.fit_transform(df['text'])

    return vectorizer, tfidf, df


# ---------------- SKILL GAP ----------------
def extract_skills(text):

    if isinstance(text, list):
        text = " ".join(text)

    text = str(text).lower()

    found_skills = []

    for skill in SKILLS_DB:
        if skill in text:
            found_skills.append(skill)

    # 🔥 fallback if nothing found
    if not found_skills:
        words = text.split()
        found_skills = words[:5]  # take first few keywords

    return found_skills
def compute_skill_gap(user_skills, job_description):

    # Extract structured skills
    job_skills = extract_skills(job_description)

    user_set = set(re.split(r'[,\s]+', user_skills.lower()))

    # Only compare real skills
    gap = [skill for skill in job_skills if skill not in user_set]

    return gap


# ---------------- RECOMMENDATION ----------------
def recommend_jobs(query, location, df, vectorizer, tfidf, top_n=100):

    # Safety check
    if not query or not str(query).strip():
        return []

    query_clean = clean_text(query)

    query_vec = vectorizer.transform([query_clean])
    cosine_scores = cosine_similarity(query_vec, tfidf).flatten()

    results = []

    for i, row in df.iterrows():

        job_description = str(row.get('description', ""))
        job_skills_list = extract_skills(job_description)
        user_skills = query

        # Skill match score
        job_skill_set = set(job_skills_list)
        user_skill_set = set(re.split(r'[,\s]+', user_skills.lower()))

        if len(job_skill_set) > 0:
            skill_match = len(user_skill_set & job_skill_set) / len(job_skill_set)
        else:
            skill_match = 0

        # Location score
        loc_score = 0
        if location and isinstance(row.get('location'), str):
            if location.lower() in row.get('location').lower():
                loc_score = 1

        # Final score
        final_score = (
            0.6 * cosine_scores[i] +
            0.2 * skill_match +
            0.2 * loc_score
        )

        results.append({
            "title": row.get('title', ''),
            "company": row.get('company', ''),
            "location": row.get('location', ''),
            "score": round(final_score * 100, 2),
            "skill_gap": compute_skill_gap(user_skills, job_skills_list),
            "apply_link": row.get("apply_link", "#")
        })

    # Sort results
    results = sorted(results, key=lambda x: x['score'], reverse=True)

    return results