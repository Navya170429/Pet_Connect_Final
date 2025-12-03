# routes/cart.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from routes import execute_query, fetch_all, fetch_one
import datetime
from decimal import Decimal
import json
import re

cart = Blueprint('cart', __name__, url_prefix='/cart')

@cart.route('/')
def view():
    cart_items = []
    total = 0
    
    if 'cart' in session and session['cart']:
        try:
            # Process pets in cart
            pet_ids = [item['id'] for item in session['cart'] if item['type'] == 'pet']
            if pet_ids:
                # Get pet details
                pets_list = []
                for pet_id in pet_ids:
                    query = """
                    SELECT p.*, b.BreedName
                    FROM PET p
                    JOIN BREED b ON p.BreedID = b.BreedID
                    WHERE p.PetID = %s
                    """
                    pet = fetch_one(query, (pet_id,))
                    if pet:
                        pets_list.append(pet)
                
                # Build pet dictionary for easy lookup
                pet_dict = {pet['PetID']: pet for pet in pets_list}
                
                # Add pet items to cart_items
                for item in session['cart']:
                    if item['type'] == 'pet' and item['id'] in pet_dict:
                        pet = pet_dict[item['id']]
                        item_total = float(pet['Price']) * item['quantity']
                        total += item_total
                        
                        cart_items.append({
                            'id': pet['PetID'],
                            'BreedID':pet['BreedID'],
                            'name': pet['PetName'],
                            'breed': pet['BreedName'],
                            'price': float(pet['Price']),
                            'quantity': item['quantity'],
                            'total': item_total,
                            'type': 'pet'
                        })
            
            # Process products in cart
            product_ids = [item['id'] for item in session['cart'] if item['type'] == 'product']
            if product_ids:
                # Get product details
                products_list = []
                for product_id in product_ids:
                    query = """
                    SELECT p.*, c.CategoryName
                    FROM PRODUCT p
                    JOIN CATEGORY c ON p.CategoryID = c.CategoryID
                    WHERE p.ProductID = %s
                    """
                    product = fetch_one(query, (product_id,))
                    if product:
                        products_list.append(product)
                
                # Build product dictionary for easy lookup
                product_dict = {product['ProductID']: product for product in products_list}
                
                # Add product items to cart_items
                for item in session['cart']:
                    if item['type'] == 'product' and item['id'] in product_dict:
                        product = product_dict[item['id']]
                        item_total = float(product['Price']) * item['quantity']
                        total += item_total
                        
                        cart_items.append({
                            'id': product['ProductID'],
                            'name': product['ProductName'],
                            'category': product['CategoryName'],
                            'price': float(product['Price']),
                            'quantity': item['quantity'],
                            'total': item_total,
                            'type': 'product'
                        })
        except Exception as e:
            flash(f'Error loading cart: {str(e)}', 'danger')
    
    return render_template('cart/cart.html', cart_items=cart_items, total=total)

