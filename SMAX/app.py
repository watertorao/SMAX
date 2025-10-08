from flask import Flask, render_template, request, g, redirect, url_for, session, flash, jsonify
import database
import sqlite3
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'

# Initialize database
database.init_db(app)

def create_default_admin():
    """Create a default admin user if none exists"""
    try:
        db = database.get_db()
        admin_exists = db.execute('SELECT COUNT(*) as count FROM admin').fetchone()['count']
        
        if admin_exists == 0:
            hashed_password = generate_password_hash('admin123')
            db.execute(
                'INSERT INTO admin (adminUsername, adminPassword, adminEmail) VALUES (?, ?, ?)',
                ('admin', hashed_password, 'admin@smaxtraining.com')
            )
            db.commit()
            print("Default admin user created: username='admin', password='admin123'")
    except Exception as e:
        print(f"Error creating default admin: {e}")

@app.before_request
def before_request():
    database.get_db()
    create_default_admin()

@app.teardown_appcontext
def teardown_request(exception):
    database.close_connection(exception)

# Login routes
@app.route('/login')
def login_page():
    if 'admin_id' in session:
        return redirect(url_for('add_templates'))
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username')
    password = request.form.get('password')
    
    if not username or not password:
        flash('Please enter both username and password', 'error')
        return redirect(url_for('login_page'))
    
    admin = database.query_db(
        'SELECT * FROM admin WHERE adminUsername = ?', 
        [username], 
        one=True
    )
    
    if admin and check_password_hash(admin['adminPassword'], password):
        session['admin_id'] = admin['adminID']
        session['admin_username'] = admin['adminUsername']
        flash('Login successful!', 'success')
        return redirect(url_for('add_templates'))
    else:
        flash('Invalid username or password', 'error')
        return redirect(url_for('login_page'))
    

@app.route('/admin/add-services', methods=['GET', 'POST'])
def add_services():
    if 'admin_id' not in session:
        flash('Please log in to access the admin panel')
        return redirect(url_for('login_page'))
    
    if request.method == 'POST':
        service_name = request.form.get('service_name')
        if service_name:
            db = database.get_db()
            db.execute('INSERT INTO service (serviceName) VALUES (?)', (service_name,))
            db.commit()
            
            flash('Service added successfully!', 'success')
            return redirect(url_for('add_services'))
    
    # Get all existing services
    all_services = database.query_db('SELECT * FROM service')
    #services = database.query_db('SELECT * FROM service')  
    return render_template('add_services.html', all_services=all_services)

@app.route('/admin/delete-service/<int:service_id>')
def delete_service(service_id):
    if 'admin_id' not in session:
        flash('Please log in to access the admin panel')
        return redirect(url_for('login_page'))
    
    db = database.get_db()
    db.execute('DELETE FROM service WHERE serviceID = ?', (service_id,))
    db.commit()
    flash('Service deleted successfully!', 'error')
    return redirect(url_for('add_services'))

@app.route('/admin/add-templates', methods=['GET', 'POST'])
def add_templates():
    if 'admin_id' not in session:
        flash('Please log in to access the admin panel')
        return redirect(url_for('login_page'))
    
    print("DEBUG: Entering add_templates route")  # Debug line
    
    if request.method == 'POST':
        template_id = request.form.get('template_id')
        template_name = request.form.get('template_name')
        template_price = request.form.get('template_price')
        
        print(f"DEBUG: Form data received - ID: {template_id}, Name: {template_name}, Price: {template_price}")  # Debug line
        
        # Add a default template link since your database requires it
        template_link = f"/template/{template_id}" if template_id else "/template/default"
        
        if template_id and template_name and template_price:
            db = database.get_db()
            try:
                print(f"DEBUG: Attempting to insert template ID: {template_id}")  # Debug line
                
                # Check if template ID already exists
                existing_template = db.execute(
                    'SELECT * FROM template WHERE tempID = ?', 
                    (template_id,)
                ).fetchone()
                
                if existing_template:
                    print(f"DEBUG: Template ID {template_id} already exists")  # Debug line
                    flash('Template ID already exists! Please use a different ID.', 'error')
                    return redirect(url_for('add_templates'))
                
                # Insert new template with ALL 4 columns that your database expects
                db.execute(
                    'INSERT INTO template (tempID, tempName, tempPrice, tempLink) VALUES (?, ?, ?, ?)', 
                    (int(template_id), template_name, float(template_price), template_link)
                )
                db.commit()
                print(f"DEBUG: Template {template_id} inserted successfully!")  # Debug line
                flash('Template added successfully!', 'success')
                return redirect(url_for('add_templates'))
                
            except Exception as e:
                print(f"DEBUG: Error adding template: {str(e)}")  # Debug line
                flash(f'Error adding template: {str(e)}', 'error')
                return redirect(url_for('add_templates'))
        else:
            print("DEBUG: Missing form fields")  # Debug line
            flash('Please fill in all required fields!', 'error')
            return redirect(url_for('add_templates'))
    
    # Get all existing templates
    all_templates = database.query_db('SELECT * FROM template ORDER BY tempID')
    print(f"DEBUG: Loaded {len(all_templates)} templates")  # Debug line
    for template in all_templates:
        print(f"DEBUG: Template - ID: {template['tempID']}, Name: {template['tempName']}")  # Debug line
    
    return render_template('add_templates.html', all_templates=all_templates)
    

