from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import os, json, smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///academic_leave.db'
app.config['JWT_SECRET_KEY'] = 'pera-univ-secret-2026'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=8)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

CORS(app)
db = SQLAlchemy(app)
jwt = JWTManager(app)

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}

# ─── MODELS ───────────────────────────────────────────────────────────────────

class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    faculty = db.Column(db.String(100), default='Faculty of Medicine')
    email = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Staff(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pf_number = db.Column(db.String(20), unique=True, nullable=False)
    full_name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(100))
    designation = db.Column(db.String(100))
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'))
    department = db.relationship('Department', backref='staff')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(200))
    email = db.Column(db.String(100))
    is_super = db.Column(db.Boolean, default=False)

class LeaveApplication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference_no = db.Column(db.String(20), unique=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('staff.id'))
    staff = db.relationship('Staff', backref='leaves')
    leave_type = db.Column(db.String(50))  # Study, Conference, Research, Training
    purpose = db.Column(db.Text)
    destination = db.Column(db.String(200))
    institution = db.Column(db.String(200))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    duration_days = db.Column(db.Integer)
    funding_source = db.Column(db.String(100))
    funding_amount = db.Column(db.Float)
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Rejected, Deferred
    admin_remarks = db.Column(db.Text)
    scan_copy_path = db.Column(db.String(300))
    scan_copy_filename = db.Column(db.String(200))
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by = db.Column(db.String(50))

class EmailSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    smtp_host = db.Column(db.String(100), default='smtp.gmail.com')
    smtp_port = db.Column(db.Integer, default=587)
    smtp_user = db.Column(db.String(100))
    smtp_password = db.Column(db.String(200))
    sender_name = db.Column(db.String(100), default='Academic Leave System - University of Peradeniya')
    auto_email = db.Column(db.Boolean, default=True)

# ─── HELPERS ──────────────────────────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def gen_ref_no():
    year = datetime.now().year
    count = LeaveApplication.query.filter(
        db.extract('year', LeaveApplication.submitted_at) == year
    ).count()
    return f"PU/AL/{year}/{count+1:04d}"

