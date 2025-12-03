from flask import Blueprint, render_template, redirect, url_for, request, flash, session
import datetime
import re
import random
from routes import execute_query, fetch_one, fetch_all

auth = Blueprint('auth', __name__, url_prefix='/auth')

def validate_password_strength(password):
    """
    Validate password strength against multiple criteria
    Returns (is_valid, error_message)
    """
    # Check length
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    
    # Check for at least one lowercase letter
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    
    # Check for at least one uppercase letter
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    
    # Check for at least one digit
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    
    # Check for at least one special character
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character."
    
    return True, ""

def validate_email(email):
    """Validate email format"""
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(email_pattern, email) is not None

def validate_phone(phone):
    """Validate phone number format"""
    # Simple validation to ensure it contains only digits and common separators
    phone_clean = re.sub(r'[\s\-\(\)\.]', '', phone)
    return phone_clean.isdigit() and len(phone_clean) == 10

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        try:
            email = request.form.get('email', '').strip()
            password = request.form.get('password', '')
            
            # Validate form data
            errors = []
            if not email:
                errors.append('Email is required.')
            elif not validate_email(email):
                errors.append('Please enter a valid email address.')
                
            if not password:
                errors.append('Password is required.')
                
            if errors:
                for error in errors:
                    flash(error, 'danger')
                return render_template('auth/login.html')
            
            # Query database for user
            query = "SELECT * FROM USER WHERE Email = %s"
            user = fetch_one(query, (email,))
            
            # Check if user exists and password is correct
            if user and user['Password'] == password:
                # Set session variables
                session['logged_in'] = True
                session['user_id'] = user['UserID']
                session['user_name'] = f"{user['FirstName']} {user['LastName']}"
                session['role_id'] = user['RoleID']
                
                # Important: Check whether this is an admin user
                is_admin = (user['RoleID'] == 1)
                session['is_admin'] = is_admin
                
                flash('Login successful!', 'success')
                
                # Redirect based on role
                if is_admin:
                    return redirect(url_for('admin.dashboard'))  # Send admins to admin dashboard
                else:
                    # For regular users, redirect to the main index or requested page
                    next_page = request.args.get('next')
                    if next_page:
                        return redirect(next_page)
                    return redirect(url_for('main.index'))
            else:
                flash('Invalid email or password. Please try again.', 'danger')
                
        except Exception as e:
            flash('An unexpected error occurred. Please try again later.', 'danger')
            print(f"Login error: {str(e)}")
    
    return render_template('auth/login.html')

