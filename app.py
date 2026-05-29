import os
import io
import uuid
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from PIL import Image
from pdf2image import convert_from_bytes
from google import genai

# ReportLab components for building PDF summaries
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-healthcare-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///healthcare.db'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB maximum file upload limit

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

client = genai.Client()
PDF_STORAGE = {}

# ==========================================================================
# 📊 DATABASE MODELS (LOCAL SQLITE CONFIGURATION)
# ==========================================================================
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(250), nullable=False)
    histories = db.relationship('ClinicalHistory', backref='owner', lazy=True)

class ClinicalHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(ZoneInfo('Asia/Kolkata')))
    prompt = db.Column(db.Text, nullable=False)
    response = db.Column(db.Text, nullable=False)
    history_type = db.Column(db.String(50), default='chat')  
    filename = db.Column(db.String(250), nullable=True)      

# Native table builder execution loop
with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ==========================================================================
# ⚙️ Python text Engine (CLEAN PYTHON ONLY - NO JAVASCRIPT CORRUPTION)
# ==========================================================================
def format_clinical_text(text):
    lines = text.split('\n')
    html_lines = []
    in_list = False
    
    for line in lines:
        line = line.strip()
        if not line: continue
            
        if line.startswith('#'):
            if in_list:
                html_lines.append('</ul>')
                in_list = False
            cleaned_heading = line.lstrip('# ').strip()
            html_lines.append(f'<h3>{cleaned_heading}</h3>')
            
        elif line.startswith('*') or line.startswith('-') or line.startswith('•'):
            if not in_list:
                html_lines.append('<ul style="margin-left: 20px; margin-bottom: 12px;">')
                in_list = True
            cleaned_item = line.lstrip('*-• ').strip()
            cleaned_item = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', cleaned_item)
            html_lines.append(f'<li style="margin-bottom: 6px;">{cleaned_item}</li>')
            
        else:
            if in_list:
                html_lines.append('</ul>')
                in_list = False
            cleaned_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line)
            html_lines.append(f'<p style="margin-bottom: 12px;">{cleaned_text}</p>')
            
    if in_list:
        html_lines.append('</ul>')
        
    return "".join(html_lines)

# ==========================================================================
# 📥 EXPORT OPERATIONS (PDF STRUCTURAL DRAW GENERATOR)
# ==========================================================================
def safe_generate_pdf(markdown_text):
    pdf_buffer = io.BytesIO()
    doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    story, styles = [], getSampleStyleSheet()
    
    title_style = ParagraphStyle('MainHeader', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=20, textColor=HexColor('#0a1118'), spaceAfter=4)
    section_style = ParagraphStyle('SectionHeader', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=13, textColor=HexColor('#0284c7'), spaceBefore=16, spaceAfter=8)
    body_style = ParagraphStyle('ClinicalBody', parent=styles['BodyText'], fontName='Helvetica', fontSize=10.5, textColor=HexColor('#1e293b'), spaceAfter=6)
    
    story.append(Paragraph("Clinical Synthesis Report", title_style))
    
    for line in markdown_text.split('\n'):
        cleaned = line.strip().replace('**', '').replace('*', '')
        if not cleaned: continue
        if line.startswith('##'):
            story.append(Paragraph(cleaned.replace('##', '').strip(), section_style))
        else:
            story.append(Paragraph(cleaned, body_style))
            
    doc.build(story)
    pdf_buffer.seek(0)
    return pdf_buffer.getvalue()

# ==========================================================================
# 🔐 SECURE ENDPOINT ROUTES (AUTH GATEWAY PATHWAYS)
# ==========================================================================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if User.query.filter_by(username=username).first():
            flash('This username is already registered.')
            return redirect(url_for('register'))
        new_user = User(username=username, password=generate_password_hash(password, method='pbkdf2:sha256'))
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        flash('Invalid username or password. Please try again.')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.pop('document_context', None) 
    session.pop('chat_history', None)
    return redirect(url_for('login'))

