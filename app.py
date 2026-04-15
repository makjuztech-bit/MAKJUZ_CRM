"""
Makjuz CRM - Flask + SQLite
Run: python app.py
Open: http://localhost:5000
Default login: jv_admin / admin123
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import pymysql
import os, hashlib, json
from datetime import datetime, date, timedelta
from functools import wraps
import webbrowser

app = Flask(__name__)
app.secret_key = 'makjuz_crm_secret_key_2025'
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Sabari@12',
    'database': 'makjuz_crm',
}

# ══════════════════════════════════════════════
#  DATABASE HELPERS
# ══════════════════════════════════════════════
def get_db():
    return pymysql.connect(**DB_CONFIG, cursorclass=pymysql.cursors.DictCursor)

def _sql(sql):
    # Adapt SQLite-style '?' placeholders to MySQL '%s'.
    return sql.replace('?', '%s')


def qry(sql, args=(), one=False):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(_sql(sql), args)
            rv = cur.fetchall()
            return (rv[0] if rv else None) if one else rv
    finally:
        conn.close()

def run(sql, args=()):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(_sql(sql), args)
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()

def rows(r):
    return r  # Already dicts

def hp(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

# ══════════════════════════════════════════════
#  DATABASE INIT + SEED
# ══════════════════════════════════════════════
def init_db():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                username VARCHAR(255) UNIQUE NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                phone VARCHAR(20) DEFAULT '',
                password VARCHAR(255) NOT NULL,
                role VARCHAR(50) DEFAULT 'Sales Executive',
                dept VARCHAR(100) DEFAULT 'Finance',
                status VARCHAR(20) DEFAULT 'Active',
                color VARCHAR(20) DEFAULT '#6366f1',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                first_name VARCHAR(100) NOT NULL,
                last_name VARCHAR(100) NOT NULL,
                email VARCHAR(255) DEFAULT '',
                phone VARCHAR(20) DEFAULT '',
                company VARCHAR(255) DEFAULT '',
                status VARCHAR(20) DEFAULT 'Active',
                notes TEXT,
                created_by INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                company VARCHAR(255) DEFAULT '',
                email VARCHAR(255) DEFAULT '',
                phone VARCHAR(20) DEFAULT '',
                stage VARCHAR(50) DEFAULT 'New',
                priority VARCHAR(20) DEFAULT 'Medium',
                value DECIMAL(10,2) DEFAULT 0,
                owner VARCHAR(255) DEFAULT '',
                notes TEXT,
                created_by INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS deals (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                contact VARCHAR(255) DEFAULT '',
                stage VARCHAR(50) DEFAULT 'New',
                value DECIMAL(10,2) DEFAULT 0,
                close_date DATE DEFAULT NULL,
                probability INT DEFAULT 50,
                notes TEXT,
                created_by INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                due_date DATE DEFAULT NULL,
                priority VARCHAR(20) DEFAULT 'Medium',
                owner VARCHAR(255) DEFAULT '',
                related_to VARCHAR(255) DEFAULT '',
                done TINYINT DEFAULT 0,
                created_by INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS calls (
                id INT AUTO_INCREMENT PRIMARY KEY,
                contact_name VARCHAR(255) NOT NULL,
                phone VARCHAR(20) DEFAULT '',
                call_type VARCHAR(20) DEFAULT 'Outbound',
                duration INT DEFAULT 0,
                agent VARCHAR(255) DEFAULT '',
                notes TEXT,
                call_date DATE DEFAULT NULL,
                created_by INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INT AUTO_INCREMENT PRIMARY KEY,
                client VARCHAR(255) NOT NULL,
                amount DECIMAL(10,2) DEFAULT 0,
                status VARCHAR(20) DEFAULT 'Pending',
                due_date DATE DEFAULT NULL,
                description TEXT,
                created_by INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                industry VARCHAR(100) DEFAULT '',
                website VARCHAR(255) DEFAULT '',
                phone VARCHAR(20) DEFAULT '',
                created_by INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                event_date DATE NOT NULL,
                event_type VARCHAR(50) DEFAULT 'Meeting',
                created_by INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                date DATE NOT NULL,
                status VARCHAR(20) DEFAULT 'Absent',
                checkin_time TIME DEFAULT NULL,
                checkout_time TIME DEFAULT NULL,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_user_date (user_id, date),
                INDEX idx_user_date (user_id, date),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """)
            conn.commit()

            # Seed only if empty
            cur.execute("SELECT COUNT(*) as c FROM users")
            if cur.fetchone()['c'] == 0:
                seed_data(cur)
            
            # Seed attendance data for existing users (last 10 days)
            # Seed attendance data only if no data exists
            if qry("SELECT COUNT(*) as c FROM attendance", one=True)['c'] == 0:
                users = rows(qry("SELECT id FROM users"))
                last_date = date.today() - timedelta(days=9)
                for user in users:
                    for i in range(10):
                        att_date = last_date + timedelta(days=i)
                        status = 'Present' if i % 3 != 0 else 'Absent'
                        checkin = f"{9 + (i%3):02d}:00:00" if status == 'Present' else None
                        checkout = f"{18 + (i%3):02d}:00:00" if status == 'Present' else None
                        cur.execute("""
                            INSERT IGNORE INTO attendance (user_id, date, status, checkin_time, checkout_time)
                            VALUES (%s, %s, %s, %s, %s)
                        """, (user['id'], att_date.isoformat(), status, checkin, checkout))
            conn.commit()
    finally:
        conn.close()

