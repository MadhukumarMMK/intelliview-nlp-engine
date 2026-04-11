import os
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
from pdfminer.high_level import extract_text
import docx2txt

app = Flask(__name__)
CORS(app)

# Comprehensive skill database — covers all major tech domains
SKILLS_DB = [
    # Frontend
    "html", "html5", "css", "css3", "sass", "scss", "less", "tailwind", "tailwind css",
    "bootstrap", "material ui", "chakra ui", "ant design",
    "javascript", "typescript", "jquery", "react", "react.js", "reactjs",
    "next.js", "nextjs", "angular", "angularjs", "vue", "vue.js", "vuejs",
    "svelte", "gatsby", "webpack", "vite", "babel",

    # Backend
    "node", "node.js", "nodejs", "express", "express.js", "expressjs",
    "python", "flask", "django", "fastapi",
    "java", "spring", "spring boot", "springboot", "hibernate",
    "c#", ".net", "asp.net", "asp.net core",
    "php", "laravel", "ruby", "ruby on rails", "rails",
    "go", "golang", "rust", "kotlin", "scala",

    # Mobile
    "react native", "flutter", "dart", "swift", "swiftui",
    "android", "ios", "kotlin", "objective-c", "xamarin",

    # Databases
    "sql", "mysql", "postgresql", "postgres", "sqlite",
    "mongodb", "mongoose", "firebase", "firestore",
    "redis", "cassandra", "dynamodb", "couchdb",
    "oracle", "ms sql", "sql server", "mariadb",
    "neo4j", "graphql", "prisma", "sequelize",

    # Cloud & DevOps
    "aws", "amazon web services", "azure", "microsoft azure",
    "gcp", "google cloud", "heroku", "vercel", "netlify", "render",
    "docker", "kubernetes", "k8s", "jenkins", "ci/cd",
    "terraform", "ansible", "nginx", "apache",
    "linux", "ubuntu", "centos", "bash", "shell scripting",
    "git", "github", "gitlab", "bitbucket",

    # Data Science & AI/ML
    "machine learning", "deep learning", "artificial intelligence", "ai", "ml",
    "tensorflow", "pytorch", "keras", "scikit-learn", "sklearn",
    "pandas", "numpy", "scipy", "matplotlib", "seaborn",
    "nlp", "natural language processing", "computer vision", "opencv",
    "data science", "data analysis", "data engineering", "data visualization",
    "power bi", "tableau", "excel", "r programming", "r language",
    "jupyter", "colab", "hugging face", "langchain", "llm",

    # Testing
    "jest", "mocha", "chai", "cypress", "selenium",
    "junit", "pytest", "unittest", "postman", "swagger",

    # Tools & Others
    "rest api", "restful", "api", "microservices", "websocket", "socket.io",
    "agile", "scrum", "jira", "trello", "figma", "adobe xd",
    "blockchain", "solidity", "web3", "ethereum",
    "iot", "internet of things", "embedded systems", "arduino", "raspberry pi",
    "c", "c++", "cpp", "data structures", "algorithms", "dsa",
    "oops", "oop", "object oriented programming",
    "full stack", "full-stack", "fullstack", "frontend", "backend", "mern", "mean",
]

# Resume section headers for boundary detection
SECTION_HEADERS = [
    "experience", "work experience", "professional experience", "employment",
    "education", "academic", "qualifications",
    "projects", "personal projects", "academic projects",
    "skills", "technical skills", "core skills", "key skills", "competencies",
    "interests", "hobbies",
    "languages", "programming languages",
    "declaration",
    "career objective", "objective", "summary", "professional summary", "about me",
    "courses", "coursework", "training",
    "certificates", "certifications", "awards", "achievements", "honors",
    "publications", "research",
    "references", "extracurricular", "activities", "volunteer",
    "internship", "internships",
]