def send_email_notification(to_email, to_name, subject, body):
    settings = EmailSettings.query.first()
    if not settings or not settings.auto_email or not settings.smtp_user:
        return False
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{settings.sender_name} <{settings.smtp_user}>"
        msg['To'] = to_email
        msg.attach(MIMEText(body, 'html'))
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port)
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.sendmail(settings.smtp_user, to_email, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

def notify_status_change(leave):
    if not leave.staff or not leave.staff.email:
        return
    status_colors = {'Approved': '#16a34a', 'Rejected': '#dc2626', 'Deferred': '#d97706', 'Pending': '#2563eb'}
    color = status_colors.get(leave.status, '#6b7280')
    body = f"""
    <div style="font-family: Georgia, serif; max-width: 600px; margin: 0 auto; padding: 20px; background: #f8f7f4;">
      <div style="background: #1a3a5c; color: white; padding: 20px; text-align: center;">
        <h2 style="margin:0">University of Peradeniya</h2>
        <p style="margin:5px 0; opacity:0.8">Academic Leave Management System</p>
      </div>
      <div style="background: white; padding: 30px; border: 1px solid #e5e7eb;">
        <p>Dear {leave.staff.full_name},</p>
        <p>Your academic leave application <strong>{leave.reference_no}</strong> status has been updated:</p>
        <div style="background: {color}; color: white; text-align: center; padding: 15px; border-radius: 6px; font-size: 20px; font-weight: bold; margin: 20px 0;">
          {leave.status.upper()}
        </div>
        <table style="width:100%; border-collapse: collapse; margin: 20px 0;">
          <tr><td style="padding:8px; border-bottom:1px solid #e5e7eb; color:#6b7280">Leave Type</td><td style="padding:8px; border-bottom:1px solid #e5e7eb"><strong>{leave.leave_type}</strong></td></tr>
          <tr><td style="padding:8px; border-bottom:1px solid #e5e7eb; color:#6b7280">Duration</td><td style="padding:8px; border-bottom:1px solid #e5e7eb"><strong>{leave.start_date} to {leave.end_date} ({leave.duration_days} days)</strong></td></tr>
          <tr><td style="padding:8px; border-bottom:1px solid #e5e7eb; color:#6b7280">Destination</td><td style="padding:8px; border-bottom:1px solid #e5e7eb"><strong>{leave.destination or '-'}</strong></td></tr>
          {"<tr><td style='padding:8px; color:#6b7280'>Remarks</td><td style='padding:8px'><strong>" + leave.admin_remarks + "</strong></td></tr>" if leave.admin_remarks else ""}
        </table>
        <p style="color:#6b7280; font-size:13px;">For queries, contact your department administrator.</p>
      </div>
      <div style="text-align:center; padding:15px; color:#9ca3af; font-size:12px;">
        University of Peradeniya Academic Leave System
      </div>
    </div>"""
    send_email_notification(
        leave.staff.email, leave.staff.full_name,
        f"Leave Application {leave.reference_no} - {leave.status}", body
    )

# ─── AUTH ROUTES ──────────────────────────────────────────────────────────────

@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    data = request.json
    admin = Admin.query.filter_by(username=data.get('username')).first()
    if admin and check_password_hash(admin.password_hash, data.get('password','')):
        token = create_access_token(identity=json.dumps({'id': admin.id, 'role': 'admin', 'name': admin.full_name}))
        return jsonify({'token': token, 'name': admin.full_name, 'role': 'admin'})
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/staff/login', methods=['POST'])
def staff_login():
    data = request.json
    staff = Staff.query.filter_by(pf_number=data.get('pf_number'), is_active=True).first()
    if staff:
        token = create_access_token(identity=json.dumps({'id': staff.id, 'role': 'staff', 'name': staff.full_name, 'pf': staff.pf_number}))
        return jsonify({'token': token, 'name': staff.full_name, 'role': 'staff', 'pf_number': staff.pf_number})
    return jsonify({'error': 'PF Number not found or inactive'}), 401

# ─── DEPARTMENT ROUTES ────────────────────────────────────────────────────────

@app.route('/api/departments', methods=['GET'])
def get_departments():
    depts = Department.query.order_by(Department.name).all()
    return jsonify([{'id': d.id, 'name': d.name, 'code': d.code, 'faculty': d.faculty, 'email': d.email} for d in depts])

@app.route('/api/departments', methods=['POST'])
@jwt_required()
def add_department():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    if Department.query.filter_by(code=data['code']).first():
        return jsonify({'error': 'Department code already exists'}), 400
    dept = Department(name=data['name'], code=data['code'].upper(),
                      faculty=data.get('faculty', 'Faculty of Medicine'), email=data.get('email',''))
    db.session.add(dept)
    db.session.commit()
    return jsonify({'id': dept.id, 'name': dept.name, 'code': dept.code})

@app.route('/api/departments/<int:dept_id>', methods=['PUT'])
@jwt_required()
def update_department(dept_id):
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    dept = Department.query.get_or_404(dept_id)
    data = request.json
    dept.name = data.get('name', dept.name)
    dept.code = data.get('code', dept.code).upper()
    dept.faculty = data.get('faculty', dept.faculty)
    dept.email = data.get('email', dept.email)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/departments/<int:dept_id>', methods=['DELETE'])
@jwt_required()
def delete_department(dept_id):
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    dept = Department.query.get_or_404(dept_id)
    db.session.delete(dept)
    db.session.commit()
    return jsonify({'success': True})

# ─── STAFF ROUTES ─────────────────────────────────────────────────────────────

@app.route('/api/staff', methods=['GET'])
@jwt_required()
def get_staff():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    staff_list = Staff.query.all()
    return jsonify([{
        'id': s.id, 'pf_number': s.pf_number, 'full_name': s.full_name,
        'email': s.email, 'designation': s.designation,
        'department': s.department.name if s.department else '',
        'department_id': s.department_id, 'is_active': s.is_active
    } for s in staff_list])

@app.route('/api/staff', methods=['POST'])
@jwt_required()
def add_staff():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    if Staff.query.filter_by(pf_number=data['pf_number']).first():
        return jsonify({'error': 'PF Number already exists'}), 400
    s = Staff(pf_number=data['pf_number'], full_name=data['full_name'],
              email=data.get('email',''), designation=data.get('designation',''),
              department_id=data.get('department_id'))
    db.session.add(s)
    db.session.commit()
    return jsonify({'id': s.id, 'pf_number': s.pf_number})

@app.route('/api/staff/<int:staff_id>', methods=['PUT'])
@jwt_required()
def update_staff(staff_id):
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    s = Staff.query.get_or_404(staff_id)
    data = request.json
    for field in ['full_name', 'email', 'designation', 'department_id', 'is_active']:
        if field in data:
            setattr(s, field, data[field])
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/staff/<int:staff_id>', methods=['DELETE'])
@jwt_required()
def delete_staff(staff_id):
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    s = Staff.query.get_or_404(staff_id)
    db.session.delete(s)
    db.session.commit()
    return jsonify({'success': True})

# ─── LEAVE ROUTES ─────────────────────────────────────────────────────────────

@app.route('/api/leaves', methods=['GET'])
@jwt_required()
def get_leaves():
    identity = json.loads(get_jwt_identity())
    if identity['role'] == 'admin':
        leaves = LeaveApplication.query.order_by(LeaveApplication.submitted_at.desc()).all()
    else:
        leaves = LeaveApplication.query.filter_by(staff_id=identity['id']).order_by(LeaveApplication.submitted_at.desc()).all()
    return jsonify([{
        'id': l.id, 'reference_no': l.reference_no,
        'staff_name': l.staff.full_name if l.staff else '',
        'pf_number': l.staff.pf_number if l.staff else '',
        'department': l.staff.department.name if l.staff and l.staff.department else '',
        'leave_type': l.leave_type, 'purpose': l.purpose,
        'destination': l.destination, 'institution': l.institution,
        'start_date': str(l.start_date), 'end_date': str(l.end_date),
        'duration_days': l.duration_days,
        'funding_source': l.funding_source, 'funding_amount': l.funding_amount,
        'status': l.status, 'admin_remarks': l.admin_remarks,
        'has_scan': bool(l.scan_copy_path),
        'scan_filename': l.scan_copy_filename,
        'submitted_at': str(l.submitted_at)[:16]
    } for l in leaves])

@app.route('/api/leaves', methods=['POST'])
@jwt_required()
def submit_leave():
    identity = json.loads(get_jwt_identity())
    data = request.json
    staff_id = identity['id'] if identity['role'] == 'staff' else data.get('staff_id')
    leave = LeaveApplication(
        reference_no=gen_ref_no(),
        staff_id=staff_id,
        leave_type=data['leave_type'],
        purpose=data['purpose'],
        destination=data.get('destination',''),
        institution=data.get('institution',''),
        start_date=datetime.strptime(data['start_date'], '%Y-%m-%d').date(),
        end_date=datetime.strptime(data['end_date'], '%Y-%m-%d').date(),
        duration_days=data.get('duration_days', 0),
        funding_source=data.get('funding_source',''),
        funding_amount=data.get('funding_amount'),
        status='Pending'
    )
    db.session.add(leave)
    db.session.commit()
    # Email notification
    staff = Staff.query.get(staff_id)
    if staff and staff.email:
        body = f"""
        <div style="font-family: Georgia, serif; max-width: 600px; margin: 0 auto; padding: 20px; background: #f8f7f4;">
          <div style="background: #1a3a5c; color: white; padding: 20px; text-align: center;">
            <h2 style="margin:0">University of Peradeniya</h2>
            <p style="margin:5px 0; opacity:0.8">Academic Leave Management System</p>
          </div>
          <div style="background: white; padding: 30px; border: 1px solid #e5e7eb;">
            <p>Dear {staff.full_name},</p>
            <p>Your academic leave application has been received and is under review.</p>
            <p><strong>Reference No: {leave.reference_no}</strong></p>
            <p>You will be notified when a decision is made.</p>
          </div>
        </div>"""
        send_email_notification(staff.email, staff.full_name, f"Leave Application Received - {leave.reference_no}", body)
    return jsonify({'id': leave.id, 'reference_no': leave.reference_no})

@app.route('/api/leaves/<int:leave_id>', methods=['PUT'])
@jwt_required()
def update_leave(leave_id):
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    leave = LeaveApplication.query.get_or_404(leave_id)
    data = request.json
    old_status = leave.status
    for field in ['leave_type', 'purpose', 'destination', 'institution', 'funding_source',
                  'funding_amount', 'duration_days', 'status', 'admin_remarks']:
        if field in data:
            setattr(leave, field, data[field])
    if 'start_date' in data:
        leave.start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
    if 'end_date' in data:
        leave.end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
    leave.updated_at = datetime.utcnow()
    leave.updated_by = identity.get('name', 'Admin')
    db.session.commit()
    if leave.status != old_status:
        notify_status_change(leave)
    return jsonify({'success': True})

@app.route('/api/leaves/<int:leave_id>/upload', methods=['POST'])
@jwt_required()
def upload_scan(leave_id):
    leave = LeaveApplication.query.get_or_404(leave_id)
    identity = json.loads(get_jwt_identity())
    if identity['role'] == 'staff' and leave.staff_id != identity['id']:
        return jsonify({'error': 'Unauthorized'}), 403
    if 'file' not in request.files:
        return jsonify({'error': 'No file'}), 400
    f = request.files['file']
    if not allowed_file(f.filename):
        return jsonify({'error': 'Only PDF, PNG, JPG allowed'}), 400
    filename = secure_filename(f"leave_{leave_id}_{f.filename}")
    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    f.save(path)
    leave.scan_copy_path = path
    leave.scan_copy_filename = f.filename
    db.session.commit()
    return jsonify({'success': True, 'filename': f.filename})

@app.route('/api/leaves/<int:leave_id>/scan', methods=['GET'])
@jwt_required()
def get_scan(leave_id):
    leave = LeaveApplication.query.get_or_404(leave_id)
    if not leave.scan_copy_path or not os.path.exists(leave.scan_copy_path):
        return jsonify({'error': 'No scan found'}), 404
    return send_file(leave.scan_copy_path, as_attachment=True,
                     download_name=leave.scan_copy_filename)

@app.route('/api/leaves/<int:leave_id>', methods=['DELETE'])
@jwt_required()
def delete_leave(leave_id):
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    leave = LeaveApplication.query.get_or_404(leave_id)
    db.session.delete(leave)
    db.session.commit()
    return jsonify({'success': True})

# ─── STATS ────────────────────────────────────────────────────────────────────

@app.route('/api/stats', methods=['GET'])
@jwt_required()
def get_stats():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    total = LeaveApplication.query.count()
    pending = LeaveApplication.query.filter_by(status='Pending').count()
    approved = LeaveApplication.query.filter_by(status='Approved').count()
    rejected = LeaveApplication.query.filter_by(status='Rejected').count()
    staff_count = Staff.query.filter_by(is_active=True).count()
    dept_count = Department.query.count()
    return jsonify({'total': total, 'pending': pending, 'approved': approved,
                    'rejected': rejected, 'staff': staff_count, 'departments': dept_count})

# ─── EMAIL SETTINGS ───────────────────────────────────────────────────────────

@app.route('/api/settings/email', methods=['GET'])
@jwt_required()
def get_email_settings():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    s = EmailSettings.query.first()
    if not s:
        return jsonify({'smtp_host': 'smtp.gmail.com', 'smtp_port': 587, 'smtp_user': '', 'sender_name': 'Academic Leave System', 'auto_email': True})
    return jsonify({'smtp_host': s.smtp_host, 'smtp_port': s.smtp_port, 'smtp_user': s.smtp_user,
                    'sender_name': s.sender_name, 'auto_email': s.auto_email})

@app.route('/api/settings/email', methods=['POST'])
@jwt_required()
def save_email_settings():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    s = EmailSettings.query.first()
    if not s:
        s = EmailSettings()
        db.session.add(s)
    s.smtp_host = data.get('smtp_host', s.smtp_host)
    s.smtp_port = data.get('smtp_port', s.smtp_port)
    s.smtp_user = data.get('smtp_user', s.smtp_user)
    if data.get('smtp_password'):
        s.smtp_password = data['smtp_password']
    s.sender_name = data.get('sender_name', s.sender_name)
    s.auto_email = data.get('auto_email', s.auto_email)
    db.session.commit()
    return jsonify({'success': True})

# ─── ADMIN MANAGEMENT ─────────────────────────────────────────────────────────

@app.route('/api/admins', methods=['GET'])
@jwt_required()
def get_admins():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    admins = Admin.query.all()
    return jsonify([{'id': a.id, 'username': a.username, 'full_name': a.full_name, 'email': a.email, 'is_super': a.is_super} for a in admins])

@app.route('/api/admins', methods=['POST'])
@jwt_required()
def add_admin():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    if Admin.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username already exists'}), 400
    a = Admin(username=data['username'],
              password_hash=generate_password_hash(data['password']),
              full_name=data.get('full_name',''), email=data.get('email',''))
    db.session.add(a)
    db.session.commit()
    return jsonify({'id': a.id})

# ─── SERVE FRONTEND ───────────────────────────────────────────────────────────

@app.route('/')
@app.route('/<path:path>')
def serve_frontend(path=''):
    return send_from_directory('static', 'index.html')

# ─── INIT DB ──────────────────────────────────────────────────────────────────

def init_db():
    with app.app_context():
        db.create_all()
        os.makedirs('uploads', exist_ok=True)
        # Default admin
        if not Admin.query.first():
            db.session.add(Admin(
                username='admin',
                password_hash=generate_password_hash('admin123'),
                full_name='System Administrator',
                email='admin@pdn.ac.lk',
                is_super=True
            ))
        # Default departments (Faculty of Medicine, Peradeniya)
        if not Department.query.first():
            departments = [
                ('Anatomy', 'ANAT'), ('Biochemistry', 'BIOC'), ('Community Medicine', 'COMM'),
                ('Family Medicine', 'FMED'), ('Forensic Medicine', 'FORE'), ('Medicine', 'MED'),
                ('Microbiology', 'MICR'), ('Obstetrics & Gynaecology', 'OBGY'),
                ('Paediatrics', 'PAED'), ('Parasitology', 'PARA'), ('Pathology', 'PATH'),
                ('Pharmacology', 'PHAR'), ('Physiology', 'PHYS'), ('Psychiatry', 'PSYC'),
                ('Radiology', 'RADI'), ('Surgery', 'SURG'), ('Orthopaedics', 'ORTH'),
                ('Ophthalmology', 'OPHT'), ('ENT', 'ENTD'), ('Dental Surgery', 'DENT'),
                ('Anaesthesiology', 'ANAE'), ('Dermatology', 'DERM'),
            ]
            for name, code in departments:
                db.session.add(Department(name=name, code=code,
                    faculty='Faculty of Medicine', email=f'{code.lower()}@med.pdn.ac.lk'))
        db.session.commit()
        print("✅ Database initialized")

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5050)