def seed_data(cur):
    cur.execute(f"""
    INSERT INTO users (name,username,email,phone,password,role,dept,color)
    VALUES ('Jeevanantham Venkatesan','jv_admin','jv@makjuz.com','+91 98765 43210','{hp("admin123")}','Admin','Finance','#6366f1');
    """)
    cur.execute(f"""
    INSERT INTO users (name,username,email,phone,password,role,dept,color)
    VALUES ('Evelyn K','evelyn_mgr','evelyn@makjuz.com','+91 98001 11111','{hp("pass123")}','Manager','Finance','#e11d48');
    """)
    cur.execute(f"""
    INSERT INTO users (name,username,email,phone,password,role,dept,color)
    VALUES ('Bruce John','bruce_se','bruce@makjuz.com','+91 98002 22222','{hp("pass123")}','Sales Executive','Sales','#0891b2');
    """)
    cur.execute(f"""
    INSERT INTO users (name,username,email,phone,password,role,dept,color)
    VALUES ('Rekha Suresh','rekha_an','rekha@makjuz.com','+91 98003 33333','{hp("pass123")}','Analyst','Finance','#d97706');
    """)

    cur.execute("""
    INSERT INTO contacts (first_name,last_name,email,phone,company,status)
    VALUES ('Ramesh','Kumar','ramesh@infosys.com','+91 98100 11111','Infosys Ltd.','Active');
    """)
    cur.execute("""
    INSERT INTO contacts (first_name,last_name,email,phone,company,status)
    VALUES ('Priya','Sharma','priya@tcs.com','+91 98100 22222','TCS Finance','Active');
    """)
    cur.execute("""
    INSERT INTO contacts (first_name,last_name,email,phone,company,status)
    VALUES ('Anitha','Rao','anitha@cognizant.com','+91 98100 44444','Cognizant','Active');
    """)
    cur.execute("""
    INSERT INTO contacts (first_name,last_name,email,phone,company,status)
    VALUES ('Vijay','Mohan','vijay@hcl.com','+91 98100 55555','HCL Tech','Inactive');
    """)
    cur.execute("""
    INSERT INTO contacts (first_name,last_name,email,phone,company,status)
    VALUES ('Suresh','Babu','suresh@wipro.com','+91 98100 33333','Wipro Corp','Active');
    """)

    cur.execute("""
    INSERT INTO leads (name,company,email,phone,stage,priority,value,owner)
    VALUES ('Ramesh Kumar','Infosys Ltd.','ramesh@infosys.com','+91 98100 11111','Qualified','High',420000,'Jeevanantham Venkatesan');
    """)
    cur.execute("""
    INSERT INTO leads (name,company,email,phone,stage,priority,value,owner)
    VALUES ('Priya Sharma','TCS Finance','priya@tcs.com','+91 98100 22222','Proposal','Medium',280000,'Evelyn K');
    """)
    cur.execute("""
    INSERT INTO leads (name,company,email,phone,stage,priority,value,owner)
    VALUES ('Suresh Babu','Wipro Corp','suresh@wipro.com','+91 98100 33333','New','Low',150000,'Bruce John');
    """)
    cur.execute("""
    INSERT INTO leads (name,company,email,phone,stage,priority,value,owner)
    VALUES ('Anitha Rao','Cognizant','anitha@cognizant.com','+91 98100 44444','Negotiation','High',760000,'Jeevanantham Venkatesan');
    """)
    cur.execute("""
    INSERT INTO leads (name,company,email,phone,stage,priority,value,owner)
    VALUES ('Vijay Mohan','HCL Tech','vijay@hcl.com','+91 98100 55555','Closed Won','Low',340000,'Evelyn K');
    """)

    cur.execute("""
    INSERT INTO deals (name,contact,stage,value,close_date,probability)
    VALUES ('Infosys ERP Suite','Ramesh Kumar','Qualified',420000,'2026-04-15',70);
    """)
    cur.execute("""
    INSERT INTO deals (name,contact,stage,value,close_date,probability)
    VALUES ('TCS Analytics Platform','Priya Sharma','Proposal',280000,'2026-04-30',50);
    """)
    cur.execute("""
    INSERT INTO deals (name,contact,stage,value,close_date,probability)
    VALUES ('Cognizant CRM Setup','Anitha Rao','Negotiation',760000,'2026-03-31',85);
    """)
    cur.execute("""
    INSERT INTO deals (name,contact,stage,value,close_date,probability)
    VALUES ('HCL Data Migration','Vijay Mohan','Closed Won',340000,'2026-03-10',100);
    """)

    cur.execute("""
    INSERT INTO tasks (title,due_date,priority,owner,related_to,done)
    VALUES ('Follow up with Suresh Babu','2026-03-22','High','Jeevanantham Venkatesan','Suresh Babu',1);
    """)
    cur.execute("""
    INSERT INTO tasks (title,due_date,priority,owner,related_to,done)
    VALUES ('Send revised quote to Anitha Rao','2026-03-24','High','Evelyn K','Anitha Rao',0);
    """)
    cur.execute("""
    INSERT INTO tasks (title,due_date,priority,owner,related_to,done)
    VALUES ('Schedule onboarding for Vijay','2026-03-26','Medium','Bruce John','Vijay Mohan',0);
    """)
    cur.execute("""
    INSERT INTO tasks (title,due_date,priority,owner,related_to,done)
    VALUES ('Prepare Q2 pipeline report','2026-03-28','Low','Jeevanantham Venkatesan','',0);
    """)
    cur.execute("""
    INSERT INTO tasks (title,due_date,priority,owner,related_to,done)
    VALUES ('Call Ramesh about renewal','2026-03-30','High','Jeevanantham Venkatesan','Ramesh Kumar',0);
    """)

    cur.execute("""
    INSERT INTO calls (contact_name,phone,call_type,duration,agent,notes,call_date)
    VALUES ('Ramesh Kumar','+91 98100 11111','Outbound',24,'Jeevanantham Venkatesan','Discussed contract renewal','2026-03-23');
    """)
    cur.execute("""
    INSERT INTO calls (contact_name,phone,call_type,duration,agent,notes,call_date)
    VALUES ('Priya Sharma','+91 98100 22222','Inbound',15,'Evelyn K','Follow up on proposal','2026-03-22');
    """)
    cur.execute("""
    INSERT INTO calls (contact_name,phone,call_type,duration,agent,notes,call_date)
    VALUES ('Anitha Rao','+91 98100 44444','Outbound',32,'Jeevanantham Venkatesan','Negotiation details','2026-03-21');
    """)
    cur.execute("""
    INSERT INTO calls (contact_name,phone,call_type,duration,agent,notes,call_date)
    VALUES ('Suresh Babu','+91 98100 33333','Missed',0,'Bruce John','Will call back','2026-03-20');
    """)
    cur.execute("""
    INSERT INTO calls (contact_name,phone,call_type,duration,agent,notes,call_date)
    VALUES ('Vijay Mohan','+91 98100 55555','Outbound',18,'Evelyn K','Onboarding schedule','2026-03-23');
    """)
    cur.execute("""
    INSERT INTO calls (contact_name,phone,call_type,duration,agent,notes,call_date)
    VALUES ('Ramesh Kumar','+91 98100 11111','Inbound',41,'Jeevanantham Venkatesan','Signed contract discussion','2026-03-19');
    """)

    cur.execute("""
    INSERT INTO invoices (client,amount,status,due_date,description)
    VALUES ('HCL Tech',340000,'Paid','2026-03-15','HCL Data Migration Project');
    """)
    cur.execute("""
    INSERT INTO invoices (client,amount,status,due_date,description)
    VALUES ('Infosys Ltd.',210000,'Pending','2026-04-10','ERP Module - Phase 1');
    """)
    cur.execute("""
    INSERT INTO invoices (client,amount,status,due_date,description)
    VALUES ('Cognizant',180000,'Overdue','2026-03-10','CRM Platform Setup');
    """)
    cur.execute("""
    INSERT INTO invoices (client,amount,status,due_date,description)
    VALUES ('TCS Finance',95000,'Pending','2026-04-20','Analytics Dashboard');
    """)

    cur.execute("""
    INSERT INTO companies (name,industry,website,phone)
    VALUES ('Infosys Ltd.','IT Services','infosys.com','+91 80 2852 0261');
    """)
    cur.execute("""
    INSERT INTO companies (name,industry,website,phone)
    VALUES ('TCS Finance','Financial IT','tcs.com','+91 22 6778 9999');
    """)
    cur.execute("""
    INSERT INTO companies (name,industry,website,phone)
    VALUES ('Wipro Corp','IT Services','wipro.com','+91 80 2844 0011');
    """)
    cur.execute("""
    INSERT INTO companies (name,industry,website,phone)
    VALUES ('HCL Tech','IT Services','hcltech.com','+91 120 676 7676');
    """)
    cur.execute("""
    INSERT INTO companies (name,industry,website,phone)
    VALUES ('Cognizant','Consulting','cognizant.com','+91 44 4209 6000');
    """)

    cur.execute("""
    INSERT INTO events (title,event_date,event_type)
    VALUES ('Q1 Review Meeting','2026-03-23','Meeting');
    """)
    cur.execute("""
    INSERT INTO events (title,event_date,event_type)
    VALUES ('Anitha Demo Call','2026-03-25','Call');
    """)
    cur.execute("""
    INSERT INTO events (title,event_date,event_type)
    VALUES ('Team Standup','2026-03-24','Meeting');
    """)
    cur.execute("""
    INSERT INTO events (title,event_date,event_type)
    VALUES ('Ramesh Follow-up','2026-03-27','Follow-up');
    """)
    cur.execute("""
    INSERT INTO events (title,event_date,event_type)
    VALUES ('Product Demo - TCS','2026-03-29','Demo');
    """)

