# Academic Leave Management System
## University of Peradeniya – Faculty of Medicine

---

## 🚀 Quick Start (Local / Server)

### 1. Install Python requirements
```bash
pip install flask flask-sqlalchemy flask-jwt-extended flask-cors flask-mail werkzeug
```

### 2. Run the server
```bash
python app.py
```

### 3. Open browser
```
http://localhost:5050
```

---

## 🌐 Deploy Online (Any Linux Server / VPS)

### Option A: Using Gunicorn + Nginx (Recommended for production)

```bash
# Install gunicorn
pip install gunicorn

# Run with gunicorn
gunicorn -w 4 -b 0.0.0.0:5050 app:app

# Or as background service
gunicorn -w 4 -b 0.0.0.0:5050 app:app --daemon
```

### Option B: Free hosting on Render.com
1. Create account at render.com
2. New → Web Service → Connect your GitHub repo
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `gunicorn app:app`
5. Your URL: `https://your-app.onrender.com`

### Option C: Railway.app (Easy)
```bash
# Install Railway CLI
npm install -g @railway/cli

railway login
railway init
railway up
```

---

## 🔐 Default Login

| Role | Login | Password/PF |
|------|-------|-------------|
| Admin | `admin` | `admin123` |
| Staff | PF Number | (no password needed) |

**⚠️ Change admin password after first login via Settings > Admin Accounts**

---

## 📧 Email Setup (Gmail)

1. Go to **Settings → Email Settings** in the admin panel
2. Enable 2-Factor Authentication on your Gmail
3. Generate an **App Password**: Google Account → Security → App Passwords
4. Fill in:
   - SMTP Host: `smtp.gmail.com`
   - SMTP Port: `587`
   - Email: `your@gmail.com`
   - App Password: (the 16-char app password)

---

## 📁 File Structure

```
academic-leave-system/
├── app.py              ← Main Flask application
├── requirements.txt    ← Python dependencies
├── static/
│   └── index.html      ← Frontend (single page app)
├── uploads/            ← Uploaded scan copies
└── instance/
    └── academic_leave.db  ← SQLite database
```

---

## 🏛️ Pre-loaded Departments (Faculty of Medicine, Peradeniya)

Anatomy, Biochemistry, Community Medicine, Family Medicine,
Forensic Medicine, Medicine, Microbiology, Obstetrics & Gynaecology,
Paediatrics, Parasitology, Pathology, Pharmacology, Physiology,
Psychiatry, Radiology, Surgery, Orthopaedics, Ophthalmology,
ENT, Dental Surgery, Anaesthesiology, Dermatology

---

## ✨ Features

### Admin Can:
- View dashboard with statistics
- Manage all leave applications (view, edit, approve, reject, defer)
- Add/edit/delete departments
- Add/edit/delete staff and their PF numbers
- Upload or replace scan copies
- Configure email (SMTP) settings
- Add additional admin accounts

### Staff Can:
- Login with PF number (no password required)
- Submit leave applications
- View their own application status
- Upload scan copies of documents
- Receive email notifications on status changes

---

## 🔧 Customization

### Change Port
Edit `app.py` last line:
```python
app.run(debug=False, host='0.0.0.0', port=8080)
```

### Use PostgreSQL (for production)
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://user:pass@host/dbname'
```

### Add University Logo
Replace the 🎓 emoji in `static/index.html` login section with an `<img>` tag.

---

## 📞 Support
Built for University of Peradeniya – Academic Leave Management
