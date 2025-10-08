import sqlite3
from flask import g

DATABASE = 'smax_training.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

def init_db(app):
    with app.app_context():
        db = get_db()
        # Create tables based on your ERD
        db.execute('''
            CREATE TABLE IF NOT EXISTS admin (
                adminID INTEGER PRIMARY KEY AUTOINCREMENT,
                adminUsername TEXT NOT NULL,
                adminPassword TEXT NOT NULL,
                adminEmail TEXT NOT NULL
            )
        ''')
        
        db.execute('''
            CREATE TABLE IF NOT EXISTS template (
                tempID INTEGER PRIMARY KEY AUTOINCREMENT,
                tempName TEXT NOT NULL,
                tempPrice REAL NOT NULL,
                tempLink TEXT NOT NULL
            )
        ''')
        
        # Update customer table to include companyName
        db.execute('''
            CREATE TABLE IF NOT EXISTS customer (
                custID INTEGER PRIMARY KEY AUTOINCREMENT,
                custName TEXT NOT NULL,
                custEmail TEXT NOT NULL,
                custPhoneNo TEXT NOT NULL
            )
        ''')
        
        db.execute('''
            CREATE TABLE IF NOT EXISTS custTemplate (
                custID INTEGER,
                tempID INTEGER,
                purchase_date DATE DEFAULT CURRENT_DATE,
                transaction_id TEXT,
                PRIMARY KEY (custID, tempID),
                FOREIGN KEY (custID) REFERENCES customer (custID),
                FOREIGN KEY (tempID) REFERENCES template (tempID)
            )
        ''')
        
        db.execute('''
            CREATE TABLE IF NOT EXISTS service (
                serviceID INTEGER PRIMARY KEY AUTOINCREMENT,
                serviceName TEXT NOT NULL
            )
        ''')
        
        # Update trainee table to include serviceID and trainingPreference
        db.execute('''
            CREATE TABLE IF NOT EXISTS trainee (
                traineeID INTEGER PRIMARY KEY AUTOINCREMENT,
                traineeName TEXT,
                traineeEmail TEXT,
                traineePhoneNo TEXT,
                serviceID INTEGER,
                companyName TEXT,
                registrationDate DATE DEFAULT CURRENT_DATE,
                trainingPreference TEXT,
                FOREIGN KEY (serviceID) REFERENCES service (serviceID)
            )
        ''')
        
        # Insert sample data
        # Check if templates already exist to avoid duplicates
        existing_templates = db.execute('SELECT COUNT(*) as count FROM template').fetchone()['count']
        existing_services = db.execute('SELECT COUNT(*) as count FROM service').fetchone()['count']
        
        if existing_templates == 0:
            # Insert sample templates
            sample_templates = [
                ('Basic Training', 49.99, '/template/1'),
                ('Advanced Certification', 99.99, '/template/2'),
                ('Corporate Workshop', 149.99, '/template/3'),
                ('Professional Development', 79.99, '/template/4'),
                ('Technical Skills Package', 129.99, '/template/5'),
                ('Leadership Program', 199.99, '/template/6') 
            ]
            
            for template in sample_templates:
                db.execute('INSERT INTO template (tempName, tempPrice, tempLink) VALUES (?, ?, ?)', template)
        
        if existing_services == 0:
            # Insert default services
            default_services = [
                'Payroll System',
                'Audit HR',
                'Employee Performance Management',
                'SME HR Management',
                'Develop SOP'
            ]
            
            for service in default_services:
                db.execute('INSERT INTO service (serviceName) VALUES (?)', (service,))
            
            db.commit()
        
        print("Database initialized successfully")

def query_db(query, args=(), one=False):
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

# Close database connection at the end of request
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()