# ══════════════════════════════════════════════
#  AUTH DECORATOR
# ══════════════════════════════════════════════
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('user_role') != 'Admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated

# ══════════════════════════════════════════════
#  AUTH ROUTES
# ══════════════════════════════════════════════
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = qry("SELECT * FROM users WHERE username=? AND status='Active'", (username,), one=True)
        if user and user['password'] == hp(password):
            session.permanent = True
            session['user_id']    = user['id']
            session['user_name']  = user['name']
            session['user_role']  = user['role']
            session['user_color'] = user['color']
            return redirect(url_for('index'))
        error = 'Invalid username or password. Please try again.'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ══════════════════════════════════════════════
#  MAIN PAGE
# ══════════════════════════════════════════════
@app.route('/')
@login_required
def index():
    name = session.get('user_name', 'User')
    initials = ''.join(w[0] for w in name.split()[:2]).upper()
    return render_template('index.html',
        user_name=name,
        user_role=session.get('user_role', ''),
        user_color=session.get('user_color', '#6366f1'),
        user_initials=initials,
        session_user_id=session['user_id']
    )

# ══════════════════════════════════════════════
#  DASHBOARD API
# ══════════════════════════════════════════════
@app.route('/api/dashboard')
@login_required
def api_dashboard():
    today = date.today().isoformat()
    data = {
        'contacts':     qry("SELECT COUNT(*) as c FROM contacts", one=True)['c'],
        'total_leads':  qry("SELECT COUNT(*) as c FROM leads", one=True)['c'],
        'open_leads':   qry("SELECT COUNT(*) as c FROM leads WHERE stage NOT IN ('Closed Won','Closed Lost')", one=True)['c'],
        'total_deals':  qry("SELECT COUNT(*) as c FROM deals", one=True)['c'],
        'active_deals': qry("SELECT COUNT(*) as c FROM deals WHERE stage NOT IN ('Closed Won','Closed Lost')", one=True)['c'],
        'won_revenue':  qry("SELECT COALESCE(SUM(value),0) as s FROM deals WHERE stage='Closed Won'", one=True)['s'],
        'pipeline':     qry("SELECT COALESCE(SUM(value),0) as s FROM deals WHERE stage NOT IN ('Closed Won','Closed Lost')", one=True)['s'],
        'total_calls':  qry("SELECT COUNT(*) as c FROM calls", one=True)['c'],
        'today_calls':  qry("SELECT COUNT(*) as c FROM calls WHERE call_date=?", (today,), one=True)['c'],
        'total_duration': qry("SELECT COALESCE(SUM(duration),0) as s FROM calls", one=True)['s'],
        'pending_tasks':  qry("SELECT COUNT(*) as c FROM tasks WHERE done=0", one=True)['c'],
        'total_tasks':    qry("SELECT COUNT(*) as c FROM tasks", one=True)['c'],
        'today_present':  qry("SELECT COUNT(*) as c FROM attendance a JOIN users u ON a.user_id=u.id WHERE a.date=? AND a.status='Present'", (today,), one=True)['c'],
        'today_total':    qry("SELECT COUNT(DISTINCT u.id) as c FROM users u LEFT JOIN attendance a ON u.id=a.user_id AND a.date=?", (today,), one=True)['c'],
        'monthly_present_pct': round(qry("""
            SELECT ROUND(AVG(CASE WHEN status='Present' THEN 100.0 ELSE 0 END),1) as p 
            FROM attendance WHERE date >= DATE_SUB(?, INTERVAL 30 DAY)
        """, (today,), one=True)['p'] or 0, 1),
    }
    # Pipeline stages
    stages = []
    for s in ['New','Qualified','Proposal','Negotiation','Closed Won']:
        r = qry("SELECT COUNT(*) as c, COALESCE(SUM(value),0) as v FROM leads WHERE stage=?", (s,), one=True)
        stages.append({'stage': s, 'count': r['c'], 'value': r['v']})
    data['pipeline_stages'] = stages

    # Recent leads
    data['recent_leads'] = rows(qry("SELECT * FROM leads ORDER BY id DESC LIMIT 6"))
    # Pending tasks
    data['recent_tasks'] = rows(qry("SELECT * FROM tasks WHERE done=0 ORDER BY due_date LIMIT 5"))
    # Team members
    data['team'] = rows(qry("SELECT id,name,role,color,dept FROM users WHERE status='Active' LIMIT 6"))
    return jsonify(data)

