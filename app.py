import os
import re
import secrets
from sqlite3 import connect

from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

import db.dbhelper as dbhelper
from db.dbhelper import (
    get_attendees,
    get_attended,
    getall,
    getrecord,
    addrecord,
    updaterecord,
    deleterecord,
    ROLE_SORT_ORDERS,
)

upload_folder:str = "static/imgs"
os.makedirs(upload_folder, exist_ok=True)

app:any = Flask(__name__)
app.config['UPLOAD_FOLDER'] = upload_folder
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config['MAX_CONTENT_LENGTH'] = int(os.environ.get('MAX_UPLOAD_MB', '8')) * 1024 * 1024
roles:tuple = ('speaker', 'volunteer', 'participant')

PNG_SIGNATURE:bytes = b'\x89PNG\r\n\x1a\n'
PNG_IEND:bytes = b'\x00\x00\x00\x00IEND\xaeB\x60\x82'

def init_db()->None:
    conn:any = connect(dbhelper.database)
    cursor:any = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email VARCHAR(100) UNIQUE NOT NULL,
            password VARCHAR(100) NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS devfest (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idno VARCHAR(10) UNIQUE NOT NULL,
            lastname VARCHAR(50) NOT NULL,
            firstname VARCHAR(50) NOT NULL,
            contact_no VARCHAR(20) NOT NULL,
            age INTEGER NOT NULL,
            role VARCHAR(20) NOT NULL CHECK (role IN ('speaker', 'volunteer', 'participant')),
            image VARCHAR(100),
            attended INTEGER NOT NULL DEFAULT 0
        )
    """)
    columns:list = [row[1] for row in cursor.execute("PRAGMA table_info(`devfest`)").fetchall()]
    if 'attended' not in columns:
        cursor.execute("ALTER TABLE `devfest` ADD COLUMN `attended` INTEGER NOT NULL DEFAULT 0")
    count:int = cursor.execute("SELECT COUNT(*) FROM `users`").fetchone()[0]
    if count == 0:
        cursor.execute("INSERT INTO `users`(`email`,`password`) VALUES(?,?)",
                       ('admin@gdgcebu.org', generate_password_hash('devfest2026')))
    legacy:list = cursor.execute("SELECT `id`,`password` FROM `users`").fetchall()
    for uid, pw in legacy:
        if not password_is_hashed(pw):
            cursor.execute("UPDATE `users` SET `password`=? WHERE `id`=?",
                           (generate_password_hash(pw), uid))
    conn.commit()
    cursor.close()
    conn.close()

def password_is_hashed(value:str)->bool:
    return value.startswith(('scrypt:', 'pbkdf2:', 'argon2', 'bcrypt'))

init_db()

def csrf_token()->str:
    token:str = session.get('csrf_token') or ''
    if not token:
        token = secrets.token_hex(16)
        session['csrf_token'] = token
    return token

app.jinja_env.globals['csrf_token'] = csrf_token

@app.before_request
def check_csrf()->None:
    if request.method != 'POST':
        return
    token:str = (request.form.get('csrf_token')
                 or request.args.get('csrf_token')
                 or request.headers.get('X-CSRFToken') or '')
    if not token or not secrets.compare_digest(token, session.get('csrf_token') or ''):
        abort(400, 'CSRF token missing or invalid')

@app.after_request
def after_request(response)->any:
    response.headers['Cache-Control'] = "no-cache, no-store, must-revalidate"
    return response

def field(name:str)->str:
    return (request.form.get(name) or request.args.get(name) or '').strip()

def valid_name(value:str)->bool:
    return (0 < len(value) <= 50 and any(ch.isalpha() for ch in value)
            and all(ch.isalpha() or ch in " .'-" for ch in value))

def valid_attendee(idno:str, lastname:str, firstname:str, contact_no:str, age:str, role:str)->bool:
    return (idno.isdigit() and 1 <= len(idno) <= 10
            and valid_name(lastname) and valid_name(firstname)
            and bool(re.fullmatch(r"09[0-9]{9}", contact_no))
            and age.isdigit() and 10 <= int(age) <= 100
            and role.lower() in roles)

def image_disk_path(idno:str)->str:
    return os.path.join(upload_folder, f"{idno}.png")

def is_png(stream:any)->bool:
    data:bytes = stream.read()
    stream.seek(0)
    return (len(data) >= 33 and data.startswith(PNG_SIGNATURE)
            and data[12:16] == b'IHDR' and data.endswith(PNG_IEND))

@app.route("/")
def index()->any:
    if 'email' in session:
        return redirect(url_for('main'))
    return render_template("index.html")

@app.route("/userlogin", methods=['POST'])
def userlogin()->any:
    email:str = field('email')
    password:str = request.form.get('password') or ''
    user:list = getrecord('users', email=email)
    if user and check_password_hash(user[0]['password'], password):
        session.clear()
        session['email'] = email
        flash("LOGIN SUCCESSFUL")
        return redirect(url_for('main'))
    flash("LOGIN PROPERLY !")
    return redirect(url_for('index'))

@app.route("/logout")
def logout()->any:
    session.clear()
    flash("LOGGED OUT")
    return redirect(url_for('index'))

@app.route("/main")
def main()->any:
    if 'email' not in session:
        flash("LOGIN PROPERLY !")
        return redirect(url_for('index'))
    role_filter:str = field('role').lower()
    if role_filter not in roles:
        role_filter = 'all'
    sort_key:str = field('sort')
    if sort_key not in ROLE_SORT_ORDERS:
        sort_key = 'id_desc'
    attendees:list = get_attendees(role_filter, sort_key)
    all_attendees:list = getall('devfest')
    attended:list = get_attended()
    counts:dict = {
        'total': len(all_attendees),
        'speaker': len([a for a in all_attendees if a['role'] == 'speaker']),
        'volunteer': len([a for a in all_attendees if a['role'] == 'volunteer']),
        'participant': len([a for a in all_attendees if a['role'] == 'participant']),
        'attended': len(attended),
    }
    return render_template("main.html", slist=attendees, counts=counts,
                           attended_list=attended, role_filter=role_filter,
                           sort_key=sort_key)

@app.route("/register")
def register()->any:
    if 'email' not in session:
        flash("LOGIN PROPERLY !")
        return redirect(url_for('index'))
    return render_template("register.html")

@app.route("/addattendee", methods=['POST'])
def addattendee()->any:
    if 'email' not in session:
        return ("LOGIN PROPERLY !", 401)

    file:any = request.files.get('webcam')
    idno:str = field('idno')
    lastname:str = field('lastname')
    firstname:str = field('firstname')
    contact_no:str = field('contact_no')
    age:str = field('age')
    role:str = field('role').lower()

    if not all([file, idno, lastname, firstname, contact_no, age, role]):
        return ("ALL FIELDS AND PHOTO ARE REQUIRED", 400)
    if not valid_attendee(idno, lastname, firstname, contact_no, age, role):
        return ("INVALID ATTENDEE DETAILS", 400)
    if not is_png(file.stream):
        return ("IMAGE MUST BE A VALID PNG", 400)
    if getrecord('devfest', idno=idno):
        return ("IDNO ALREADY EXISTS", 400)

    save_path:str = image_disk_path(idno)
    file.save(save_path)
    if addrecord('devfest', idno=idno, lastname=lastname, firstname=firstname,
                 contact_no=contact_no, age=int(age), role=role,
                 image=f"imgs/{idno}.png"):
        flash("ATTENDEE ADDED")
        return ("ATTENDEE ADDED", 200)
    if os.path.exists(save_path):
        os.remove(save_path)
    return ("ADD FAILED", 500)

@app.route("/save", methods=['POST'])
def save()->any:
    return addattendee()

@app.route("/updateattendee", methods=['POST'])
def updateattendee()->any:
    if 'email' not in session:
        return ("LOGIN PROPERLY !", 401)

    sid:str = field('id')
    if not sid.isdigit():
        return ("INVALID ID", 400)
    existing:list = getrecord('devfest', id=int(sid))
    if not existing:
        return ("ATTENDEE NOT FOUND", 404)

    idno:str = field('idno')
    lastname:str = field('lastname')
    firstname:str = field('firstname')
    contact_no:str = field('contact_no')
    age:str = field('age')
    role:str = field('role').lower()
    file:any = request.files.get('webcam')

    if not all([idno, lastname, firstname, contact_no, age, role]):
        return ("ALL FIELDS ARE REQUIRED", 400)
    if not valid_attendee(idno, lastname, firstname, contact_no, age, role):
        return ("INVALID ATTENDEE DETAILS", 400)
    if any(a['id'] != int(sid) for a in getrecord('devfest', idno=idno)):
        return ("IDNO ALREADY EXISTS", 400)
    if file and not is_png(file.stream):
        return ("IMAGE MUST BE A VALID PNG", 400)

    old_image:any = existing[0]['image']
    new_image:any = old_image
    if file:
        new_image = f"imgs/{idno}.png"
        old_path:str = os.path.join('static', old_image) if old_image else ''
        if old_path and os.path.abspath(old_path) != os.path.abspath(image_disk_path(idno)) and os.path.exists(old_path):
            os.remove(old_path)
        file.save(image_disk_path(idno))
    elif old_image and idno != existing[0]['idno']:
        old_path:str = os.path.join('static', old_image)
        new_path:str = image_disk_path(idno)
        if os.path.abspath(old_path) != os.path.abspath(new_path) and os.path.exists(old_path):
            if os.path.exists(new_path):
                os.remove(new_path)
            os.rename(old_path, new_path)
        new_image = f"imgs/{idno}.png"

    if updaterecord('devfest', id=int(sid), idno=idno, lastname=lastname,
                    firstname=firstname, contact_no=contact_no, age=int(age),
                    role=role, image=new_image):
        flash("ATTENDEE UPDATED")
        return ("ATTENDEE UPDATED", 200)
    return ("UPDATE FAILED", 500)

@app.route("/deleteattendee", methods=['POST'])
def deleteattendee()->any:
    if 'email' not in session:
        flash("LOGIN PROPERLY !")
        return redirect(url_for('index'))
    sid:str = request.form.get('id') or ''
    existing:list = getrecord('devfest', id=int(sid)) if sid.isdigit() else []
    deleted:bool = deleterecord('devfest', id=int(sid)) if sid.isdigit() else False
    if deleted:
        if existing and existing[0]['image']:
            img_file:str = os.path.join('static', existing[0]['image'])
            if os.path.exists(img_file):
                os.remove(img_file)
        flash("ATTENDEE DELETED")
    else:
        flash("DELETE FAILED")
    return redirect(url_for('main'))

@app.route("/checker")
def checker()->any:
    if 'email' not in session:
        flash("LOGIN PROPERLY !")
        return redirect(url_for('index'))
    return render_template("checker.html", attendees=[], scanned=False,
                           already_attended=False)

@app.route("/checkattendee")
def checkattendee()->any:
    if 'email' not in session:
        flash("LOGIN PROPERLY !")
        return redirect(url_for('index'))
    idno:str = field('idno')
    attendees:list = getrecord('devfest', idno=idno) if idno else []
    already_attended:bool = False
    if attendees:
        already_attended = bool(attendees[0]['attended'])
        if not already_attended:
            updaterecord('devfest', id=attendees[0]['id'], attended=1)
    return render_template("checker.html", attendees=attendees, scanned=True,
                           already_attended=already_attended)

if __name__ == "__main__":
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1',
            host=os.environ.get('HOST', '127.0.0.1'))



# pip install virtualenv / python.exe -m pip install virtualenv
# virtualenv venv / python.exe -m virtualenv venv 
# venv\Scripts\activate  
# pip install flask / python.exe -m pip install flask
# pip show flask
# py -m sqlite3 db/school.db / py -m sqlite3 school.db - when in db directory

# SELECT name FROM sqlite_master WHERE type='table';
# SELECT sql FROM sqlite_master WHERE type='table';

# PRAGMA table_info(students);
# PRAGMA table_info(users);

# SELECT * FROM students;
# SELECT * FROM users;