@app.route('/admin/modify-templates', methods=['GET', 'POST'])
def modify_templates():
    if 'admin_id' not in session:
        flash('Please log in to access the admin panel')
        return redirect(url_for('login_page'))
    
    if request.method == 'POST':
        template_id = request.form.get('template_id')
        template_name = request.form.get('template_name')
        template_price = request.form.get('template_price')
        
        if template_id and template_name and template_price:
            db = database.get_db()
            try:
                # Update existing template - keep the existing tempLink
                db.execute(
                    'UPDATE template SET tempName = ?, tempPrice = ? WHERE tempID = ?', 
                    (template_name, float(template_price), template_id)
                )
                db.commit()
                flash('Template updated successfully!', 'success')
                return redirect(url_for('modify_templates'))
            except Exception as e:
                flash(f'Error updating template: {str(e)}', 'error')
    
    # Get all existing templates
    all_templates = database.query_db('SELECT * FROM template')
    return render_template('modify_templates.html', all_templates=all_templates)

@app.route('/admin/delete-template', methods=['POST'])
def delete_template():
    if 'admin_id' not in session:
        flash('Please log in to access the admin panel')
        return redirect(url_for('login_page'))
    
    template_id = request.form.get('template_id')
    print(f"DEBUG: Attempting to delete template ID: {template_id}")  # Add this
    
    try:
        # Delete from database
        db = database.get_db()
        result = db.execute('DELETE FROM template WHERE tempID = ?', (template_id,))
        db.commit()
        
        # Check if any row was actually deleted
        if result.rowcount > 0:
            print(f"DEBUG: Successfully deleted template {template_id}")  # Add this
            flash(f'Template deleted successfully!', 'error')
        else:
            print(f"DEBUG: No template found with ID: {template_id}")  # Add this
            flash(f'Template not found!', 'error')
            
    except Exception as e:
        print(f"DEBUG: Error deleting template: {str(e)}")  # Add this
        flash(f'Error deleting template: {str(e)}', 'error')
    
    return redirect(url_for('modify_templates'))


@app.route('/admin/edit-template/<template_id>')
def edit_template(template_id):
    if 'admin_id' not in session:
        flash('Please log in to access the admin panel')
        return redirect(url_for('login_page'))
    
    # Get the template details
    template = database.query_db(
        'SELECT * FROM template WHERE tempID = ?', 
        [template_id], 
        one=True
    )
    
    if template:
        all_templates = database.query_db('SELECT * FROM template')
        return render_template('modify_templates.html', 
                             all_templates=all_templates, 
                             edit_template=template)
    else:
        flash('Template not found!')
        return redirect(url_for('modify_templates'))
    
@app.route('/debug-templates')
def debug_templates():
    if 'admin_id' not in session:
        return "Please log in first"
    
    db = database.get_db()
    templates = db.execute('SELECT * FROM template').fetchall()
    
    result = f"Total templates: {len(templates)}<br><br>"
    for template in templates:
        result += f"ID: {template['tempID']}, Name: {template['tempName']}, Price: {template['tempPrice']}, Link: {template['tempLink']}<br>"
    
    return result


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully!', 'logout_success')  # Added category
    return redirect(url_for('index'))

@app.route('/registration')
def registration():
    # Get services for the dropdown
    services = database.query_db('SELECT * FROM service')
    return render_template('registration.html', services=services)