# ══════════════════════════════════════════════
#  CONTACTS
# ══════════════════════════════════════════════
@app.route('/api/contacts', methods=['GET'])
@login_required
def api_contacts():
    q = request.args.get('q', '')
    status = request.args.get('status', '')
    sql = "SELECT * FROM contacts WHERE 1=1"
    args = []
    if q:
        sql += " AND (first_name||' '||last_name||email||company||phone LIKE ?)"
        args.append(f'%{q}%')
    if status:
        sql += " AND status=?"
        args.append(status)
    sql += " ORDER BY id DESC"
    return jsonify(rows(qry(sql, args)))

@app.route('/api/contacts', methods=['POST'])
@login_required
def api_add_contact():
    d = request.json
    if not d.get('first_name') or not d.get('last_name'):
        return jsonify({'error': 'First name and last name are required'}), 400
    lid = run(
        "INSERT INTO contacts (first_name,last_name,email,phone,company,status,notes,created_by) VALUES (?,?,?,?,?,?,?,?)",
        (d['first_name'], d['last_name'], d.get('email',''), d.get('phone',''),
         d.get('company',''), d.get('status','Active'), d.get('notes',''), session['user_id'])
    )
    return jsonify({'id': lid, 'message': 'Contact added successfully!'})

@app.route('/api/contacts/<int:cid>', methods=['DELETE'])
@login_required
def api_del_contact(cid):
    run("DELETE FROM contacts WHERE id=?", (cid,))
    return jsonify({'message': 'Contact deleted'})

# ══════════════════════════════════════════════
#  LEADS
# ══════════════════════════════════════════════
@app.route('/api/leads', methods=['GET'])
@login_required
def api_leads():
    q = request.args.get('q', '')
    stage = request.args.get('stage', '')
    priority = request.args.get('priority', '')
    sql = "SELECT * FROM leads WHERE 1=1"
    args = []
    if q:
        sql += " AND (name||company||email||phone LIKE ?)"
        args.append(f'%{q}%')
    if stage:
        sql += " AND stage=?"
        args.append(stage)
    if priority:
        sql += " AND priority=?"
        args.append(priority)
    sql += " ORDER BY id DESC"
    return jsonify(rows(qry(sql, args)))