# ==========================================================================
# 💻 MAIN CORE APPLICATION WORKSPACE ENDPOINTS
# ==========================================================================
@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
@login_required
def process_document():
    if 'files[]' not in request.files: return jsonify({'error': 'No files provided for processing.'}), 400
    uploaded_files = request.files.getlist('files[]')
    
    pages_to_process = []
    try:
        if not os.environ.get("GEMINI_API_KEY"):
            return jsonify({'error': 'The server environment variable GEMINI_API_KEY is missing or empty.'}), 500

        for file in uploaded_files:
            file_bytes = file.read()
            if file.filename.lower().endswith('.pdf'):
                pages_to_process.extend(convert_from_bytes(file_bytes))
            else:
                pages_to_process.append(Image.open(io.BytesIO(file_bytes)))

        prompt = """
        Analyze this clinical document data completely. Organize your analysis under these exact headings:
        ## 👤 Patient Profile
        ## 🔍 Objective Medical Findings
        ## 📋 Suggested Management Plan
        
        Formatting Rules:
        - Use simple bullet points (using *) for all distinct items.
        - Bold critical words, drugs, or metrics using **word**.
        - Keep lines direct, concise, and easy to scan. No blocky paragraphs.
        """
        response = client.models.generate_content(model='gemini-2.5-flash', contents=[prompt] + pages_to_process)
        
        if not response.text:
            return jsonify({'error': 'The model returned an empty string output.'}), 500

        session['document_context'] = response.text
        session.modified = True
        
        pdf_bytes = safe_generate_pdf(response.text)
        report_id = str(uuid.uuid4())
        PDF_STORAGE[report_id] = pdf_bytes
        
        filenames_str = ", ".join([f.filename for f in uploaded_files])
        doc_entry = ClinicalHistory(
            user_id=current_user.id,
            prompt="Document Ingestion Summary",
            response=response.text,
            history_type='document',
            filename=filenames_str
        )
        db.session.add(doc_entry)
        db.session.commit()
        
        beautiful_html = format_clinical_text(response.text)
        return jsonify({'success': True, 'html_content': beautiful_html, 'report_id': report_id})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/chat', methods=['POST'])
@login_required
def chat():
    user_message = request.json.get('message') if request.json else None
    if not user_message:
        return jsonify({'error': 'No input message provided in request text streams.'}), 400

    context = session.get('document_context', "No medical document has been uploaded yet for this session.")
    
    if 'chat_history' not in session:
        session['chat_history'] = []
        
    chat_history = session['chat_history']
    history_transcript = ""
    for msg in chat_history:
        history_transcript += f"{msg['role'].upper()}: {msg['content']}\n"
    
    system_prompt = f"You are an expert clinical assistant.\nContext:\n{context}\nHistory:\n{history_transcript}\nUser: {user_message}"
    
    try:
        if not os.environ.get("GEMINI_API_KEY"):
            return jsonify({'error': 'The server environment variable GEMINI_API_KEY is not defined.'}), 500

        response = client.models.generate_content(model='gemini-2.5-flash', contents=[system_prompt])
        reply_text = response.text
        
        if not reply_text:
            return jsonify({'error': 'The generative LLM model endpoint returned an empty data response.'}), 500

        chat_history.append({'role': 'user', 'content': user_message})
        chat_history.append({'role': 'model', 'content': reply_text})
        session['chat_history'] = chat_history
        session.modified = True
        
        chat_entry = ClinicalHistory(
            user_id=current_user.id, 
            prompt=user_message, 
            response=reply_text,
            history_type='chat'
        )
        db.session.add(chat_entry)
        db.session.commit()
        
        beautiful_reply = format_clinical_text(reply_text)
        return jsonify({'reply': beautiful_reply})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/history')
@login_required
def history_log():
    raw_chats = ClinicalHistory.query.filter_by(user_id=current_user.id, history_type='chat').order_by(ClinicalHistory.timestamp.desc()).all()
    raw_docs = ClinicalHistory.query.filter_by(user_id=current_user.id, history_type='document').order_by(ClinicalHistory.timestamp.desc()).all()
    
    for c in raw_chats:
        c.clean_html = format_clinical_text(c.response)
    for d in raw_docs:
        d.clean_html = format_clinical_text(d.response)
        
    return render_template('history.html', chats=raw_chats, docs=raw_docs)

@app.route('/about')
def about_page():
    return render_template('about.html')

@app.route('/clear_chat', methods=['POST'])
@login_required
def clear_chat():
    session.pop('chat_history', None)
    return jsonify({'success': True})

@app.route('/download/<report_id>')
@login_required
def download_pdf(report_id):
    if report_id in PDF_STORAGE:
        return send_file(io.BytesIO(PDF_STORAGE[report_id]), mimetype='application/pdf', as_attachment=True, download_name='clinical_report.pdf')
    return "Report not found.", 404

if __name__ == '__main__':
    app.run(debug=True, port=5000)