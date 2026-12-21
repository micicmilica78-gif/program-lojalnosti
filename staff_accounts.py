"""Separate employee identities and individually assigned work."""
from flask import abort, redirect, render_template, request, session, url_for
import pymysql
from hashlib import sha256
from werkzeug.security import check_password_hash, generate_password_hash

from database import transaction

STAFF_ROLES = ('Cashier', 'Inventory Associate', 'Customer Support', 'Store Manager', 'Finance', 'Marketing')


def table_exists(db, table):
    db.cursor.execute('SELECT 1 FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s', (table,))
    return db.cursor.fetchone() is not None


def authenticate_staff(db, username, password):
    if not table_exists(db, 'staff') or not table_exists(db, 'staff_roles'):
        return None
    db.cursor.execute("SELECT staff_id,username,password_hash FROM staff WHERE username=%s AND status='Active' AND password_hash IS NOT NULL", (username,))
    row = db.cursor.fetchone()
    if row and check_password_hash(row['password_hash'], password):
        return dict(role='staff', id=row['staff_id'], username=row['username'],
                    revision=sha256(row['password_hash'].encode()).hexdigest())
    return None


def valid_staff(db, ident):
    db.cursor.execute("SELECT password_hash FROM staff WHERE staff_id=%s AND status='Active'", (ident,))
    row = db.cursor.fetchone()
    return bool(row and session.get('staff_revision') == sha256(row['password_hash'].encode()).hexdigest())


def create_staff(db, first, last, email, phone, username, password, role):
    if role not in STAFF_ROLES or not all((first, last, email, username)) or len(password) < 8:
        raise ValueError('Enter all required fields and a password of at least 8 characters.')
    if len(username) > 150 or len(email) > 254 or len(first) > 100 or len(last) > 100 or len(phone) > 40:
        raise ValueError('A field is too long.')
    db.cursor.execute('SELECT admin_id FROM administrators WHERE username=%s OR admin_email=%s', (username, email))
    if db.cursor.fetchone():
        raise ValueError('This login is already in use.')
    db.cursor.execute('SELECT account_id FROM user_accounts WHERE username=%s', (username,))
    if db.cursor.fetchone():
        raise ValueError('This login is already in use.')
    db.cursor.execute('SELECT role_id FROM staff_roles WHERE role_name=%s', (role,))
    role_row = db.cursor.fetchone()
    if not role_row:
        db.cursor.execute('INSERT INTO staff_roles(role_name) VALUES(%s)', (role,))
        role_id = db.cursor.lastrowid
    else:
        role_id = role_row['role_id']
    db.cursor.execute("INSERT INTO staff(first_name,last_name,email,phone,username,password_hash,role_id,status) VALUES(%s,%s,%s,%s,%s,%s,%s,'Active')",
                      (first, last, email, phone, username, generate_password_hash(password), role_id))
    return db.cursor.lastrowid


def install_staff(app):
    @app.get('/employee')
    def employee_home():
        if session.get('role') != 'staff':
            abort(403)
        ident = session['identity_id']
        with transaction() as db:
            db.cursor.execute("SELECT s.staff_id,s.first_name,s.last_name,s.email,s.phone,s.username,r.role_name AS job_role FROM staff s JOIN staff_roles r ON r.role_id=s.role_id WHERE s.staff_id=%s AND s.status='Active'", (ident,))
            person = db.cursor.fetchone()
            if not person:
                abort(403)
            db.cursor.execute('SELECT task_id,title,description,status FROM staff_tasks WHERE staff_id=%s ORDER BY task_id DESC', (ident,))
            tasks = db.cursor.fetchall()
            db.cursor.execute('SELECT starts_at,ends_at FROM staff_shifts WHERE staff_id=%s ORDER BY starts_at DESC', (ident,))
            shifts = db.cursor.fetchall()
        return render_template('staff_portal.html', person=person, tasks=tasks, shifts=shifts, admin=False)

    @app.post('/employee/tasks/<int:task_id>/complete')
    def employee_complete(task_id):
        if session.get('role') != 'staff':
            abort(403)
        with transaction() as db:
            db.cursor.execute("UPDATE staff_tasks SET status='Completed' WHERE task_id=%s AND staff_id=%s AND status='Open'", (task_id, session['identity_id']))
            if not db.cursor.rowcount:
                abort(404)
        return redirect(url_for('employee_home'))

    @app.route('/staff-accounts', methods=['GET', 'POST'])
    def staff_accounts_admin():
        if session.get('role') != 'admin':
            abort(403)
        error = None
        with transaction() as db:
            if not table_exists(db, 'staff') or table_exists(db, 'staff_accounts'):
                return 'Normalize employee accounts first.', 503
            if request.method == 'POST':
                action = request.form.get('action')
                try:
                    if action == 'create':
                        create_staff(db, *(request.form.get(k, '').strip() for k in ('first_name','last_name','email','phone','username')),
                                     request.form.get('password', ''), request.form.get('job_role', ''))
                    elif action in ('disable', 'enable', 'task', 'password'):
                        ident = int(request.form.get('staff_id', ''))
                        db.cursor.execute('SELECT staff_id FROM staff WHERE staff_id=%s', (ident,))
                        if not db.cursor.fetchone():
                            raise ValueError('Employee not found.')
                        if action == 'task':
                            title = request.form.get('title', '').strip()
                            description = request.form.get('description', '').strip()
                            if not title or len(title) > 150 or len(description) > 2000:
                                raise ValueError('Enter a valid task title and description.')
                            db.cursor.execute('INSERT INTO staff_tasks(staff_id,title,description,status) VALUES(%s,%s,%s,%s)', (ident, title, description, 'Open'))
                        elif action == 'password':
                            password = request.form.get('password', '')
                            if len(password) < 8:
                                raise ValueError('Password must contain at least 8 characters.')
                            db.cursor.execute('UPDATE staff SET password_hash=%s WHERE staff_id=%s', (generate_password_hash(password), ident))
                        else:
                            db.cursor.execute('UPDATE staff SET status=%s WHERE staff_id=%s', ('Active' if action == 'enable' else 'Inactive', ident))
                    else:
                        raise ValueError('Unknown action.')
                except ValueError as exc:
                    error = str(exc)
                except pymysql.IntegrityError:
                    error = 'Username or email is already in use.'
                if not error:
                    return redirect(url_for('staff_accounts_admin'))
            db.cursor.execute("SELECT s.staff_id,s.first_name,s.last_name,s.email,s.phone,s.username,r.role_name AS job_role,(s.status='Active') AS active FROM staff s JOIN staff_roles r ON r.role_id=s.role_id ORDER BY s.staff_id")
            staff = db.cursor.fetchall()
        from workspace import module_context
        return render_template('staff_accounts.html', staff=staff, roles=STAFF_ROLES, error=error,
                               **module_context('staff', 'Employee Accounts', 'Create employee sign-ins, reset passwords and assign tasks.'))