@cart.route('/add', methods=['POST'])
def add():
    if not request.is_json:
        return jsonify({'success': False, 'message': 'Invalid request format'})
    
    try:
        data = request.get_json()
        item_id = data.get('id')
        item_type = data.get('type')
        quantity = int(data.get('quantity', 1))
        
        if not item_id or not item_type:
            return jsonify({'success': False, 'message': 'Missing required fields'})
        
        # Initialize cart if it doesn't exist
        if 'cart' not in session:
            session['cart'] = []
        
        # Convert item_id to int to ensure consistency
        item_id = int(item_id)
        
        # Check if item exists in database
        if item_type == 'pet':
            query = "SELECT * FROM PET WHERE PetID = %s"
        else:
            query = "SELECT * FROM PRODUCT WHERE ProductID = %s"
        
        item = fetch_one(query, (item_id,))
        
        if not item:
            return jsonify({'success': False, 'message': 'Item not found'})
        
        # Check if item already in cart
        cart_item = next((item for item in session['cart'] 
                          if item['id'] == item_id and item['type'] == item_type), None)
        
        if cart_item:
            # Update quantity
            cart_item['quantity'] += quantity
        else:
            # Add new item
            session['cart'].append({
                'id': item_id,
                'type': item_type,
                'quantity': quantity
            })
        
        session.modified = True
        
        # Calculate total number of items in cart
        cart_count = sum(item['quantity'] for item in session['cart'])
        
        return jsonify({
            'success': True, 
            'message': 'Item added to cart successfully',
            'cart_count': cart_count
        })
    
    except Exception as e:
        print(f"Error adding to cart: {str(e)}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})
    
@cart.route('/add/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    # Add product to cart (form submission version)
    try:
        # Get product details
        query = "SELECT * FROM PRODUCT WHERE ProductID = %s"
        product = fetch_one(query, (product_id,))
        
        if not product:
            flash('Product not found', 'danger')
            return redirect(url_for('product.list'))
        
        # Initialize cart if needed
        if 'cart' not in session:
            session['cart'] = []
        
        # Check if product already in cart
        cart_item = next((item for item in session['cart'] 
                         if item['id'] == product_id and item['type'] == 'product'), None)
        
        if cart_item:
            # Update quantity
            cart_item['quantity'] += 1
        else:
            # Add new item
            session['cart'].append({
                'id': product_id,
                'type': 'product',
                'quantity': 1
            })
        
        session.modified = True
        flash('Product added to cart successfully', 'success')
        
    except Exception as e:
        flash(f'Error adding product to cart: {str(e)}', 'danger')
    
    return redirect(url_for('cart.view'))

@cart.route('/update', methods=['POST'])
def update():
    if not request.is_json:
        return jsonify({'success': False, 'message': 'Invalid request format'})
    
    try:
        data = request.get_json()
        item_id = int(data.get('id'))
        item_type = data.get('type')
        quantity = int(data.get('quantity', 1))
        
        if not item_id or not item_type:
            return jsonify({'success': False, 'message': 'Missing required fields'})
        
        if 'cart' not in session:
            return jsonify({'success': False, 'message': 'Cart is empty'})
        
        # Find and update item
        for item in session['cart']:
            if item['id'] == item_id and item['type'] == item_type:
                item['quantity'] = max(1, min(10, quantity))  # Limit quantity between 1 and 10
                session.modified = True
                break
        
        return jsonify({'success': True, 'message': 'Cart updated successfully'})
    
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@cart.route('/remove', methods=['POST'])
def remove():
    if not request.is_json:
        return jsonify({'success': False, 'message': 'Invalid request format'})
    
    try:
        data = request.get_json()
        item_id = int(data.get('id'))
        item_type = data.get('type')
        
        if not item_id or not item_type:
            return jsonify({'success': False, 'message': 'Missing required fields'})
        
        if 'cart' in session:
            # Remove item from cart
            session['cart'] = [item for item in session['cart'] 
                              if not (item['id'] == item_id and item['type'] == item_type)]
            session.modified = True
        
        return jsonify({'success': True, 'message': 'Item removed from cart'})
    
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@cart.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'logged_in' not in session:
        flash('Please log in to checkout', 'warning')
        return redirect(url_for('auth.login'))
    
    if 'cart' not in session or not session['cart']:
        flash('Your cart is empty', 'info')
        return redirect(url_for('cart.view'))
    
    # Get cart items and total
    cart_items = []
    total = 0.0  # Use float for calculations
    
    try:
        # Process pets in cart
        pet_ids = [item['id'] for item in session['cart'] if item['type'] == 'pet']
        if pet_ids:
            # Get pet details
            pets_list = []
            for pet_id in pet_ids:
                query = """
                SELECT p.*, b.BreedName
                FROM PET p
                JOIN BREED b ON p.BreedID = b.BreedID
                WHERE p.PetID = %s
                """
                pet = fetch_one(query, (pet_id,))
                if pet:
                    pets_list.append(pet)
            
            # Build pet dictionary for easy lookup
            pet_dict = {pet['PetID']: pet for pet in pets_list}
            
            # Add pet items to cart_items
            for item in session['cart']:
                if item['type'] == 'pet' and item['id'] in pet_dict:
                    pet = pet_dict[item['id']]
                    pet_price = float(pet['Price'])  # Convert to float
                    item_total = pet_price * item['quantity']
                    total += item_total
                    
                    cart_items.append({
                        'id': pet['PetID'],
                        'name': pet['PetName'],
                        'breed': pet['BreedName'],
                        'price': pet_price,
                        'quantity': item['quantity'],
                        'total': item_total,
                        'type': 'pet'
                    })
        
        # Process products in cart
        product_ids = [item['id'] for item in session['cart'] if item['type'] == 'product']
        if product_ids:
            # Get product details
            products_list = []
            for product_id in product_ids:
                query = """
                SELECT p.*, c.CategoryName
                FROM PRODUCT p
                JOIN CATEGORY c ON p.CategoryID = c.CategoryID
                WHERE p.ProductID = %s
                """
                product = fetch_one(query, (product_id,))
                if product:
                    products_list.append(product)
            
            # Build product dictionary for easy lookup
            product_dict = {product['ProductID']: product for product in products_list}
            
            # Add product items to cart_items
            for item in session['cart']:
                if item['type'] == 'product' and item['id'] in product_dict:
                    product = product_dict[item['id']]
                    product_price = float(product['Price'])  # Convert to float
                    item_total = product_price * item['quantity']
                    total += item_total
                    
                    cart_items.append({
                        'id': product['ProductID'],
                        'name': product['ProductName'],
                        'category': product['CategoryName'],
                        'price': product_price,
                        'quantity': item['quantity'],
                        'total': item_total,
                        'type': 'product'
                    })
        
        # Calculate tax and grand total (all as float)
        tax_rate = 0.08  # 8% tax
        tax_amount = round(total * tax_rate, 2)
        grand_total = round(total + tax_amount, 2)
        
        # Get user's addresses
        address_query = """
        SELECT * FROM ADDRESS
        WHERE UserID = %s
        ORDER BY CurrentYesOrNo DESC
        """
        user_addresses = fetch_all(address_query, (session['user_id'],))
        
        # Check if there's a default address
        default_address = next((addr for addr in user_addresses if addr['CurrentYesOrNo']), None)
        
        if request.method == 'POST':
            try:
                # Get form data with validation
                payment_method = request.form.get('payment_method')
                address_id = request.form.get('address_id')
                save_address = request.form.get('save_address') == 'on'
                
                # Validate card expiry date
                card_expiry = request.form.get('card_expiry')
                if payment_method in ['Credit Card', 'Debit Card']:
                    if not validate_card_expiry(card_expiry):
                        flash('Please enter a valid expiration month', 'danger')
                        return render_template('cart/checkout.html', 
                                              cart_items=cart_items,
                                              total=total,
                                              tax_amount=tax_amount,
                                              grand_total=grand_total,
                                              user_addresses=user_addresses,
                                              default_address=default_address)
                
                # Basic form validation
                if not payment_method:
                    flash('Please select a payment method', 'danger')
                    return render_template('cart/checkout.html', 
                                          cart_items=cart_items,
                                          total=total,
                                          tax_amount=tax_amount,
                                          grand_total=grand_total,
                                          user_addresses=user_addresses,
                                          default_address=default_address)
                
                # Make sure address_id is specified if user has addresses
                if user_addresses and not address_id:
                    flash('Please select an address', 'danger')
                    return render_template('cart/checkout.html', 
                                          cart_items=cart_items,
                                          total=total,
                                          tax_amount=tax_amount,
                                          grand_total=grand_total,
                                          user_addresses=user_addresses,
                                          default_address=default_address)
                
                # Process new address if selected
                if address_id == 'new':
                    street1 = request.form.get('street1')
                    street2 = request.form.get('street2', '')
                    city = request.form.get('city')
                    state = request.form.get('state')
                    zip_code = request.form.get('zip')
                    
                    if not all([street1, city, state, zip_code]):
                        flash('Please fill in all required address fields', 'danger')
                        return render_template('cart/checkout.html', 
                                              cart_items=cart_items,
                                              total=total,
                                              tax_amount=tax_amount,
                                              grand_total=grand_total,
                                              user_addresses=user_addresses,
                                              default_address=default_address)
                    
                    # If setting as default, update all existing addresses
                    if save_address:
                        reset_query = """
                        UPDATE ADDRESS 
                        SET CurrentYesOrNo = 0 
                        WHERE UserID = %s
                        """
                        execute_query(reset_query, (session['user_id'],))
                    
                    # Insert new address
                    address_query = """
                    INSERT INTO ADDRESS (UserID, Street1, Street2, City, State, Zip, CurrentYesOrNo)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """
                    address_id = execute_query(address_query, (
                        session['user_id'],
                        street1,
                        street2,
                        city,
                        state,
                        zip_code,
                        1 if save_address else 0
                    ))
                
                # Create payment record
                payment_query = """
                INSERT INTO PAYMENT (PaymentMethod, Amount, Date, Status)
                VALUES (%s, %s, %s, %s)
                """
                payment_date = datetime.datetime.now()
                payment_status = 'Successful'  # In a real app, this would depend on payment processing
                
                payment_id = execute_query(payment_query, (
                    payment_method,
                    grand_total,
                    payment_date,
                    payment_status
                ))
                
                # Create order
                order_query = """
                INSERT INTO `ORDER` (UserID, PaymentID, OrderedDate, TotalAmount, OrderStatus, DeliveryStatus, DeliveryDate)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                order_date = datetime.datetime.now()
                delivery_date = order_date + datetime.timedelta(days=7)  # Estimated delivery in 7 days
                
                order_id = execute_query(order_query, (
                    session['user_id'],
                    payment_id,
                    order_date,
                    grand_total,
                    'Pending',  # Initial order status
                    'Pending',  # Initial delivery status
                    delivery_date
                ))
                
                # Process cart items
                for item in session['cart']:
                    if item['type'] == 'pet':
                        # Add to OrderPet table
                        pet_query = "SELECT Price FROM PET WHERE PetID = %s"
                        pet = fetch_one(pet_query, (item['id'],))
                        
                        if pet:
                            pet_price = float(pet['Price'])  # Convert to float
                            total_item_amount = pet_price * item['quantity']
                            order_pet_query = """
                            INSERT INTO ORDERPET (OrderID, PetID, Quantity, TotalItemAmount)
                            VALUES (%s, %s, %s, %s)
                            """
                            execute_query(order_pet_query, (
                                order_id,
                                item['id'],
                                item['quantity'],
                                total_item_amount
                            ))
                    else:
                        # Add to OrderProduct table
                        product_query = "SELECT Price, Stock FROM PRODUCT WHERE ProductID = %s"
                        product = fetch_one(product_query, (item['id'],))
                        
                        if product:
                            product_price = float(product['Price'])  # Convert to float
                            total_item_amount = product_price * item['quantity']
                            order_product_query = """
                            INSERT INTO ORDERPRODUCT (OrderID, ProductID, Quantity, TotalItemAmount)
                            VALUES (%s, %s, %s, %s)
                            """
                            execute_query(order_product_query, (
                                order_id,
                                item['id'],
                                item['quantity'],
                                total_item_amount
                            ))
                            
                            # Update product stock
                            new_stock = max(0, product['Stock'] - item['quantity'])  # Ensure stock doesn't go below 0
                            update_stock_query = """
                            UPDATE PRODUCT SET Stock = %s WHERE ProductID = %s
                            """
                            execute_query(update_stock_query, (new_stock, item['id']))
                
                # Clear the cart
                session.pop('cart', None)
                
                flash('Order #' + str(order_id) + ' placed successfully! Thank you for your purchase.', 'success')
                
                # Redirect to order success page with order ID
                return redirect(url_for('cart.order_success', order_id=order_id))
                
            except Exception as e:
                import traceback
                print(f"Error processing checkout: {str(e)}")
                print(traceback.format_exc())
                flash(f'Error processing order: {str(e)}', 'danger')
                return render_template('cart/checkout.html', 
                                      cart_items=cart_items,
                                      total=total,
                                      tax_amount=tax_amount,
                                      grand_total=grand_total,
                                      user_addresses=user_addresses,
                                      default_address=default_address)
        
        return render_template('cart/checkout.html', 
                              cart_items=cart_items,
                              total=total,
                              tax_amount=tax_amount,
                              grand_total=grand_total,
                              user_addresses=user_addresses,
                              default_address=default_address)
                              
    except Exception as e:
        import traceback
        print(f"Error in checkout route: {str(e)}")
        print(traceback.format_exc())
        flash(f'Error processing checkout: {str(e)}', 'danger')
        return redirect(url_for('cart.view'))

def validate_card_expiry(expiry_date):
    """Validate that the card expiry date is in the correct format and is in the future."""
    if not expiry_date or not re.match(r'^\d{2}/\d{2}', expiry_date):
        return False
    
    try:
        month, year = expiry_date.split('/')
        month = int(month)
        year = 2000 + int(year)  # Convert YY to 20YY
        
        # Check if month is valid
        if month < 1 or month > 12:
            return False
        
        # Create date objects for comparison
        expiry_date = datetime.date(year, month, 1)
        today = datetime.date.today()
        
        # Compare by moving to the first day of the month
        first_day_of_today_month = datetime.date(today.year, today.month, 1)
        
        # Card is valid if the expiry month is in the future
        return expiry_date >= first_day_of_today_month
        
    except (ValueError, IndexError):
        return False

@cart.route('/process-checkout', methods=['POST'])
def process_checkout():
    # Just redirect to test if this works
    flash('Checkout processed!', 'success')
    return redirect(url_for('main.index'))

@cart.route('/order-success/<int:order_id>')
def order_success(order_id):
    try:
        # Fetch order details
        order_query = """
        SELECT o.*, p.Status as PaymentStatus
        FROM `ORDER` o
        JOIN PAYMENT p ON o.PaymentID = p.PaymentID
        WHERE o.OrderID = %s AND o.UserID = %s
        """
        order = fetch_one(order_query, (order_id, session['user_id']))
        
        if not order:
            flash('Order not found', 'danger')
            return redirect(url_for('main.index'))
        
        return render_template('cart/order_success.html', order=order)
    except Exception as e:
        import traceback
        print(f"Error in order_success route: {str(e)}")
        print(traceback.format_exc())
        flash(f'Error loading order details: {str(e)}', 'danger')
        return redirect(url_for('main.index'))