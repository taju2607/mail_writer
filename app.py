from flask import Flask, request, jsonify
from flask_cors import CORS
import google.generativeai as genai
import logging
import os

app = Flask(__name__)
CORS(app)

@app.route('/')
def health_check():
    return jsonify({
        'status': 'healthy',
        'message': 'Flask API is running'
    })

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Prompt templates
TEMPLATES = {
    "Formal": """Create a formal job application {type} for the {role} position at {company}. 
Use the following EXACT information without any placeholders:

Job Description:
{job_description}

Use these EXACT contact details (DO NOT use placeholders):
Full Name: {name}
Email: {email}
Phone: {phone}
Experience: {experience}
Skills: {skills}
Portfolio: {portfolio}
GitHub: {github}
Found via: {source}

Important instructions:
1. Use "Dear Hiring Manager" as the greeting
2. Do not use ANY placeholders like [Name] or [Phone]
3. Use the exact contact details provided above
4. Include ALL contact information in the signature
5. Format the signature with name, email, and phone on separate lines
6. If portfolio/github links are provided, include them in signature""",

    "Friendly": """Write a friendly and conversational job application {type} for the {role} position at {company}.

About the job:
{job_description}

About me:
- Name: {name}
- Email: {email}
- Phone: {phone}
- Experience: {experience}
- Skills: {skills}
- Portfolio: {portfolio}
- GitHub: {github}
- Found via: {source}

Create a warm and engaging {type} while including all my contact information and relevant links. 
Use "Dear Hiring Manager" in the greeting, without placeholders. 
Do not leave any placeholders for details — all information must be filled in during generation. 
Do not leave empty space for later edits. 
Ensure the closing "Sincerely" section includes my full name, email, and phone number explicitly in the final output.""",

    "Professional": """Compose a professional job application {type} for the {role} position at {company}.

Position Details:
{job_description}

Candidate Profile:
- Name: {name}
- Email: {email}
- Contact: {phone}
- Experience: {experience}
- Technical Skills: {skills}
- Portfolio: {portfolio}
- GitHub: {github}
- Application Source: {source}

Create a compelling {type} that emphasizes my qualifications and enthusiasm for the role. 
Use "Dear Hiring Manager" in the greeting, without placeholders. 
Do not leave any placeholders for details — all information must be filled in during generation. 
Do not leave empty space for later edits. 
Ensure the closing "Sincerely" section includes my full name, email, and phone number explicitly in the final output."""
}


def format_skills(skills):
    """Format skills list into readable string"""
    return ", ".join([f"{skill['name']} ({skill['years']} years)" for skill in skills])

@app.route('/generate', methods=['POST'])
def generate():
    try:
        data = request.json
        
        # Validate all required fields
        required_fields = ['api_key', 'type', 'name', 'jobDescription', 'email', 
                         'contactNumber', 'companyName', 'roleApplying', 'jobSource']
        missing_fields = [field for field in required_fields if not data.get(field)]
        
        if missing_fields:
            return jsonify({
                'error': f'Missing required fields: {", ".join(missing_fields)}'
            }), 400
        
        # Log request (excluding API key)
        logger.info(f"Received request - Type: {data['type']}, Role: {data['roleApplying']}, Company: {data['companyName']}")
        
        # Configure Gemini
        genai.configure(api_key=data['api_key'])
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        # Select template
        tone = data.get('tone', 'Professional')
        template = TEMPLATES[tone]
        
        # Format links (use actual values or empty strings)
        portfolio = data.get('portfolioLink', '')
        github = data.get('githubLink', '')
        
        # Prepare prompt with all available data
        prompt = template.format(
            type=data['type'],
            role=data['roleApplying'],
            company=data['companyName'],
            job_description=data['jobDescription'],
            name=data['name'],
            email=data['email'],
            phone=data['contactNumber'],
            experience=data['experience'],
            skills=format_skills(data['skills']),
            portfolio=portfolio,
            github=github,
            source=data['jobSource']
        )
        
        # Generate content
        response = model.generate_content(prompt)
        
        return jsonify({
            'generatedText': response.text
        })
        
    except Exception as e:
        logger.error(f"Error generating content: {str(e)}")
        return jsonify({
            'error': 'Failed to generate content. Please check your API key and try again.'
        }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))