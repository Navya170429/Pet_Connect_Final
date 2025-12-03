# routes/admin.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from routes import execute_query, fetch_all, fetch_one
import datetime

admin = Blueprint('admin', __name__, url_prefix='/admin')

# Admin authentication middleware
@admin.before_request
def check_admin():
    # Skip authentication check for login route if you have one
    if request.endpoint == 'admin.login':
        return None
    
    # Use the role_id from the session to validate admin access
    if 'logged_in' not in session or session.get('role_id') != 1:
        flash('You do not have permission to access the admin area.', 'danger')
        return redirect(url_for('auth.login'))  # Redirect to regular login

# @admin.route('/login', methods=['GET', 'POST'])
# def login():
#     # If already logged in as admin, redirect to dashboard
#     if 'logged_in' in session and session.get('role_id') == 1:
#         return redirect(url_for('admin.dashboard'))
        
#     if request.method == 'POST':
#         email = request.form.get('email')
#         password = request.form.get('password')
        
#         # Validate input
#         if not email or not password:
#             flash('Please enter both email and password', 'danger')
#             return render_template('admin/login.html')
        
#         try:
#             # Check if user exists and is an admin
#             query = """
#             SELECT * FROM USER
#             WHERE Email = %s AND RoleID = 1
#             """
#             admin_user = fetch_one(query, (email,))
            
#             if admin_user and admin_user['Password'] == password:
#                 # Set session data
#                 session['logged_in'] = True
#                 session['user_id'] = admin_user['UserID']
#                 session['user_name'] = f"{admin_user['FirstName']} {admin_user['LastName']}"
#                 session['role_id'] = admin_user['RoleID']
                
#                 flash('Welcome to the admin dashboard!', 'success')
#                 return redirect(url_for('admin.dashboard'))
#             else:
#                 flash('Invalid credentials or insufficient permissions', 'danger')
#         except Exception as e:
#             flash(f'Login error: {str(e)}', 'danger')
            
#     return render_template('admin/login.html')

@admin.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('auth.login'))