@auth.route('/admin_dashboard')
def admin_dashboard():
    # Ensure the user is an admin
    if not session.get('is_admin', False):  
        flash('Access denied. You must be an admin to view this page.', 'danger')
        return redirect(url_for('main.index'))
    
    try:
        # Count total pets
        pet_count_query = "SELECT COUNT(*) as count FROM PET"
        pet_count = fetch_one(pet_count_query)['count']
        
        # Count total products
        product_count_query = "SELECT COUNT(*) as count FROM PRODUCT"
        product_count = fetch_one(product_count_query)['count']
        
        # Count total users (customers only)
        user_count_query = "SELECT COUNT(*) as count FROM USER WHERE RoleID = 2"
        user_count = fetch_one(user_count_query)['count']
        
        # Count total orders
        order_count_query = "SELECT COUNT(*) as count FROM `ORDER`"
        order_count = fetch_one(order_count_query)['count']
        
        # Get order status counts
        delivered_count_query = "SELECT COUNT(*) as count FROM `ORDER` WHERE OrderStatus = 'Delivered'"
        delivered_count = fetch_one(delivered_count_query)['count']
        
        shipped_count_query = "SELECT COUNT(*) as count FROM `ORDER` WHERE OrderStatus = 'Shipped'"
        shipped_count = fetch_one(shipped_count_query)['count']
        
        pending_count_query = "SELECT COUNT(*) as count FROM `ORDER` WHERE OrderStatus = 'Pending'"
        pending_count = fetch_one(pending_count_query)['count']
        
        cancelled_count_query = "SELECT COUNT(*) as count FROM `ORDER` WHERE OrderStatus = 'Cancelled'"
        cancelled_count = fetch_one(cancelled_count_query)['count']
        
        # Get recent orders
        recent_orders_query = """
        SELECT o.*, u.FirstName, u.LastName 
        FROM `ORDER` o
        JOIN USER u ON o.UserID = u.UserID
        ORDER BY o.OrderedDate DESC
        LIMIT 5
        """
        recent_orders = fetch_all(recent_orders_query)
        
        # Get low stock products
        low_stock_query = """
        SELECT p.*, c.CategoryName 
        FROM PRODUCT p
        JOIN CATEGORY c ON p.CategoryID = c.CategoryID
        WHERE p.Stock < 10
        ORDER BY p.Stock ASC
        LIMIT 5
        """
        low_stock_products = fetch_all(low_stock_query)
        
        # Get product categories with counts
        category_query = """
        SELECT c.CategoryID, c.CategoryName, COUNT(p.ProductID) as count
        FROM CATEGORY c
        LEFT JOIN PRODUCT p ON c.CategoryID = p.CategoryID
        GROUP BY c.CategoryID, c.CategoryName
        """
        category_data = fetch_all(category_query)
        
        # Add colors for the categories
        colors = ['#007bff', '#28a745', '#dc3545', '#ffc107', '#17a2b8', '#6610f2', '#fd7e14', '#20c997']
        categories = []
        for i, category in enumerate(category_data):
            categories.append({
                'id': category['CategoryID'],
                'name': category['CategoryName'],
                'count': category['count'],
                'color': colors[i % len(colors)]
            })
        
        return render_template(
            'admin/dashboard.html',
            pet_count=pet_count,
            product_count=product_count,
            user_count=user_count,
            order_count=order_count,
            delivered_count=delivered_count,
            shipped_count=shipped_count,
            pending_count=pending_count,
            cancelled_count=cancelled_count,
            recent_orders=recent_orders,
            low_stock_products=low_stock_products,
            categories=categories
        )
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'danger')
        # Return an empty dashboard with default values to avoid template errors
        return render_template(
            'admin/dashboard.html', 
            pet_count=0, 
            product_count=0, 
            user_count=0, 
            order_count=0,
            delivered_count=0, 
            shipped_count=0, 
            pending_count=0, 
            cancelled_count=0,
            recent_orders=[], 
            low_stock_products=[],
            categories=[]
        )

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            # Get form data
            first_name = request.form.get('first_name', '').strip()
            last_name = request.form.get('last_name', '').strip()
            email = request.form.get('email', '').strip()
            phone = request.form.get('phone', '').strip()
            password = request.form.get('password', '')
            confirm_password = request.form.get('confirm_password', '')
            
            # Validate form data
            errors = []
            
            if not first_name:
                errors.append('First name is required.')
            elif len(first_name) < 2:
                errors.append('First name must be at least 2 characters long.')
                
            if not last_name:
                errors.append('Last name is required.')
            elif len(last_name) < 2:
                errors.append('Last name must be at least 2 characters long.')
                
            if not email:
                errors.append('Email is required.')
            elif not validate_email(email):
                errors.append('Please enter a valid email address.')
                
            if not phone:
                errors.append('Phone number is required.')
            elif not validate_phone(phone):
                errors.append('Please enter a valid phone number.')
                
            if not password:
                errors.append('Password is required.')
            else:
                # Validate password strength
                is_strong, pwd_error = validate_password_strength(password)
                if not is_strong:
                    errors.append(pwd_error)
                    
            if password != confirm_password:
                errors.append('Passwords do not match.')
                
            # If there are validation errors, display them and return to the form
            if errors:
                for error in errors:
                    flash(error, 'danger')
                # Return form with previously entered data for better UX
                return render_template('auth/register.html', 
                                      first_name=first_name,
                                      last_name=last_name,
                                      email=email,
                                      phone=phone)
            
            # Check if user already exists
            check_query = "SELECT * FROM USER WHERE Email = %s"
            existing_user = fetch_one(check_query, (email,))
            
            if existing_user:
                flash('Email already in use. Please use a different email or login.', 'danger')
                return render_template('auth/register.html',
                                      first_name=first_name,
                                      last_name=last_name,
                                      phone=phone)
            
            # Insert new user into database with plain text password
            now = datetime.datetime.now()
            insert_query = """
            INSERT INTO USER (RoleID, FirstName, LastName, Email, Phone, Password, CreatedDateTime) 
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            
            user_id = execute_query(insert_query, (2, first_name, last_name, email, phone, password, now))
            
            # Set session variables to automatically login
            session['logged_in'] = True
            session['user_id'] = user_id
            session['user_name'] = f"{first_name} {last_name}"
            session['is_admin'] = False
            
            flash('Registration successful! Welcome to Pet Connect.', 'success')
            return redirect(url_for('main.index'))
            
        except Exception as e:
            flash('An unexpected error occurred during registration. Please try again.', 'danger')
            print(f"Registration error: {str(e)}")
            # Log the detailed error for debugging but don't show to user
    
    return render_template('auth/register.html')

@auth.route('/logout')
def logout():
    try:
        # Clear session data
        session.clear()
        flash('You have been logged out.', 'info')
    except Exception as e:
        flash('An error occurred during logout.', 'danger')
        print(f"Logout error: {str(e)}")
    
    return redirect(url_for('main.index'))

# Add forgot password functionality
@auth.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        
        # Check if email exists
        query = "SELECT * FROM USER WHERE Email = %s"
        user = fetch_one(query, (email,))
        
        if not user:
            flash('Email not found. Please check your email address.', 'danger')
            return render_template('auth/forgot_password.html')
        
        # Generate OTP and store in session
        otp = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        
        # In a real app, send email with OTP
        # For now, just store in session and show on screen
        session['reset_otp'] = otp
        session['reset_email'] = email
        
        flash(f'For demonstration purposes: Your OTP is {otp} (In a production environment, this would be sent to your email)', 'info')
        return redirect(url_for('auth.verify_otp'))
        
    return render_template('auth/forgot_password.html')

@auth.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if 'reset_otp' not in session or 'reset_email' not in session:
        flash('Password reset session expired. Please try again.', 'danger')
        return redirect(url_for('auth.forgot_password'))
    
    if request.method == 'POST':
        entered_otp = request.form.get('otp')
        
        if entered_otp == session['reset_otp']:
            return redirect(url_for('auth.reset_password'))
        else:
            flash('Invalid OTP. Please try again.', 'danger')
    
    return render_template('auth/verify_otp.html')

@auth.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if 'reset_email' not in session:
        flash('Password reset session expired. Please try again.', 'danger')
        return redirect(url_for('auth.forgot_password'))
    
    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if new_password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('auth/reset_password.html')
        
        # Validate password strength
        is_strong, pwd_error = validate_password_strength(new_password)
        if not is_strong:
            flash(pwd_error, 'danger')
            return render_template('auth/reset_password.html')
        
        # Update password
        update_query = "UPDATE USER SET Password = %s WHERE Email = %s"
        execute_query(update_query, (new_password, session['reset_email']))
        
        # Clear session variables
        session.pop('reset_otp', None)
        session.pop('reset_email', None)
        
        flash('Password has been reset successfully. You can now login with your new password.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/reset_password.html')