def parse_resume(file_path):
    """
    Production-grade resume parser.
    Extracts: name, email, phone, skills, certifications, links, education, experience sections.
    Supports PDF and DOCX.
    """

    # --- 1. Extract raw text ---
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.pdf':
        text = extract_text(file_path)
    elif ext in ['.docx', '.doc']:
        text = docx2txt.process(file_path)
    else:
        raise ValueError("Unsupported format. Upload .pdf or .docx")

    if not text or len(text.strip()) < 20:
        raise ValueError("Could not extract meaningful text from the file.")

    text_lower = text.lower()
    lines = [line.strip() for line in text.split('\n') if line.strip()]

    # --- 2. Extract Name (first non-empty, non-email, non-phone line) ---
    name = None
    for line in lines[:5]:
        line_clean = line.strip()
        if not line_clean:
            continue
        # Skip if it looks like email, phone, URL, or a section header
        if re.search(r'[@\d:,/]', line_clean):
            continue
        if any(line_clean.lower().startswith(h) for h in SECTION_HEADERS):
            continue
        if len(line_clean.split()) > 5:
            continue
        name = re.sub(r'[^a-zA-Z\s.]', '', line_clean).strip()
        if name and len(name) > 1:
            break

    # --- 3. Extract Email ---
    email_match = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
    email = email_match.group(0) if email_match else None

    # --- 4. Extract Phone (global formats) ---
    phone_patterns = [
        r'(?:\+91[\s.-]?)?[6-9]\d{4}[\s.-]?\d{5}',  # Indian
        r'(?:\+?\d{1,3}[\s.-]?)?\(?\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}',  # International
    ]
    phone = None
    for pattern in phone_patterns:
        match = re.search(pattern, text)
        if match:
            phone = re.sub(r'[^\d+]', '', match.group(0))
            break

    # --- 5. Extract Skills (fuzzy match against database) ---
    found_skills = set()
    for skill in SKILLS_DB:
        # Word boundary matching for short skills to avoid false positives
        if len(skill) <= 3:
            if re.search(r'\b' + re.escape(skill) + r'\b', text_lower):
                found_skills.add(skill.title() if len(skill) > 2 else skill.upper())
        else:
            if skill in text_lower:
                # Normalize display name
                display = skill.replace('.js', '.js').replace('js', 'JS') if skill.endswith('.js') else skill.title()
                found_skills.add(display)

    # --- 6. Extract LinkedIn & GitHub URLs ---
    linkedin = None
    github = None
    url_matches = re.findall(r'https?://[^\s,)]+', text)
    for url in url_matches:
        url_lower = url.lower()
        if 'linkedin.com' in url_lower and not linkedin:
            linkedin = url.rstrip('.')
        if 'github.com' in url_lower and not github:
            github = url.rstrip('.')

    # --- 7. Extract Sections (education, experience, certifications) ---
    sections = {}
    current_section = None

    for line in lines:
        line_lower = line.lower().strip()

        # Check if this line is a section header
        matched_header = None
        for header in SECTION_HEADERS:
            if line_lower == header or line_lower.startswith(header + ":") or line_lower.startswith(header + " "):
                matched_header = header
                break

        if matched_header:
            # Normalize similar headers
            if matched_header in ["certificates", "certifications", "awards", "achievements"]:
                current_section = "certifications"
            elif matched_header in ["experience", "work experience", "professional experience", "employment"]:
                current_section = "experience"
            elif matched_header in ["education", "academic", "qualifications"]:
                current_section = "education"
            elif matched_header in ["projects", "personal projects", "academic projects"]:
                current_section = "projects"
            elif matched_header in ["skills", "technical skills", "core skills", "key skills", "competencies"]:
                current_section = "skills_section"
            elif matched_header in ["internship", "internships"]:
                current_section = "internships"
            else:
                current_section = matched_header

            if current_section not in sections:
                sections[current_section] = []
            continue

        if current_section:
            clean_line = re.sub(r'^[-•*▪▸►◦➤➢→]\s*', '', line).strip()
            if clean_line:
                sections.setdefault(current_section, []).append(clean_line)

    # --- 8. Build certifications list ---
    certifications = sections.get("certifications", [])

    # --- 9. Determine job role heuristic ---
    role_keywords = {
        "Full Stack Developer": ["full stack", "fullstack", "full-stack", "mern", "mean"],
        "Frontend Developer": ["frontend", "front end", "front-end", "react developer", "ui developer"],
        "Backend Developer": ["backend", "back end", "back-end", "server side"],
        "Data Scientist": ["data science", "data scientist", "machine learning engineer"],
        "DevOps Engineer": ["devops", "dev ops", "site reliability", "sre"],
        "Mobile Developer": ["android developer", "ios developer", "mobile developer", "flutter developer"],
        "ML Engineer": ["machine learning", "deep learning", "ai engineer"],
        "Cloud Engineer": ["cloud engineer", "aws engineer", "azure engineer"],
        "Software Engineer": ["software engineer", "software developer", "sde"],
    }

    job_role = "Software Developer"  # default
    for role, keywords in role_keywords.items():
        if any(kw in text_lower for kw in keywords):
            job_role = role
            break

    # --- 10. Determine sector ---
    sector_keywords = {
        "Information Technology": ["software", "developer", "engineer", "programming", "coding", "tech"],
        "Data & Analytics": ["data science", "analytics", "machine learning", "ai"],
        "Finance": ["finance", "banking", "fintech", "accounting"],
        "Healthcare": ["healthcare", "medical", "pharma", "biotech"],
        "Education": ["teaching", "education", "academic", "professor"],
    }

    sector = "Information Technology"  # default
    for sec, keywords in sector_keywords.items():
        if any(kw in text_lower for kw in keywords):
            sector = sec
            break

    return {
        "name": name,
        "email": email,
        "mobile_number": phone,
        "skills": sorted(list(found_skills)),
        "certifications": certifications,
        "job_role": job_role,
        "sector": sector,
        "linkedin": linkedin,
        "github": github,
        "education": sections.get("education", []),
        "experience": sections.get("experience", []),
        "projects": sections.get("projects", []),
    }


# ============ FLASK ROUTES ============

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({
        "status": "active",
        "service": "IntelliView Resume Parser",
        "version": "2.0",
        "supported_formats": [".pdf", ".docx"]
    }), 200


@app.route('/api/extract-resume', methods=['POST'])
def extract_resume():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded. Key must be 'file'."}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    # Validate extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ['.pdf', '.docx', '.doc']:
        return jsonify({"error": f"Unsupported format: {ext}. Use .pdf or .docx"}), 400

    temp_path = f"./temp_{file.filename}"
    file.save(temp_path)

    try:
        data = parse_resume(temp_path)

        return jsonify({
            "message": "Resume parsed successfully",
            "data": data
        }), 200

    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        return jsonify({"error": f"Parsing failed: {str(e)}"}), 500
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