# CORRECTED: Single process_registration route
@app.route('/process-registration', methods=['POST'])
def process_registration():
    import time
    max_retries = 3
    retry_delay = 1  # seconds
    
    for attempt in range(max_retries):
        try:
            fullName = request.form.get('fullName')
            email = request.form.get('email')
            phone = request.form.get('phone')
            services = request.form.get('services')
            company = request.form.get('company')
            trainingPreference = request.form.get('trainingPreference')
            
            print(f"DEBUG: Registration data - {fullName}, {email}, {phone}, {services}, {company}, {trainingPreference}")
            
            # Validate required fields
            if not all([fullName, email, phone, services, company, trainingPreference]):
                flash('Please fill in all required fields!', 'error')
                return redirect(url_for('registration'))

            # Save to database
            db = database.get_db()
            
            # Get service ID based on service name
            service = db.execute(
                'SELECT serviceID FROM service WHERE serviceName = ?', 
                (services,)
            ).fetchone()
            
            if not service:
                flash('Selected service not found!', 'error')
                return redirect(url_for('registration'))
            
            service_id = service['serviceID']
            
            # Save to trainee table
            db.execute(
                'INSERT INTO trainee (traineeName, traineeEmail, traineePhoneNo, serviceID, companyName, trainingPreference) VALUES (?, ?, ?, ?, ?, ?)',
                (fullName, email, phone, service_id, company, trainingPreference)
            )
            
            db.commit()
            
            print(f"DEBUG: Registration saved successfully for {fullName}")
            flash('Registration submitted successfully!', 'success')
            return redirect(url_for('registration'))
            
        except sqlite3.OperationalError as e:
            if "locked" in str(e) and attempt < max_retries - 1:
                print(f"DEBUG: Database locked, retrying... (attempt {attempt + 1})")
                time.sleep(retry_delay)
                continue
            else:
                print(f"DEBUG: Database operational error - {str(e)}")
                flash('System is busy. Please try again in a few moments.', 'error')
                return redirect(url_for('registration'))
        except Exception as e:
            print(f"Error in registration: {str(e)}")
            flash(f'Error submitting registration: {str(e)}', 'error')
            return redirect(url_for('registration'))
    
    # If all retries failed
    flash('System is busy. Please try again in a few moments.', 'error')
    return redirect(url_for('registration'))

@app.route('/')
def index():
    templates = database.query_db('SELECT * FROM template')
    services = database.query_db('SELECT * FROM service')
    return render_template('index.html', templates=templates, services=services)

# CORRECTED: Trainee list route
@app.route('/admin/trainee-list')
def trainee_list():
    if 'admin_id' not in session:
        flash('Please log in to access the admin panel')
        return redirect(url_for('login_page'))
    
    # Fetch all trainees from the database
    db = database.get_db()
    trainees = db.execute('''
        SELECT t.traineeID, t.traineeName, t.traineeEmail, 
               t.traineePhoneNo, s.serviceName, 
               t.companyName, t.trainingPreference
        FROM trainee t
        JOIN service s ON t.serviceID = s.serviceID
        ORDER BY t.registrationDate DESC
    ''').fetchall()
    
    return render_template('trainee_lists.html', trainees=trainees)

@app.route('/admin/view-customer-templates')
def view_customer_templates():
    if 'admin_id' not in session:
        flash('Please log in to access the admin panel')
        return redirect(url_for('login_page'))
    
    # Fetch only customers who have purchased templates
    db = database.get_db()
    customers = db.execute('''
        SELECT c.custID, c.custName, c.custEmail, c.custPhoneNo,
               t.tempID, t.tempName, t.tempPrice,
               ct.purchase_date
        FROM customer c
        JOIN custTemplate ct ON c.custID = ct.custID
        JOIN template t ON ct.tempID = t.tempID
        ORDER BY ct.purchase_date DESC
    ''').fetchall()
    
    return render_template('view_custTemp.html', customers=customers)



@app.route('/template/<int:tempID>')
def template_detail(tempID):
    template = database.query_db('SELECT * FROM template WHERE tempID = ?', [tempID], one=True)
    
    if template:
        return render_template('template_detail.html', template=template)
    else:
        return "Template not found", 404