@admin.route('/')
def dashboard():
    try:
        # Get current month and year
        current_date = datetime.datetime.now()
        current_month = current_date.month
        current_year = current_date.year
        
        # For filtering by month
        selected_month = request.args.get('month', current_month)
        selected_year = request.args.get('year', current_year)
        try:
            selected_month = int(selected_month)
            selected_year = int(selected_year)
        except (ValueError, TypeError):
            selected_month = current_month
            selected_year = current_year
            
        # Calculate previous month
        if selected_month == 1:
            previous_month = 12
            previous_year = selected_year - 1
        else:
            previous_month = selected_month - 1
            previous_year = selected_year
            
        # Count total pets
        pet_count_query = "SELECT COUNT(*) as count FROM PET"
        pet_count = fetch_one(pet_count_query)['count']
        
        # Count total products
        product_count_query = "SELECT COUNT(*) as count FROM PRODUCT"
        product_count = fetch_one(product_count_query)['count']
        
        # Count total users (customers only)
        user_count_query = "SELECT COUNT(*) as count FROM USER WHERE RoleID = 2"
        user_count = fetch_one(user_count_query)['count']
        
        # Count orders for selected month
        order_count_query = """
        SELECT COUNT(*) as count FROM `ORDER` 
        WHERE MONTH(OrderedDate) = %s AND YEAR(OrderedDate) = %s
        """
        order_count = fetch_one(order_count_query, (selected_month, selected_year))['count']
        
        # Count orders for previous month
        previous_order_count_query = """
        SELECT COUNT(*) as count FROM `ORDER` 
        WHERE MONTH(OrderedDate) = %s AND YEAR(OrderedDate) = %s
        """
        previous_order_count = fetch_one(previous_order_count_query, (previous_month, previous_year))['count']
        
        # Calculate percentage change
        if previous_order_count > 0:
            order_percentage_change = ((order_count - previous_order_count) / previous_order_count) * 100
        else:
            order_percentage_change = 100 if order_count > 0 else 0
            
        # Get order status counts for selected month
        delivered_count_query = """
        SELECT COUNT(*) as count FROM `ORDER` 
        WHERE OrderStatus = 'Delivered' 
        AND MONTH(OrderedDate) = %s AND YEAR(OrderedDate) = %s
        """
        delivered_count = fetch_one(delivered_count_query, (selected_month, selected_year))['count']
        
        shipped_count_query = """
        SELECT COUNT(*) as count FROM `ORDER` 
        WHERE OrderStatus = 'Shipped' 
        AND MONTH(OrderedDate) = %s AND YEAR(OrderedDate) = %s
        """
        shipped_count = fetch_one(shipped_count_query, (selected_month, selected_year))['count']
        
        pending_count_query = """
        SELECT COUNT(*) as count FROM `ORDER` 
        WHERE OrderStatus = 'Pending' 
        AND MONTH(OrderedDate) = %s AND YEAR(OrderedDate) = %s
        """
        pending_count = fetch_one(pending_count_query, (selected_month, selected_year))['count']
        
        cancelled_count_query = """
        SELECT COUNT(*) as count FROM `ORDER` 
        WHERE OrderStatus = 'Cancelled' 
        AND MONTH(OrderedDate) = %s AND YEAR(OrderedDate) = %s
        """
        cancelled_count = fetch_one(cancelled_count_query, (selected_month, selected_year))['count']
        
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
        
        # Get total orders count for the dropdown
        total_order_count_query = "SELECT COUNT(*) as count FROM `ORDER`"
        total_order_count = fetch_one(total_order_count_query)['count']
        
        # Generate months for the dropdown
        months = [
            {"number": 1, "name": "January"},
            {"number": 2, "name": "February"},
            {"number": 3, "name": "March"},
            {"number": 4, "name": "April"},
            {"number": 5, "name": "May"},
            {"number": 6, "name": "June"},
            {"number": 7, "name": "July"},
            {"number": 8, "name": "August"},
            {"number": 9, "name": "September"},
            {"number": 10, "name": "October"},
            {"number": 11, "name": "November"},
            {"number": 12, "name": "December"}
        ]
        
        # Generate years for the dropdown (last 5 years)
        years = list(range(current_year - 4, current_year + 1))
        
        return render_template('admin/dashboard.html', 
                              pet_count=pet_count,
                              product_count=product_count,
                              user_count=user_count,
                              order_count=order_count,
                              total_order_count=total_order_count,
                              order_percentage_change=order_percentage_change,
                              delivered_count=delivered_count,
                              shipped_count=shipped_count,
                              pending_count=pending_count,
                              cancelled_count=cancelled_count,
                              recent_orders=recent_orders,
                              low_stock_products=low_stock_products,
                              categories=categories,
                              current_month=current_month,
                              current_year=current_year,
                              selected_month=selected_month,
                              selected_year=selected_year,
                              months=months,
                              years=years)
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'danger')
        # Return a template with default values to avoid template errors
        return render_template('admin/dashboard.html',
                              pet_count=0,
                              product_count=0,
                              user_count=0,
                              order_count=0,
                              total_order_count=0,
                              order_percentage_change=0,
                              delivered_count=0,
                              shipped_count=0,
                              pending_count=0,
                              cancelled_count=0,
                              recent_orders=[],
                              low_stock_products=[],
                              categories=[],
                              current_month=current_month,
                              current_year=current_year,
                              selected_month=current_month,
                              selected_year=current_year,
                              months=[],
                              years=[])

@admin.route('/orders/cancel/<int:order_id>', methods=['POST'])
def cancel_order(order_id):
    try:
        # Check if order exists
        check_query = "SELECT * FROM `ORDER` WHERE OrderID = %s"
        order = fetch_one(check_query, (order_id,))
        
        if not order:
            # Using URL parameters for toast notification
            return redirect(url_for('admin.orders', status='error', message='Order not found'))
        
        # Update order status to cancelled
        update_query = """
        UPDATE `ORDER` 
        SET OrderStatus = 'Cancelled', DeliveryStatus = 'Cancelled'
        WHERE OrderID = %s
        """
        execute_query(update_query, (order_id,))
        
        # Using URL parameters for toast notification
        return redirect(url_for('admin.order_detail', order_id=order_id, status='success', message='Order cancelled successfully'))
    except Exception as e:
        # Using URL parameters for toast notification
        return redirect(url_for('admin.order_detail', order_id=order_id, status='error', message=f'Error cancelling order: {str(e)}'))




