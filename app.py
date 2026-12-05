import os
from datetime import date, datetime, time
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import or_

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY', 'change-this-development-secret'), SQLALCHEMY_DATABASE_URI='sqlite:///carequeue.db', SQLALCHEMY_TRACK_MODIFICATIONS=False)
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='receptionist')
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    appointments = db.relationship('Appointment', back_populates='patient')

class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(30))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    appointments = db.relationship('Appointment', back_populates='doctor')

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    appointment_date = db.Column(db.Date, nullable=False)
    appointment_time = db.Column(db.Time, nullable=False)
    queue_number = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(200))
    status = db.Column(db.String(20), default='Waiting', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    patient = db.relationship('Patient', back_populates='appointments')
    doctor = db.relationship('Doctor', back_populates='appointments')

@login_manager.user_loader
def load_user(user_id): return db.session.get(User, int(user_id))

def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != 'admin': abort(403)
        return fn(*args, **kwargs)
    return wrapped

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username', '').strip()).first()
        if user and user.check_password(request.form.get('password', '')):
            login_user(user); flash('Welcome back!', 'success'); return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout(): logout_user(); return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    today = date.today()
    return render_template('dashboard.html', patients=Patient.query.count(), doctors=Doctor.query.filter_by(is_active=True).count(), today_count=Appointment.query.filter_by(appointment_date=today).count(), waiting=Appointment.query.filter_by(appointment_date=today, status='Waiting').count(), recent=Appointment.query.order_by(Appointment.created_at.desc()).limit(6).all(), today=today)

@app.route('/patients', methods=['GET', 'POST'])
@login_required
def patients():
    if request.method == 'POST':
        name=request.form.get('full_name','').strip(); phone=request.form.get('phone','').strip(); email=request.form.get('email','').strip()
        if not name or not phone: flash('Full name and phone are required.', 'danger')
        else:
            db.session.add(Patient(full_name=name, phone=phone, email=email or None)); db.session.commit(); flash('Patient registered.', 'success'); return redirect(url_for('patients'))
    q=request.args.get('q','').strip(); query=Patient.query
    if q: query=query.filter(or_(Patient.full_name.ilike(f'%{q}%'), Patient.phone.ilike(f'%{q}%')))
    return render_template('patients.html', patients=query.order_by(Patient.full_name).all(), search=q)

@app.route('/doctors', methods=['GET','POST'])
@login_required
def doctors():
    if request.method == 'POST':
        name=request.form.get('full_name','').strip(); spec=request.form.get('specialization','').strip(); phone=request.form.get('phone','').strip()
        if not name or not spec: flash('Doctor name and specialization are required.', 'danger')
        else: db.session.add(Doctor(full_name=name,specialization=spec,phone=phone or None)); db.session.commit(); flash('Doctor added.', 'success'); return redirect(url_for('doctors'))
    return render_template('doctors.html', doctors=Doctor.query.order_by(Doctor.full_name).all())

@app.route('/appointments', methods=['GET','POST'])
@login_required
def appointments():
    if request.method == 'POST':
        try: appt_date=date.fromisoformat(request.form.get('appointment_date','')); appt_time=time.fromisoformat(request.form.get('appointment_time',''))
        except ValueError: flash('Enter a valid date and time.', 'danger'); return redirect(url_for('appointments'))
        patient=db.session.get(Patient, request.form.get('patient_id',type=int)); doctor=db.session.get(Doctor, request.form.get('doctor_id',type=int))
        if not patient or not doctor or not doctor.is_active: flash('Choose a valid patient and active doctor.', 'danger')
        elif appt_date < date.today(): flash('Appointment date cannot be in the past.', 'danger')
        elif Appointment.query.filter_by(doctor_id=doctor.id, appointment_date=appt_date, appointment_time=appt_time).filter(Appointment.status!='Cancelled').first(): flash('This doctor already has an appointment at that time.', 'danger')
        else:
            count=Appointment.query.filter_by(doctor_id=doctor.id,appointment_date=appt_date).filter(Appointment.status!='Cancelled').count()
            a=Appointment(patient=patient,doctor=doctor,appointment_date=appt_date,appointment_time=appt_time,queue_number=count+1,reason=request.form.get('reason','').strip() or None)
            db.session.add(a); db.session.commit(); flash(f'Appointment booked. Queue number: {a.queue_number}', 'success'); return redirect(url_for('appointments'))
    return render_template('appointments.html', appointments=Appointment.query.order_by(Appointment.appointment_date.desc(),Appointment.appointment_time).all(), patients=Patient.query.order_by(Patient.full_name).all(), doctors=Doctor.query.filter_by(is_active=True).all(), today=date.today())

@app.post('/appointments/<int:appointment_id>/status')
@login_required
def update_status(appointment_id):
    a=db.get_or_404(Appointment,appointment_id); status=request.form.get('status')
    if status not in {'Waiting','Called','In Service','Completed','Cancelled'}: abort(400)
    a.status=status; db.session.commit(); flash('Appointment status updated.', 'success'); return redirect(request.referrer or url_for('appointments'))

@app.route('/queue')
@login_required
def queue():
    try: selected=date.fromisoformat(request.args.get('date',date.today().isoformat()))
    except ValueError: selected=date.today()
    items=Appointment.query.filter_by(appointment_date=selected).filter(Appointment.status!='Cancelled').order_by(Appointment.appointment_time,Appointment.queue_number).all()
    return render_template('queue.html', items=items, selected=selected)

@app.route('/reports')
@admin_required
def reports():
    try: selected=date.fromisoformat(request.args.get('date',date.today().isoformat()))
    except ValueError: selected=date.today()
    items=Appointment.query.filter_by(appointment_date=selected).order_by(Appointment.appointment_time).all()
    stats={'total':len(items),'waiting':sum(x.status=='Waiting' for x in items),'completed':sum(x.status=='Completed' for x in items),'cancelled':sum(x.status=='Cancelled' for x in items)}
    return render_template('reports.html', items=items, selected=selected, stats=stats)

@app.errorhandler(403)
def forbidden(_): return render_template('403.html'), 403

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        admin=User(username='admin',role='admin'); admin.set_password(os.environ.get('ADMIN_PASSWORD','ChangeMe123!')); db.session.add(admin); db.session.commit()

if __name__ == '__main__': app.run(debug=True)