@app.route('/process-payment/<int:tempID>', methods=['POST'])
def process_payment(tempID):
    try:
        fullName = request.form.get('fullName')
        email = request.form.get('email')
        phone = request.form.get('phone')
        
        print(f"DEBUG: Payment process - Name: {fullName}, Email: {email}, Phone: {phone}, TemplateID: {tempID}")
        
        # Get template details
        template = database.query_db(
            'SELECT * FROM template WHERE tempID = ?', 
            [tempID], 
            one=True
        )
        
        if not template:
            flash('Template not found!')
            return redirect(url_for('index'))
        
        # Save customer to database
        db = database.get_db()
        
        # Insert customer data
        cursor = db.execute(
            'INSERT INTO customer (custName, custEmail, custPhoneNo) VALUES (?, ?, ?)',
            (fullName, email, phone)
        )
        customer_id = cursor.lastrowid
        
        # Link customer to template
        db.execute(
            'INSERT INTO custTemplate (custID, tempID) VALUES (?, ?)',
            (customer_id, tempID)
        )
                
        db.commit()
        
        print(f"DEBUG: Customer data saved successfully! Customer ID: {customer_id}")
        
        # Store customer_id in session for the callback
        session['last_customer_id'] = customer_id
        session['last_template_id'] = tempID
        
        # Then redirect to payment gateway
        # REPLACE THIS URL WITH YOUR ACTUAL PAYMENT GATEWAY URL
        payment_url = "https://www.maybank2u.com.my/home/m2u/common/login.do"
        
        # You can pass parameters to the payment gateway like this:
        # payment_url = f"https://your-payment-gateway.com/payment?amount={template['tempPrice']}&customer_id={customer_id}"
        
        return redirect(payment_url)
        
    except Exception as e:
        print(f"DEBUG: Error in payment process: {str(e)}")
        flash('Error processing registration. Please try again.')
        return redirect(url_for('template_detail', tempID=tempID))

@app.route('/payment-callback')
def payment_callback():
    # Handle payment success/failure callback from payment gateway
    # This route would be called by your payment gateway after payment is processed
    
    # Get payment status from request parameters (this depends on your payment gateway)
    payment_status = request.args.get('status', 'success')  # Usually 'success' or 'failed'
    transaction_id = request.args.get('transaction_id', '')
    
    # Retrieve customer data from session
    customer_id = session.get('last_customer_id')
    tempID = session.get('last_template_id')
    
    if payment_status == 'success':
        # Payment was successful
        # You might want to update your database to mark the payment as completed
        try:
            db = database.get_db()
            db.execute(
                'UPDATE trainee SET payment_status = ?, transaction_id = ? WHERE custID = ?',
                ('completed', transaction_id, customer_id)
            )
            db.commit()
        except Exception as e:
            print(f"Error updating payment status: {e}")
        
        flash('Payment successful! Your registration is complete.')
        return redirect(url_for('https://www.maybank2u.com.my/home/m2u/common/login.do', customer_id=customer_id))
    else:
        # Payment failed
        flash('Payment failed. Please try again.')
        return redirect(url_for('template_detail', tempID=tempID))

@app.route('/payment-success/<int:customer_id>')
def payment_success(customer_id):
    return render_template('https://www.maybank2u.com.my/home/m2u/common/login.do', customer_id=customer_id)

@app.route('/debug-customers')
def debug_customers():
    if 'admin_id' not in session:
        return "Please log in first"
    
    db = database.get_db()
    customers = db.execute('''
        SELECT c.*, t.tempName, t.tempPrice, ct.tempID 
        FROM customer c 
        LEFT JOIN custTemplate ct ON c.custID = ct.custID 
        LEFT JOIN template t ON ct.tempID = t.tempID
    ''').fetchall()
    
    result = f"Total customers: {len(customers)}<br><br>"
    for customer in customers:
        result += f"Customer ID: {customer['custID']}, Name: {customer['custName']}, Email: {customer['custEmail']}, Phone: {customer['custPhoneNo']}<br>"
        if customer['tempName']:
            result += f"&nbsp;&nbsp;→ Purchased: {customer['tempName']} (RM{customer['tempPrice']})<br>"
        result += "<br>"
    
    return result