# Pet Management Routes
@admin.route('/pets')
def pets():
    try:
        pet_query = """
        SELECT p.*, b.BreedName
        FROM PET p 
        JOIN BREED b ON p.BreedID = b.BreedID
        ORDER BY p.PetName
        """
        pets = fetch_all(pet_query)
        return render_template('admin/pets.html', pets=pets)
    except Exception as e:
        # Using URL parameters for toast notification instead of flash
        return redirect(url_for('admin.pets', status='error', message=f'Error loading pets: {str(e)}'))

@admin.route('/pets/add', methods=['GET', 'POST'])
def add_pet():
    try:
        # Get all breeds for the dropdown
        breeds_query = "SELECT * FROM BREED ORDER BY BreedName"
        breeds = fetch_all(breeds_query)
        
        if request.method == 'POST':
            pet_name = request.form.get('pet_name')
            breed_id = request.form.get('breed_id')
            age = request.form.get('age')
            price = request.form.get('price')
            
            # Basic validation
            if not all([pet_name, breed_id, age, price]):
                # Pass error directly to template instead of flash
                return render_template('admin/add_pet.html', breeds=breeds, error_message='All fields are required')
            
            # Insert new pet
            insert_query = """
            INSERT INTO PET (BreedID, PetName, Age, Price)
            VALUES (%s, %s, %s, %s)
            """
            execute_query(insert_query, (breed_id, pet_name, age, price))
            
            # Using URL parameters for toast notification
            return redirect(url_for('admin.pets', status='success', message='Pet added successfully'))
            
        return render_template('admin/add_pet.html', breeds=breeds)
    except Exception as e:
        # Using URL parameters for toast notification
        return redirect(url_for('admin.pets', status='error', message=f'Error: {str(e)}'))


@admin.route('/pets/edit/<int:pet_id>', methods=['GET', 'POST'])
def edit_pet(pet_id):
    try:
        # Get pet details
        pet_query = """
        SELECT * FROM PET WHERE PetID = %s
        """
        pet = fetch_one(pet_query, (pet_id,))
        
        if not pet:
            # Using URL parameters for toast notification
            return redirect(url_for('admin.pets', status='error', message='Pet not found'))
        
        # Get all breeds for the dropdown
        breeds_query = "SELECT * FROM BREED ORDER BY BreedName"
        breeds = fetch_all(breeds_query)
        
        if request.method == 'POST':
            pet_name = request.form.get('pet_name')
            breed_id = request.form.get('breed_id')
            age = request.form.get('age')
            price = request.form.get('price')
            
            # Basic validation
            if not all([pet_name, breed_id, age, price]):
                # Pass error directly to template instead of flash
                return render_template('admin/edit_pet.html', pet=pet, breeds=breeds, error_message='All fields are required')
            
            # Update pet
            update_query = """
            UPDATE PET 
            SET BreedID = %s, PetName = %s, Age = %s, Price = %s
            WHERE PetID = %s
            """
            execute_query(update_query, (breed_id, pet_name, age, price, pet_id))
            
            # Using URL parameters for toast notification
            return redirect(url_for('admin.pets', status='success', message='Pet updated successfully'))
            
        return render_template('admin/edit_pet.html', pet=pet, breeds=breeds)
    except Exception as e:
        # Using URL parameters for toast notification
        return redirect(url_for('admin.pets', status='error', message=f'Error: {str(e)}'))

@admin.route('/pets/delete_ajax/<int:pet_id>', methods=['POST'])
def delete_pet_ajax(pet_id):
    try:
        # Check if pet exists
        check_query = "SELECT * FROM PET WHERE PetID = %s"
        pet = fetch_one(check_query, (pet_id,))
        
        if not pet:
            return {"success": False, "message": "Pet not found"}, 404
        
        # Check if pet is in any orders
        order_check_query = "SELECT * FROM ORDERPET WHERE PetID = %s LIMIT 1"
        in_order = fetch_one(order_check_query, (pet_id,))
        
        if in_order:
            return {"success": False, "message": "Cannot delete pet as it is part of an existing order"}, 400
        
        # Delete pet
        delete_query = "DELETE FROM PET WHERE PetID = %s"
        execute_query(delete_query, (pet_id,))
        
        return {"success": True, "message": "Pet deleted successfully"}, 200
    except Exception as e:
        return {"success": False, "message": f"Error: {str(e)}"}, 500
    