@app.route('/api/leads', methods=['POST'])
@login_required
def api_add_lead():
    d = request.json
    if not d.get('name'):
        return jsonify({'error': 'Lead name is required'}), 400
    lid = run(
        "INSERT INTO leads (name,company,email,phone,stage,priority,value,owner,notes,created_by) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (d['name'], d.get('company',''), d.get('email',''), d.get('phone',''),
         d.get('stage','New'), d.get('priority','Medium'), float(d.get('value',0) or 0),
         d.get('owner',''), d.get('notes',''), session['user_id'])
    )
    return jsonify({'id': lid, 'message': 'Lead added successfully!'})

@app.route('/api/leads/<int:lid>', methods=['DELETE'])
@login_required
def api_del_lead(lid):
    run("DELETE FROM leads WHERE id=?", (lid,))
    return jsonify({'message': 'Lead deleted'})

@app.route('/api/leads/<int:lid>/convert', methods=['POST'])
@login_required
def api_convert_lead(lid):
    lead = qry("SELECT * FROM leads WHERE id=?", (lid,), one=True)
    if not lead:
        return jsonify({'error': 'Lead not found'}), 404
    did = run(
        "INSERT INTO deals (name,contact,stage,value,probability,created_by) VALUES (?,?,?,?,?,?)",
        (lead['name'] + ' Deal', lead['name'], 'Qualified', lead['value'], 60, session['user_id'])
    )
    run("UPDATE leads SET stage='Closed Won' WHERE id=?", (lid,))
    return jsonify({'id': did, 'message': f'Lead converted to Deal #{did}!'})

# ══════════════════════════════════════════════
#  DEALS
# ══════════════════════════════════════════════
@app.route('/api/deals', methods=['GET'])
@login_required
def api_deals():
    q = request.args.get('q', '')
    stage = request.args.get('stage', '')
    sql = "SELECT * FROM deals WHERE 1=1"
    args = []
    if q:
        sql += " AND (name||contact||stage LIKE ?)"
        args.append(f'%{q}%')
    if stage:
        sql += " AND stage=?"
        args.append(stage)
    sql += " ORDER BY id DESC"
    return jsonify(rows(qry(sql, args)))

@app.route('/api/deals', methods=['POST'])
@login_required
def api_add_deal():
    d = request.json
    if not d.get('name'):
        return jsonify({'error': 'Deal name is required'}), 400
    lid = run(
        "INSERT INTO deals (name,contact,stage,value,close_date,probability,notes,created_by) VALUES (?,?,?,?,?,?,?,?)",
        (d['name'], d.get('contact',''), d.get('stage','New'),
         float(d.get('value',0) or 0), d.get('close_date',''),
         int(d.get('probability',50) or 50), d.get('notes',''), session['user_id'])
    )
    return jsonify({'id': lid, 'message': 'Deal added successfully!'})

@app.route('/api/deals/<int:did>', methods=['DELETE'])
@login_required
def api_del_deal(did):
    run("DELETE FROM deals WHERE id=?", (did,))
    return jsonify({'message': 'Deal deleted'})

@app.route('/api/deals/<int:did>/next-stage', methods=['POST'])
@login_required
def api_next_stage(did):
    deal = qry("SELECT * FROM deals WHERE id=?", (did,), one=True)
    if not deal:
        return jsonify({'error': 'Deal not found'}), 404
    stages = ['New','Qualified','Proposal','Negotiation','Closed Won','Closed Lost']
    idx = stages.index(deal['stage']) if deal['stage'] in stages else 0
    next_s = stages[(idx + 1) % len(stages)]
    run("UPDATE deals SET stage=? WHERE id=?", (next_s, did))
    return jsonify({'stage': next_s, 'message': f'Moved to {next_s}'})

# ══════════════════════════════════════════════
#  TASKS
# ══════════════════════════════════════════════
@app.route('/api/tasks', methods=['GET'])
@login_required
def api_tasks():
    flt = request.args.get('filter', 'all')
    today = date.today().isoformat()
    sql = "SELECT * FROM tasks WHERE 1=1"
    if flt == 'pending':
        sql += " AND done=0"
    elif flt == 'done':
        sql += " AND done=1"
    elif flt == 'overdue':
        sql += f" AND done=0 AND due_date!='' AND due_date < '{today}'"
    sql += " ORDER BY due_date ASC, id DESC"
    return jsonify(rows(qry(sql)))

@app.route('/api/tasks', methods=['POST'])
@login_required
def api_add_task():
    d = request.json
    if not d.get('title'):
        return jsonify({'error': 'Task title is required'}), 400
    lid = run(
        "INSERT INTO tasks (title,due_date,priority,owner,related_to,done,created_by) VALUES (?,?,?,?,?,0,?)",
        (d['title'], d.get('due_date',''), d.get('priority','Medium'),
         d.get('owner',''), d.get('related_to',''), session['user_id'])
    )
    return jsonify({'id': lid, 'message': 'Task added!'})

@app.route('/api/tasks/<int:tid>/toggle', methods=['POST'])
@login_required
def api_toggle_task(tid):
    task = qry("SELECT done FROM tasks WHERE id=?", (tid,), one=True)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    new_done = 0 if task['done'] else 1
    run("UPDATE tasks SET done=? WHERE id=?", (new_done, tid))
    return jsonify({'done': new_done})

@app.route('/api/tasks/<int:tid>', methods=['DELETE'])
@login_required
def api_del_task(tid):
    run("DELETE FROM tasks WHERE id=?", (tid,))
    return jsonify({'message': 'Task deleted'})