@app.route('/update-database')
def update_database():
    """Route to update database schema - run this once"""
    try:
        db = database.get_db()
        
        # Add missing columns to existing tables
        try:
            # Add companyName to customer table
            db.execute('ALTER TABLE customer ADD COLUMN companyName TEXT')
            print("Added companyName to customer table")
        except sqlite3.OperationalError:
            print("companyName column already exists in customer table")
        
        try:
            # Add serviceID to trainee table
            db.execute('ALTER TABLE trainee ADD COLUMN serviceID INTEGER')
            print("Added serviceID to trainee table")
        except sqlite3.OperationalError:
            print("serviceID column already exists in trainee table")
        
        try:
            # Add trainingPreference to trainee table
            db.execute('ALTER TABLE trainee ADD COLUMN trainingPreference TEXT')
            print("Added trainingPreference to trainee table")
        except sqlite3.OperationalError:
            print("trainingPreference column already exists in trainee table")
        
        # Add foreign key constraint if it doesn't exist
        try:
            db.execute('''
                CREATE INDEX IF NOT EXISTS idx_trainee_service 
                ON trainee(serviceID)
            ''')
        except:
            pass
            
        db.commit()
        return "Database updated successfully! <a href='/admin/trainee-list'>Go to Trainee List</a>"
    
    except Exception as e:
        return f"Error updating database: {str(e)}"

@app.route('/registration-success')
def registration_success():
    return render_template('registration_success.html')

@app.route('/search')
def search():
    query = request.args.get('q', '')
    if query:
        templates = database.query_db(
            'SELECT * FROM template WHERE tempName LIKE ?', 
            ['%' + query + '%']
        )
    else:
        templates = database.query_db('SELECT * FROM template')
    
    return render_template('index.html', templates=templates, search_query=query)

@app.route('/reset-password')
def reset_password():
    """Temporary route to reset password - remove after use"""
    try:
        db = database.get_db()
        
        # Generate proper hashed password
        hashed_password = generate_password_hash('admin123')
        
        # Update the admin password with proper hashing
        db.execute(
            'UPDATE admin SET adminPassword = ? WHERE adminID = ?',
            (hashed_password, 1)
        )
        db.commit()
        
        return f"Password reset successfully! New password: admin123<br>Hashed password: {hashed_password}"
        
    except Exception as e:
        return f"Error resetting password: {str(e)}"

@app.route('/secure-change-password')
def secure_change_password():
        """Secure password change - use this once then remove it"""
        db = database.get_db()
        
        # Change to a strong password
        new_strong_password = 'SmaxTraining@2024!'
        hashed_password = generate_password_hash(new_strong_password)
        
        db.execute(
            'UPDATE admin SET adminPassword = ? WHERE adminID = 1',
            (hashed_password,)
        )
        db.commit()
        
        return f"""
        <h3>Password Changed Successfully!</h3>
        <p><strong>New Password:</strong> SmaxTraining@2024!</p>
        <p><strong>Instructions:</strong></p>
        <ol>
            <li>Use this new password to login: <strong>SmaxTraining@2024!</strong></li>
            <li>Test login immediately</li>
            <li>REMOVE THIS ROUTE FROM app.py after successful login</li>
        </ol>
        <p style="color: red; font-weight: bold;">
            ⚠️ IMPORTANT: Delete the '/secure-change-password' route from your code now!
        </p>
        """

@app.route('/admin/settings', methods=['GET', 'POST'])
def admin_settings():
    if 'admin_id' not in session:
        flash('Please log in to access the admin panel')
        return redirect(url_for('login_page'))
    
    if request.method == 'POST':
        current_username = request.form.get('current_username')
        new_username = request.form.get('new_username')
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        
        db = database.get_db()
        admin = db.execute(
            'SELECT * FROM admin WHERE adminID = ?', 
            [session['admin_id']]
        ).fetchone()
        
        # Verify current credentials
        if not check_password_hash(admin['adminPassword'], current_password):
            flash('Current password is incorrect', 'error')
            return redirect(url_for('admin_settings'))
        
        if admin['adminUsername'] != current_username:
            flash('Current username is incorrect', 'error')
            return redirect(url_for('admin_settings'))
        
        # Update username if changed
        if new_username and new_username != current_username:
            db.execute(
                'UPDATE admin SET adminUsername = ? WHERE adminID = ?',
                (new_username, session['admin_id'])
            )
            session['admin_username'] = new_username
            flash('Username updated successfully', 'success')
        
        # Update password if changed
        if new_password:
            hashed_password = generate_password_hash(new_password)
            db.execute(
                'UPDATE admin SET adminPassword = ? WHERE adminID = ?',
                (hashed_password, session['admin_id'])
            )
            flash('Password updated successfully', 'success')
        
        db.commit()
        return redirect(url_for('admin_settings'))
    
    return render_template('admin_settings.html')

if __name__ == '__main__':
    app.run(debug=True)