# Product Management Routes
@admin.route('/products')
def products():
    try:
        product_query = """
        SELECT p.*, c.CategoryName
        FROM PRODUCT p 
        JOIN CATEGORY c ON p.CategoryID = c.CategoryID
        ORDER BY p.ProductName
        """
        products = fetch_all(product_query)
        return render_template('admin/products.html', products=products)
    except Exception as e:
        flash(f'Error loading products: {str(e)}', 'danger')
        return render_template('admin/products.html', products=[])

@admin.route('/products/add', methods=['GET', 'POST'])
def add_product():
    try:
        # Get all categories for the dropdown
        categories_query = "SELECT * FROM CATEGORY ORDER BY CategoryName"
        categories = fetch_all(categories_query)
        
        if request.method == 'POST':
            product_name = request.form.get('product_name')
            category_id = request.form.get('category_id')
            description = request.form.get('description')
            price = request.form.get('price')
            stock = request.form.get('stock')
            
            # Basic validation
            if not all([product_name, category_id, price, stock]):
                flash('Product name, category, price and stock are required', 'danger')
                return render_template('admin/add_product.html', categories=categories)
            
            # Insert new product
            insert_query = """
            INSERT INTO PRODUCT (CategoryID, ProductName, Description, Price, Stock)
            VALUES (%s, %s, %s, %s, %s)
            """
            execute_query(insert_query, (category_id, product_name, description, price, stock))
            
            flash('Product added successfully', 'success')
            return redirect(url_for('admin.products'))
            
        return render_template('admin/add_product.html', categories=categories)
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('admin.products'))