# ══════════════════════════════════════════════
#  CALLS
# ══════════════════════════════════════════════
@app.route('/api/calls', methods=['GET'])
@login_required
def api_calls():
    q     = request.args.get('q', '')
    ctype = request.args.get('type', '')
    agent = request.args.get('agent', '')
    sql   = "SELECT * FROM calls WHERE 1=1"
    args  = []
    if q:
        sql += " AND (contact_name||phone||agent||call_type LIKE ?)"
        args.append(f'%{q}%')
    if ctype:
        sql += " AND call_type=?"
        args.append(ctype)
    if agent:
        sql += " AND agent=?"
        args.append(agent)
    sql += " ORDER BY id DESC"
    call_rows = rows(qry(sql, args))

    today = date.today().isoformat()
    total     = qry("SELECT COUNT(*) as c FROM calls", one=True)['c']
    tot_dur   = qry("SELECT COALESCE(SUM(duration),0) as s FROM calls", one=True)['s']
    avg_dur   = round(tot_dur / total) if total else 0
    today_cnt = qry("SELECT COUNT(*) as c FROM calls WHERE call_date=?", (today,), one=True)['c']
    outbound  = qry("SELECT COUNT(*) as c FROM calls WHERE call_type='Outbound'", one=True)['c']
    inbound   = qry("SELECT COUNT(*) as c FROM calls WHERE call_type='Inbound'", one=True)['c']
    missed    = qry("SELECT COUNT(*) as c FROM calls WHERE call_type='Missed'", one=True)['c']

    agent_rows = qry("SELECT agent, COUNT(*) as cnt, COALESCE(SUM(duration),0) as dur FROM calls WHERE agent!='' GROUP BY agent ORDER BY cnt DESC")
    all_agents = [r['agent'] for r in qry("SELECT DISTINCT agent FROM calls WHERE agent!='' ORDER BY agent")]

    return jsonify({
        'calls': call_rows,
        'stats': {
            'total': total, 'total_duration': tot_dur, 'avg_duration': avg_dur,
            'today': today_cnt, 'outbound': outbound, 'inbound': inbound, 'missed': missed
        },
        'agents_data': [{'agent': r['agent'], 'count': r['cnt'], 'duration': r['dur']} for r in agent_rows],
        'all_agents': all_agents
    })

@app.route('/api/calls', methods=['POST'])
@login_required
def api_add_call():
    d = request.json
    if not d.get('contact_name'):
        return jsonify({'error': 'Contact name is required'}), 400
    dur = int(d.get('duration', 0) or 0)
    lid = run(
        "INSERT INTO calls (contact_name,phone,call_type,duration,agent,notes,call_date,created_by) VALUES (?,?,?,?,?,?,?,?)",
        (d['contact_name'], d.get('phone',''), d.get('call_type','Outbound'),
         dur, d.get('agent',''), d.get('notes',''),
         d.get('call_date') or today_str(), session['user_id'])
    )
    return jsonify({'id': lid, 'message': f'Call logged! Duration: {fmt_dur(dur)}'})

@app.route('/api/calls/<int:cid>', methods=['DELETE'])
@login_required
def api_del_call(cid):
    run("DELETE FROM calls WHERE id=?", (cid,))
    return jsonify({'message': 'Call deleted'})

# ══════════════════════════════════════════════
#  INVOICES
# ══════════════════════════════════════════════
@app.route('/api/invoices', methods=['GET'])
@login_required
def api_invoices():
    return jsonify(rows(qry("SELECT * FROM invoices ORDER BY id DESC")))

@app.route('/api/invoices', methods=['POST'])
@login_required
def api_add_invoice():
    d = request.json
    if not d.get('client'):
        return jsonify({'error': 'Client name is required'}), 400
    lid = run(
        "INSERT INTO invoices (client,amount,status,due_date,description,created_by) VALUES (?,?,?,?,?,?)",
        (d['client'], float(d.get('amount', 0) or 0), d.get('status','Pending'),
         d.get('due_date',''), d.get('description',''), session['user_id'])
    )
    return jsonify({'id': lid, 'message': 'Invoice created!'})

@app.route('/api/invoices/<int:iid>/pay', methods=['POST'])
@login_required
def api_pay_invoice(iid):
    run("UPDATE invoices SET status='Paid' WHERE id=?", (iid,))
    return jsonify({'message': 'Invoice marked as Paid!'})

@app.route('/api/invoices/<int:iid>', methods=['DELETE'])
@login_required
def api_del_invoice(iid):
    run("DELETE FROM invoices WHERE id=?", (iid,))
    return jsonify({'message': 'Invoice deleted'})

# ══════════════════════════════════════════════
#  COMPANIES
# ══════════════════════════════════════════════
@app.route('/api/companies', methods=['GET'])
@login_required
def api_companies():
    return jsonify(rows(qry("SELECT * FROM companies ORDER BY id DESC")))

@app.route('/api/companies', methods=['POST'])
@login_required
def api_add_company():
    d = request.json
    if not d.get('name'):
        return jsonify({'error': 'Company name is required'}), 400
    lid = run(
        "INSERT INTO companies (name,industry,website,phone,created_by) VALUES (?,?,?,?,?)",
        (d['name'], d.get('industry',''), d.get('website',''), d.get('phone',''), session['user_id'])
    )
    return jsonify({'id': lid, 'message': 'Company added!'})

@app.route('/api/companies/<int:cid>', methods=['DELETE'])
@login_required
def api_del_company(cid):
    run("DELETE FROM companies WHERE id=?", (cid,))
    return jsonify({'message': 'Company deleted'})

