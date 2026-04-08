import os
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
from pdfminer.high_level import extract_text
import docx2txt

app = Flask(__name__)
CORS(app)

# Enterprise skill database - Expand this as needed!
SKILLS_DB = [
    "react", "react.js", "node", "node.js", "mongodb", "python", "flask", 
    "java", "c++", "machine learning", "aws", "docker", "express", "express.js",
    "javascript", "sql", "frontend", "backend", "full-stack", "full stack",
    "html", "css", "api", "rest api", "bootstrap", "linux"
]

# Standard resume section headers to know when to start/stop reading
RESUME_HEADERS = [
    "experience", "education", "projects", "skills", "interests", 
    "languages", "declaration", "career objective", "courses", 
    "certificates", "certifications", "achievements", "summary"
]

def custom_resume_parser(file_path):
    """Modern, zero-dependency resume parsing engine for PDF and DOCX"""
    
    # 1. Check the file extension and extract text accordingly
    if file_path.lower().endswith('.pdf'):
        text = extract_text(file_path)
    elif file_path.lower().endswith('.docx'):
        text = docx2txt.process(file_path)
    else:
        raise ValueError("Unsupported file format. Please upload a .pdf or .docx file.")
        
    text_lower = text.lower()
    
    # 2. Extract Email
    email_match = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
    email = email_match.group(0) if email_match else None
    
    # 3. Extract Phone (Supports global formats, +91, and spaces)
    phone_match = re.search(r'(?:\+?\d{1,3}[\s.-]?)?\(?\d{1,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}', text)
    phone = phone_match.group(0) if phone_match else None
    
    # 4. Extract Skills
    found_skills = [skill for skill in SKILLS_DB if skill.lower() in text_lower]
    
    # 5. Cleanup Lines for Name & Sections
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # 6. Extract Name (Structural Heuristic)
    name = None
    if lines:
        name_parts = [lines[0]]
        if len(lines) > 1 and len(lines[1].split()) <= 2 and not any(char.isdigit() or char in '@:,' for char in lines[1]):
            name_parts.append(lines[1])
        name = " ".join(name_parts)
        name = re.sub(r'[^a-zA-Z\s]', '', name).strip()

    # 7. Extract Certifications (Section Boundary Heuristic)
    certifications = []
    capture_certs = False
    
    for line in lines:
        line_clean = line.lower().strip()
        
        is_header = any(line_clean == header or line_clean.startswith(header + ":") for header in RESUME_HEADERS)
        
        if is_header:
            if line_clean in ["certificates", "certifications"]:
                capture_certs = True
                continue 
            else:
                capture_certs = False 
                
        if capture_certs:
            clean_cert = re.sub(r'^[-•*]\s*', '', line).strip()
            if clean_cert:
                certifications.append(clean_cert)
            
    return {
        "name": name,
        "email": email,
        "mobile_number": phone,
        "skills": list(set(found_skills)),
        "certifications": certifications 
    }

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({"status": "active", "service": "IntelliView ML Engine"}), 200

@app.route('/api/extract-resume', methods=['POST'])
def extract_resume():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded. Key must be 'file'."}), 400
        
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
        
    temp_path = f"./temp_{file.filename}"
    file.save(temp_path)
    
    try:
        data = custom_resume_parser(temp_path)
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
            
        return jsonify({
            "message": "Resume parsed successfully",
            "data": data
        }), 200
        
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(port=5000, debug=True)