@admin.route('/products/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    """Admin Edit Product"""
    try:
        # Fetch product details
        product_query = "SELECT * FROM PRODUCT WHERE ProductID = %s"
        product = fetch_one(product_query, (product_id,))

        if not product:
            # Using URL parameters for toast notifications instead of flash
            return redirect(url_for('admin.products', status='error', message='Product not found.'))

        # Fetch categories
        categories_query = "SELECT * FROM CATEGORY ORDER BY CategoryName"
        categories = fetch_all(categories_query)

        if request.method == 'POST':
            # Get form inputs
            product_name = request.form.get('product_name', '').strip()
            category_id = request.form.get('category_id')
            description = request.form.get('description', '').strip()
            price = request.form.get('price')
            stock = request.form.get('stock')

            # Basic form validation
            if not product_name or not category_id or not price or not stock:
                return render_template('admin/edit_product.html', 
                                      product=product, 
                                      categories=categories,
                                      error_message='Please fill in all required fields.')

            try:
                # Convert and validate price and stock
                price = float(price)
                stock = int(stock)
                if price < 0 or stock < 0:
                    return render_template('admin/edit_product.html', 
                                          product=product, 
                                          categories=categories,
                                          error_message='Price and Stock must be non-negative.')
            except ValueError:
                return render_template('admin/edit_product.html', 
                                      product=product, 
                                      categories=categories,
                                      error_message='Invalid input for Price or Stock. Please enter valid numbers.')

            # Perform Update
            update_query = """
                UPDATE PRODUCT 
                SET CategoryID = %s, ProductName = %s, Description = %s, Price = %s, Stock = %s
                WHERE ProductID = %s
            """
            execute_query(update_query, (category_id, product_name, description, price, stock, product_id))

            # Redirect with success toast notification
            return redirect(url_for('admin.products', status='success', message='Product updated successfully.'))

        # For GET method: Show edit form
        return render_template('admin/edit_product.html', product=product, categories=categories)

    except Exception as e:
        print(f"Error editing product: {str(e)}")
        # Redirect with error toast notification
        return redirect(url_for('admin.products', status='error', message='An unexpected error occurred. Please try again later.'))


@admin.route('/products/delete_ajax/<int:product_id>', methods=['POST'])
def delete_product_ajax(product_id):
    try:
        # Check if product exists
        check_query = "SELECT * FROM PRODUCT WHERE ProductID = %s"
        product = fetch_one(check_query, (product_id,))
        
        if not product:
            return {"success": False, "message": "Product not found"}, 404
        
        # Check if product is in any orders
        order_check_query = "SELECT * FROM ORDERPRODUCT WHERE ProductID = %s LIMIT 1"
        in_order = fetch_one(order_check_query, (product_id,))
        
        if in_order:
            return {"success": False, "message": "Cannot delete product as it is part of an existing order"}, 400
        
        # Delete product
        delete_query = "DELETE FROM PRODUCT WHERE ProductID = %s"
        execute_query(delete_query, (product_id,))
        
        return {"success": True, "message": "Product deleted successfully"}, 200
    except Exception as e:
        return {"success": False, "message": f"Error: {str(e)}"}, 500



# Order Management
@admin.route('/orders')
def orders():
    try:
        orders_query = """
        SELECT o.*, u.FirstName, u.LastName, 
               p.PaymentMethod, p.Status as PaymentStatus
        FROM `ORDER` o
        JOIN USER u ON o.UserID = u.UserID
        JOIN PAYMENT p ON o.PaymentID = p.PaymentID
        ORDER BY o.OrderedDate DESC
        """
        orders = fetch_all(orders_query)
        return render_template('admin/orders.html', orders=orders)
    except Exception as e:
        # Using URL parameters for toast notification
        return redirect(url_for('admin.dashboard', status='error', message=f'Error loading orders: {str(e)}'))

@admin.route('/orders/<int:order_id>')
def order_detail(order_id):
    try:
        # Get order details
        order_query = """
        SELECT o.*, u.FirstName, u.LastName, u.Email, u.Phone,
               p.PaymentMethod, p.Status as PaymentStatus, p.Amount as PaymentAmount
        FROM `ORDER` o
        JOIN USER u ON o.UserID = u.UserID
        JOIN PAYMENT p ON o.PaymentID = p.PaymentID
        WHERE o.OrderID = %s
        """
        order = fetch_one(order_query, (order_id,))
        
        if not order:
            # Using URL parameters for toast notification
            return redirect(url_for('admin.orders', status='error', message='Order not found'))
        
        # Get ordered pets
        pet_items_query = """
        SELECT op.*, p.PetName, p.Price, b.BreedName
        FROM ORDERPET op
        JOIN PET p ON op.PetID = p.PetID
        JOIN BREED b ON p.BreedID = b.BreedID
        WHERE op.OrderID = %s
        """
        pet_items = fetch_all(pet_items_query, (order_id,))
        
        # Get ordered products
        product_items_query = """
        SELECT op.*, p.ProductName, p.Price, c.CategoryName
        FROM ORDERPRODUCT op
        JOIN PRODUCT p ON op.ProductID = p.ProductID
        JOIN CATEGORY c ON p.CategoryID = c.CategoryID
        WHERE op.OrderID = %s
        """
        product_items = fetch_all(product_items_query, (order_id,))
        
        # Get default address for the user (since there's no ShippingAddressID in ORDER table)
        shipping_address_query = """
        SELECT * FROM ADDRESS 
        WHERE UserID = %s AND CurrentYesOrNo = 1
        LIMIT 1
        """
        shipping_address = fetch_one(shipping_address_query, (order['UserID'],))
        
        # If no default address found, get any address for this user
        if not shipping_address:
            any_address_query = """
            SELECT * FROM ADDRESS 
            WHERE UserID = %s
            LIMIT 1
            """
            shipping_address = fetch_one(any_address_query, (order['UserID'],))
        
        # Calculate the total to ensure it matches
        total = 0
        for item in pet_items:
            total += float(item['TotalItemAmount'])
        for item in product_items:
            total += float(item['TotalItemAmount'])
        
        # If total doesn't match the order total, update it
        if abs(float(total) - float(order['TotalAmount'])) > 0.01:  # Use small epsilon for float comparison
            update_query = "UPDATE `ORDER` SET TotalAmount = %s WHERE OrderID = %s"
            execute_query(update_query, (total, order_id))
            order['TotalAmount'] = total
        
        # Get order timeline dates
        # In a real application, you might have an ORDERSTATUSHISTORY table
        # For now, we'll just use the OrderedDate and DeliveryDate
        processing_date = None
        shipped_date = None
        delivery_date = None
        
        # Basic logic to simulate status history based on current status
        if order['OrderStatus'] in ['Processing', 'Shipped', 'Delivered']:
            # For processing, use a date between order date and today
            processing_date = order['OrderedDate']
            
        if order['OrderStatus'] in ['Shipped', 'Delivered']:
            # For shipped, use a date between processing and delivery
            shipped_date = order['OrderedDate']
            
        if order['OrderStatus'] == 'Delivered':
            # For delivered, use the delivery date
            delivery_date = order['DeliveryDate']
            
        return render_template('admin/order_detail.html', 
                              order=order, 
                              pet_items=pet_items, 
                              product_items=product_items,
                              shipping_address=shipping_address,
                              processing_date=processing_date,
                              shipped_date=shipped_date,
                              delivery_date=delivery_date)
    except Exception as e:
        # Using URL parameters for toast notification
        return redirect(url_for('admin.orders', status='error', message=f'Error: {str(e)}'))

@admin.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        
        # Check if email exists and is an admin
        query = "SELECT * FROM USER WHERE Email = %s AND RoleID = 1"
        admin_user = fetch_one(query, (email,))
        
        if not admin_user:
            flash('Email not found or is not an admin account', 'danger')
            return render_template('admin/forgot_password.html')
        
        # Generate OTP and store in session
        import random
        otp = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        
        # In a real app, send email with OTP
        # For now, just store in session and show on screen
        session['reset_otp'] = otp
        session['reset_email'] = email
        
        flash(f'OTP generated: {otp}. In a real app, this would be sent via email.', 'info')
        return redirect(url_for('admin.verify_otp'))
        
    return render_template('admin/forgot_password.html')
@admin.route('/orders/return/<int:order_id>', methods=['POST'])
def return_order(order_id):
    try:
        # Check if order exists
        check_query = "SELECT * FROM `ORDER` WHERE OrderID = %s"
        order = fetch_one(check_query, (order_id,))
        
        if not order:
            # Using URL parameters for toast notification
            return redirect(url_for('admin.orders', status='error', message='Order not found'))
        
        # Check if order is in a returnable state (should be Delivered)
        if order['OrderStatus'] != 'Delivered':
            # Using URL parameters for toast notification
            return redirect(url_for('admin.order_detail', order_id=order_id, status='error', message='Only delivered orders can be returned'))
        
        # Get return information
        return_reason = request.form.get('return_reason', 'Not specified')
        return_notes = request.form.get('return_notes', '')
        
        # Update order status to Returned
        update_query = """
        UPDATE `ORDER` 
        SET OrderStatus = 'Returned', DeliveryStatus = 'Returned'
        WHERE OrderID = %s
        """
        execute_query(update_query, (order_id,))
        
        # Using URL parameters for toast notification
        return redirect(url_for('admin.order_detail', order_id=order_id, status='success', message=f'Order returned successfully. Reason: {return_reason}'))
    except Exception as e:
        # Using URL parameters for toast notification
        return redirect(url_for('admin.order_detail', order_id=order_id, status='error', message=f'Error processing return: {str(e)}'))


@admin.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if 'reset_otp' not in session or 'reset_email' not in session:
        flash('Password reset session expired. Please try again.', 'danger')
        return redirect(url_for('admin.forgot_password'))
    
    if request.method == 'POST':
        entered_otp = request.form.get('otp')
        
        if entered_otp == session['reset_otp']:
            return redirect(url_for('admin.reset_password'))
        else:
            flash('Invalid OTP. Please try again.', 'danger')
    
    return render_template('admin/verify_otp.html')

@admin.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if 'reset_email' not in session:
        flash('Password reset session expired. Please try again.', 'danger')
        return redirect(url_for('admin.forgot_password'))
    
    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if new_password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('admin/reset_password.html')
        
        # Update password
        update_query = "UPDATE USER SET Password = %s WHERE Email = %s"
        execute_query(update_query, (new_password, session['reset_email']))
        
        # Clear session variables
        session.pop('reset_otp', None)
        session.pop('reset_email', None)
        
        flash('Password has been reset successfully. You can now login with your new password.', 'success')
        return redirect(url_for('admin.login'))
    
    return render_template('admin/reset_password.html')

@admin.route('/users')
def users():
    try:
        # Query to get all users
        user_query = """
        SELECT * FROM USER
        ORDER BY UserID
        """
        users = fetch_all(user_query)
        
        return render_template('admin/users.html', users=users)
    except Exception as e:
        # Using URL parameters for toast notification
        return redirect(url_for('admin.dashboard', status='error', message=f'Error loading users: {str(e)}'))

@admin.route('/orders/update-status/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    try:
        # Check if order exists
        check_query = """
        SELECT o.*, p.Status as PaymentStatus 
        FROM `ORDER` o
        JOIN PAYMENT p ON o.PaymentID = p.PaymentID
        WHERE o.OrderID = %s
        """
        order = fetch_one(check_query, (order_id,))
        
        if not order:
            # Using URL parameters for toast notification
            return redirect(url_for('admin.orders', status='error', message='Order not found'))
        
        order_status = request.form.get('order_status')
        delivery_status = request.form.get('delivery_status')
        
        # Validate status changes based on payment status
        if order['PaymentStatus'] != 'Successful' and order_status in ['Shipped', 'Delivered']:
            # Using URL parameters for toast notification
            return redirect(url_for('admin.order_detail', order_id=order_id, status='error', message='Cannot ship or deliver orders with pending or failed payments'))
        
        # Validate delivery status based on order status
        if order_status == 'Cancelled' and delivery_status != 'Cancelled':
            delivery_status = 'Cancelled'
        elif order_status == 'Pending' and delivery_status in ['Out for Delivery', 'Delivered']:
            # Using URL parameters for toast notification
            return redirect(url_for('admin.order_detail', order_id=order_id, status='error', message='Cannot set delivery status to delivered for pending orders'))
        
        # Update order status
        update_query = """
        UPDATE `ORDER` 
        SET OrderStatus = %s, DeliveryStatus = %s
        WHERE OrderID = %s
        """
        execute_query(update_query, (order_status, delivery_status, order_id))
        
        # Using URL parameters for toast notification
        return redirect(url_for('admin.order_detail', order_id=order_id, status='success', message='Order status updated successfully'))
    except Exception as e:
        # Using URL parameters for toast notification
        return redirect(url_for('admin.order_detail', order_id=order_id, status='error', message=f'Error: {str(e)}'))

@admin.route('/products/update-stock/<int:product_id>', methods=['POST'])
def update_product_stock(product_id):
    try:
        # Check if product exists
        check_query = "SELECT * FROM PRODUCT WHERE ProductID = %s"
        product = fetch_one(check_query, (product_id,))
        
        if not product:
            return "Product not found", 404
        
        # Get form data
        stock = request.form.get('stock')
        
        # Basic validation
        if stock is None:
            return "Stock quantity is required", 400
        
        # Convert to integer and validate
        try:
            stock = int(stock)
            if stock < 0:
                stock = 0  # Ensure stock is not negative
        except ValueError:
            return "Stock must be a valid number", 400
        
        # Update product stock
        update_query = """
        UPDATE PRODUCT 
        SET Stock = %s
        WHERE ProductID = %s
        """
        execute_query(update_query, (stock, product_id))
        
        # For AJAX requests, still return a text response that the JavaScript will handle
        return "Product stock updated successfully", 200
    except Exception as e:
        print(f'Error updating product stock: {str(e)}')
        return f"Error: {str(e)}", 500

@admin.route('/users/add', methods=['POST'])
def add_user():
    try:
        # Get form data
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        role_id = request.form.get('role_id')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Basic validation
        if not all([first_name, last_name, email, phone, role_id, password, confirm_password]):
            # Using URL parameters for toast notification
            return redirect(url_for('admin.users', status='error', message='All fields are required'))
        
        if password != confirm_password:
            # Using URL parameters for toast notification
            return redirect(url_for('admin.users', status='error', message='Passwords do not match'))
        
        # Check if user with email already exists
        check_query = "SELECT * FROM USER WHERE Email = %s"
        existing_user = fetch_one(check_query, (email,))
        
        if existing_user:
            # Using URL parameters for toast notification
            return redirect(url_for('admin.users', status='error', message='User with this email already exists'))
        
        # Create new user
        now = datetime.datetime.now()
        insert_query = """
        INSERT INTO USER (RoleID, FirstName, LastName, Email, Phone, Password, CreatedDateTime) 
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        
        execute_query(insert_query, (role_id, first_name, last_name, email, phone, password, now))
        
        # Using URL parameters for toast notification
        return redirect(url_for('admin.users', status='success', message='User added successfully'))
    except Exception as e:
        # Using URL parameters for toast notification
        return redirect(url_for('admin.users', status='error', message=f'Error adding user: {str(e)}'))

# Note: This route returns HTTP response rather than redirecting since it's used with AJAX
@admin.route('/users/update/<int:user_id>', methods=['POST'])
def update_user(user_id):
    try:
        # Check if user exists
        check_query = "SELECT * FROM USER WHERE UserID = %s"
        user = fetch_one(check_query, (user_id,))
        
        if not user:
            return "User not found", 404
        
        # Get form data
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        role_id = request.form.get('role_id')
        
        # Basic validation
        if not all([first_name, last_name, email, phone, role_id]):
            return "All fields are required", 400
        
        # Email validation
        import re
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            return "Invalid email format. Must be name@domain.com", 400
        
        # Phone validation - strip all non-numeric characters and check for 10 digits
        cleaned_phone = re.sub(r'[^0-9]', '', phone)  # Remove all non-numeric characters
        if len(cleaned_phone) != 10:
            return "Invalid phone number. Must be 10 digits after removing special characters", 400
        
        # Check if email exists for another user
        if email != user['Email']:
            check_query = "SELECT * FROM USER WHERE Email = %s AND UserID != %s"
            existing_user = fetch_one(check_query, (email, user_id))
            
            if existing_user:
                return "Email already in use by another user", 400
        
        # Prevent changing role of your own account
        if int(user_id) == session.get('user_id') and int(role_id) != user['RoleID']:
            return "You cannot change your own role", 400
        
        # Update user
        update_query = """
        UPDATE USER 
        SET FirstName = %s, LastName = %s, Email = %s, Phone = %s, RoleID = %s
        WHERE UserID = %s
        """
        
        execute_query(update_query, (first_name, last_name, email, phone, role_id, user_id))
        
        return "User updated successfully", 200
    except Exception as e:
        print(f'Error updating user: {str(e)}')
        return f"Error updating user: {str(e)}", 500

# Note: This route returns JSON rather than redirecting since it's used with AJAX
@admin.route('/users/delete/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    try:
        # Prevent deleting your own account
        if session.get('user_id') == user_id:
            return {"success": False, "message": "You cannot delete your own account"}, 400
            
        # Check if user exists
        check_query = "SELECT * FROM USER WHERE UserID = %s"
        user = fetch_one(check_query, (user_id,))
        
        if not user:
            return {"success": False, "message": "User not found"}, 404
        
        # Check if user is an admin - optional security check
        if user['RoleID'] == 1 and session.get('user_id') != user_id:
            return {"success": False, "message": "Cannot delete other admin accounts"}, 400
            
        # Check if user has any orders
        orders_query = "SELECT * FROM `ORDER` WHERE UserID = %s LIMIT 1"
        user_orders = fetch_one(orders_query, (user_id,))
        
        if user_orders:
            return {"success": False, "message": "Cannot delete user with existing orders"}, 400
            
        # Delete user's addresses first (foreign key constraint)
        delete_addresses_query = "DELETE FROM ADDRESS WHERE UserID = %s"
        execute_query(delete_addresses_query, (user_id,))
        
        # Delete user
        delete_query = "DELETE FROM USER WHERE UserID = %s"
        execute_query(delete_query, (user_id,))
        
        return {"success": True, "message": "User deleted successfully"}, 200
    except Exception as e:
        print(f'Error deleting user: {str(e)}')
        return {"success": False, "message": f"Error deleting user: {str(e)}"}, 500