# ══════════════════════════════════════════════
#  USERS
# ══════════════════════════════════════════════
@app.route('/api/users', methods=['GET'])
@login_required
def api_users():
    user_rows = rows(qry("SELECT id,name,username,email,phone,role,dept,status,color,created_at FROM users ORDER BY id"))
    for u in user_rows:
        u['leads']         = qry("SELECT COUNT(*) as c FROM leads WHERE owner=?", (u['name'],), one=True)['c']
        u['calls']         = qry("SELECT COUNT(*) as c FROM calls WHERE agent=?", (u['name'],), one=True)['c']
        u['call_duration'] = qry("SELECT COALESCE(SUM(duration),0) as s FROM calls WHERE agent=?", (u['name'],), one=True)['s']
        u['tasks']         = qry("SELECT COUNT(*) as c FROM tasks WHERE owner=?", (u['name'],), one=True)['c']
        u['attendance_30d'] = qry("""
            SELECT COUNT(*) as c FROM attendance 
            WHERE user_id=%s AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY) AND status='Present'
        """, (u['id'],), one=True)['c']
        u['total_days_30d'] = qry("""
            SELECT COUNT(DISTINCT date) as c FROM attendance 
            WHERE user_id=%s AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """, (u['id'],), one=True)['c']
        u['present_pct'] = round((u['attendance_30d'] / max(u['total_days_30d'], 1)) * 100, 1)
    return jsonify(user_rows)

@app.route('/api/users', methods=['POST'])
@login_required
@admin_required
def api_add_user():
    d = request.json
    if not all([d.get('name'), d.get('username'), d.get('email')]):
        return jsonify({'error': 'Name, username and email are required'}), 400
    if not d.get('password') or len(d['password']) < 4:
        return jsonify({'error': 'Password must be at least 4 characters'}), 400
    if qry("SELECT id FROM users WHERE username=?", (d['username'],), one=True):
        return jsonify({'error': 'Username already exists'}), 400
    if qry("SELECT id FROM users WHERE email=?", (d['email'],), one=True):
        return jsonify({'error': 'Email already exists'}), 400
    colors = ['#6366f1','#e11d48','#0891b2','#d97706','#16a34a','#7c3aed','#db2777']
    count  = qry("SELECT COUNT(*) as c FROM users", one=True)['c']
    lid = run(
        "INSERT INTO users (name,username,email,phone,password,role,dept,status,color) VALUES (?,?,?,?,?,?,?,?,?)",
        (d['name'], d['username'], d['email'], d.get('phone',''),
         hp(d['password']), d.get('role','Sales Executive'),
         d.get('dept','Finance'), d.get('status','Active'),
         d.get('color', colors[count % len(colors)]))
    )
    return jsonify({'id': lid, 'message': f'User {d["name"]} added successfully!'})

@app.route('/api/users/<int:uid>/toggle', methods=['POST'])
@login_required
@admin_required
def api_toggle_user(uid):
    if uid == session['user_id']:
        return jsonify({'error': 'You cannot deactivate yourself'}), 400
    user = qry("SELECT status FROM users WHERE id=?", (uid,), one=True)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    new_status = 'Inactive' if user['status'] == 'Active' else 'Active'
    run("UPDATE users SET status=? WHERE id=?", (new_status, uid))
    return jsonify({'status': new_status})

@app.route('/api/users/<int:uid>', methods=['DELETE'])
@login_required
@admin_required
def api_del_user(uid):
    if uid == session['user_id']:
        return jsonify({'error': 'You cannot delete yourself'}), 400
    run("DELETE FROM users WHERE id=?", (uid,))
    return jsonify({'message': 'User removed'})

# ══════════════════════════════════════════════
#  EVENTS
# ══════════════════════════════════════════════
@app.route('/api/events', methods=['GET'])
@login_required
def api_events():
    return jsonify(rows(qry("SELECT * FROM events ORDER BY event_date")))

@app.route('/api/events', methods=['POST'])
@login_required
def api_add_event():
    d = request.json
    if not d.get('title') or not d.get('event_date'):
        return jsonify({'error': 'Title and date are required'}), 400
    lid = run(
        "INSERT INTO events (title,event_date,event_type,created_by) VALUES (?,?,?,?)",
        (d['title'], d['event_date'], d.get('event_type','Meeting'), session['user_id'])
    )
    return jsonify({'id': lid, 'message': 'Event added!'})

@app.route('/api/events/<int:eid>', methods=['DELETE'])
@login_required
def api_del_event(eid):
    run("DELETE FROM events WHERE id=?", (eid,))
    return jsonify({'message': 'Event deleted'})

# ══════════════════════════════════════════════
#  ATTENDANCE API
# ══════════════════════════════════════════════
@app.route('/api/attendance', methods=['GET'])
@login_required
def api_attendance():
    user_id = request.args.get('user_id', type=int) or None
    date_filter = request.args.get('date')  # YYYY-MM format
    status = request.args.get('status')
    sql = """
        SELECT a.*, u.name, u.color 
        FROM attendance a 
        JOIN users u ON a.user_id = u.id 
        WHERE 1=1
    """
    args = []
    if user_id:
        sql += " AND a.user_id = %s"
        args.append(user_id)
    if date_filter:
        sql += " AND DATE_FORMAT(a.date, '%Y-%m') = %s"
        args.append(date_filter)
    if status:
        sql += " AND a.status = %s"
        args.append(status)
    sql += " ORDER BY a.date DESC, a.user_id"
    rows_list = rows(qry(sql, args))
    # Convert datetime/timedelta to strings
    for row in rows_list:
        for k, v in row.items():
            if hasattr(v, 'isoformat'):
                row[k] = v.isoformat()
            elif isinstance(v, timedelta):
                row[k] = str(v)
    return jsonify(rows_list)

@app.route('/api/attendance', methods=['POST'])
@login_required
def api_add_attendance():
    d = request.json
    if not d.get('user_id') or not d.get('date'):
        return jsonify({'error': 'User ID and date required'}), 400
    
    # Upsert (INSERT or UPDATE on duplicate user+date)
    lid = run("""
        INSERT INTO attendance (user_id, date, status, checkin_time, checkout_time, notes)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE 
            status=VALUES(status),
            checkin_time=VALUES(checkin_time),
            checkout_time=VALUES(checkout_time),
            notes=VALUES(notes)
    """, (
        int(d['user_id']), d['date'], d.get('status', 'Absent'),
        d.get('checkin_time'), d.get('checkout_time'), d.get('notes', '')
    ))
    return jsonify({'id': lid, 'message': 'Attendance marked!'})

@app.route('/api/attendance/<int:aid>', methods=['DELETE'])
@login_required
def api_del_attendance(aid):
    run("DELETE FROM attendance WHERE id=%s", (aid,))
    return jsonify({'message': 'Attendance record deleted'})

# ══════════════════════════════════════════════
#  REPORTS
# ══════════════════════════════════════════════
@app.route('/api/reports')
@login_required
def api_reports():
    tot_leads  = qry("SELECT COUNT(*) as c FROM leads", one=True)['c']
    won_leads  = qry("SELECT COUNT(*) as c FROM leads WHERE stage='Closed Won'", one=True)['c']
    won_rev    = qry("SELECT COALESCE(SUM(value),0) as s FROM deals WHERE stage='Closed Won'", one=True)['s']
    conv       = round(won_leads / tot_leads * 100) if tot_leads else 0
    tot_dur    = qry("SELECT COALESCE(SUM(duration),0) as s FROM calls", one=True)['s']
    act_users  = qry("SELECT COUNT(*) as c FROM users WHERE status='Active'", one=True)['c']
    stages = []
    for s in ['New','Qualified','Proposal','Negotiation','Closed Won','Closed Lost']:
        r = qry("SELECT COUNT(*) as c FROM leads WHERE stage=?", (s,), one=True)
        stages.append({'stage': s, 'count': r['c']})
    agents = qry("SELECT agent, COUNT(*) as cnt, COALESCE(SUM(duration),0) as dur FROM calls WHERE agent!='' GROUP BY agent ORDER BY cnt DESC")
    monthly = []
    for m in range(1, 13):
        r = qry("SELECT COALESCE(SUM(value),0) as v FROM deals WHERE stage='Closed Won' AND MONTH(created_at)=?", (m,), one=True)
        monthly.append({'month': m, 'revenue': r['v']})
    return jsonify({
        'revenue': won_rev, 'conversion': conv,
        'call_time': tot_dur, 'active_users': act_users,
        'stages': stages, 'monthly': monthly,
        'agents': [{'agent': r['agent'], 'count': r['cnt'], 'duration': r['dur']} for r in agents]
    })

# ══════════════════════════════════════════════
#  PROFILE
# ══════════════════════════════════════════════
@app.route('/api/profile', methods=['GET'])
@login_required
def api_profile():
    uid  = session['user_id']
    user = qry("SELECT id,name,username,email,phone,role,dept,color FROM users WHERE id=?", (uid,), one=True)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    u = dict(user)
    u['leads']         = qry("SELECT COUNT(*) as c FROM leads WHERE owner=?", (u['name'],), one=True)['c']
    u['deals']         = qry("SELECT COUNT(*) as c FROM deals", one=True)['c']
    u['calls']         = qry("SELECT COUNT(*) as c FROM calls WHERE agent=?", (u['name'],), one=True)['c']
    u['call_duration'] = qry("SELECT COALESCE(SUM(duration),0) as s FROM calls WHERE agent=?", (u['name'],), one=True)['s']
    return jsonify(u)

@app.route('/api/profile', methods=['POST'])
@login_required
def api_update_profile():
    d   = request.json
    uid = session['user_id']
    run("UPDATE users SET name=?,email=?,phone=?,dept=?,role=? WHERE id=?",
        (d.get('name',''), d.get('email',''), d.get('phone',''),
         d.get('dept',''), d.get('role',''), uid))
    if d.get('password') and len(d['password']) >= 4:
        run("UPDATE users SET password=? WHERE id=?", (hp(d['password']), uid))
    session['user_name'] = d.get('name', session['user_name'])
    return jsonify({'message': 'Profile updated successfully!'})

# ══════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════
def today_str():
    return date.today().isoformat()

def fmt_dur(m):
    m = int(m or 0)
    if m >= 60:
        return f"{m//60}h {m%60}m"
    return f"{m}m"

# ══════════════════════════════════════════════
#  RUN
# ══════════════════════════════════════════════
if __name__ == '__main__':
    print("=" * 50)
    print("  Makjuz CRM — Starting...")
    print("=" * 50)
    init_db()
    print("  ✓ Database ready")
    print("  ✓ Open browser: http://localhost:5000")
    print("  ✓ Login: jv_admin / admin123")
    print("=" * 50)
    webbrowser.open('http://localhost:5000')
    app.run(debug=True, port=5000, host='0.0.0.0')
