import calendar
import collections
from datetime import date, datetime, timedelta
from functools import wraps
import re
from flask import Flask, jsonify, render_template, request, redirect, url_for, session, flash
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

from calendar import monthrange
app = Flask(__name__)
app.secret_key = 'your_secret_key'

try:
    db = mysql.connector.connect(
        host="127.0.0.1",
        user="root",
        password="Fn2025-1",
        database="petstore"
    )
    db.autocommit = False
    cursor = db.cursor(dictionary=True)
    print("Database connection successful.")
except mysql.connector.Error as err:
    print(f"Error connecting to database: {err}")
    exit()


def login_required(role="any"):
    """Decorator to protect routes that require login."""

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('You must be logged in to view this page.', 'danger')
                return redirect(url_for('login'))
            if role != "any" and session.get('role') != role:
                flash(f'You must be a {role} to perform this action.', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)

        return decorated_function

    return decorator


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        query = "SELECT * FROM Users WHERE username = %s AND role = %s"
        cursor.execute(query, (username, role))
        user = cursor.fetchone()
        if user and check_password_hash(user['password_hash'], password):
            user_id = user['user_id']
            user_name = 'User'
            if user['role'] == 'customer':
                cursor.execute("SELECT first_name FROM Customer WHERE user_id = %s", (user_id,))
                customer_info = cursor.fetchone()
                if customer_info: user_name = customer_info['first_name']
            elif user['role'] in ['vet', 'manager']:
                cursor.execute("SELECT first_name FROM Staff WHERE user_id = %s", (user_id,))
                staff_info = cursor.fetchone()
                if staff_info: user_name = staff_info['first_name']
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['name'] = user_name
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username, password, or role. Please try again.', 'danger')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been successfully logged out.', 'success')
    return redirect(url_for('index'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        cursor.execute("SELECT * FROM Users WHERE username = %s OR email = %s", (username, email))
        if cursor.fetchone():
            flash('Username or email already exists. Please choose another.', 'danger')
            return redirect(url_for('register'))
        hashed_password = generate_password_hash(password)
        try:
            user_sql = "INSERT INTO Users (username, email, password_hash, role) VALUES (%s, %s, %s, %s)"
            cursor.execute(user_sql, (username, email, hashed_password, role))
            new_user_id = cursor.lastrowid
            if role == 'customer':
                cust_sql = "INSERT INTO Customer (user_id, first_name, last_name, address, phone_number, date_of_birth) VALUES (%s, %s, %s, %s, %s, %s)"
                cursor.execute(cust_sql,
                               (new_user_id, request.form['first_name_customer'], request.form['last_name_customer'],
                                request.form.get('address_customer'), request.form.get('phone_customer'),
                                request.form.get('dob_customer') or None))
            elif role in ['manager', 'vet']:
                position = 'Manager' if role == 'manager' else 'Veterinarian'
                staff_sql = "INSERT INTO Staff (user_id, first_name, last_name, position, hire_date, salary) VALUES (%s, %s, %s, %s, %s, %s)"
                cursor.execute(staff_sql,
                               (new_user_id, request.form[f'first_name_{role}'], request.form[f'last_name_{role}'],
                                position, request.form.get(f'hire_date_{role}') or None,
                                request.form.get(f'salary_{role}') or None))
                new_staff_id = cursor.lastrowid
                if role == 'manager':
                    cursor.execute("INSERT INTO Manager (staff_id) VALUES (%s)", (new_staff_id,))
                elif role == 'vet':
                    vet_sql = "INSERT INTO Vet (staff_id, license_number, license_expiry_date) VALUES (%s, %s, %s)"
                    cursor.execute(vet_sql, (new_staff_id, request.form['license_number_vet'],
                                             request.form.get('license_expiry_vet') or None))
            db.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except mysql.connector.Error as err:
            db.rollback()
            flash(f'An error occurred: {err}.', 'danger')
            return redirect(url_for('register'))
    return render_template('register.html')


@app.route('/pets')
def pets():
    cursor.execute("SELECT species_id, name FROM Species ORDER BY name")
    all_species = cursor.fetchall()
    cursor.execute("SELECT breed_id, name FROM Breed ORDER BY name")
    all_breeds = cursor.fetchall()
    query = """
            SELECT sp.store_pet_id, \
                   sp.price, \
                   p.pet_id, \
                   p.name, \
                   p.age, \
                   p.gender, \
                   p.image_url,
                   s.name AS species_name, \
                   b.name AS breed_name
            FROM Store_Pet sp
                     JOIN Pet p ON sp.pet_id = p.pet_id
                     JOIN Species s ON p.species_id = s.species_id
                     LEFT JOIN Breed b ON p.breed_id = b.breed_id
            WHERE sp.status = 'available' \
            """
    filters, params = [], []
    if request.args.get('gender'):
        filters.append("p.gender = %s");
        params.append(request.args.get('gender'))
    if request.args.get('min_age'):
        filters.append("p.age >= %s");
        params.append(int(request.args.get('min_age')))
    if request.args.get('max_age'):
        filters.append("p.age <= %s");
        params.append(int(request.args.get('max_age')))
    if request.args.get('min_fee'):
        filters.append("sp.price >= %s");
        params.append(float(request.args.get('min_fee')))
    if request.args.get('max_fee'):
        filters.append("sp.price <= %s");
        params.append(float(request.args.get('max_fee')))
    if request.args.getlist('species'):
        placeholders = ', '.join(['%s'] * len(request.args.getlist('species')))
        filters.append(f"p.species_id IN ({placeholders})");
        params.extend(request.args.getlist('species'))
    if request.args.getlist('breeds'):
        placeholders = ', '.join(['%s'] * len(request.args.getlist('breeds')))
        filters.append(f"p.breed_id IN ({placeholders})");
        params.extend(request.args.getlist('breeds'))
    if filters:
        query += " AND " + " AND ".join(filters)
    query += " ORDER BY sp.date_arrived DESC"
    cursor.execute(query, params)
    available_pets = cursor.fetchall()
    return render_template('pets.html', pets=available_pets, all_species=all_species, all_breeds=all_breeds,
                           s_values=request.args)


@app.route('/adopt/checkout/<int:store_pet_id>', methods=['GET', 'POST'])
@login_required(role="customer")
def adoption_checkout(store_pet_id):

    query = """
            SELECT sp.store_pet_id, sp.price AS adoption_fee, p.name, p.image_url
            FROM Store_Pet sp
                     JOIN Pet p ON sp.pet_id = p.pet_id
            WHERE sp.store_pet_id = %s \
              AND sp.status = 'available' \
            """
    cursor.execute(query, (store_pet_id,))
    pet = cursor.fetchone()

    if not pet:
        flash("This pet is not available for adoption.", "warning")
        return redirect(url_for('pets'))

    if request.method == 'POST':
        cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
        customer = cursor.fetchone()
        customer_id = customer['customer_id']

        payment_type_name = request.form.get('payment_method')
        billing_address = request.form.get('billing_address')

        try:

            method_id = None
            cursor.execute("SELECT payment_type_id FROM Payment_Type WHERE name = %s", (payment_type_name,))
            payment_type = cursor.fetchone()
            payment_type_id = payment_type['payment_type_id'] if payment_type else 1

            if payment_type_name == 'Credit Card':
                cardholder_name = request.form.get('cardholder_name')
                card_number = request.form.get('card_number', '')
                expiry_date = request.form.get('expiry_date')

                if not all([cardholder_name, card_number, expiry_date]):
                    flash("Please fill in all credit card fields.", "danger")
                    return redirect(url_for('adoption_checkout', store_pet_id=store_pet_id))

                method_sql = "INSERT INTO Payment_Method (customer_id, payment_type_id, card_last_four, expiry_date, cardholder_name, billing_address) VALUES (%s, %s, %s, %s, %s, %s)"
                cursor.execute(method_sql,
                               (customer_id, payment_type_id, card_number[-4:], expiry_date, cardholder_name,
                                billing_address))
                method_id = cursor.lastrowid

            adoption_sql = "INSERT INTO Adoption (store_pet_id, customer_id, adoption_fee) VALUES (%s, %s, %s)"
            cursor.execute(adoption_sql, (store_pet_id, customer_id, pet['adoption_fee']))
            adoption_id = cursor.lastrowid

            payment_sql = "INSERT INTO Payment (adoption_id, payment_type_id, method_id, amount, status) VALUES (%s, %s, %s, %s, 'completed')"
            cursor.execute(payment_sql, (adoption_id, payment_type_id, method_id, pet['adoption_fee']))

            cursor.execute("UPDATE Store_Pet SET status = 'adopted' WHERE store_pet_id = %s", (store_pet_id,))

            pet_id_query = "SELECT pet_id FROM Store_Pet WHERE store_pet_id = %s"
            cursor.execute(pet_id_query, (store_pet_id,))
            pet_result = cursor.fetchone()
            pet_id = pet_result['pet_id']

            cursor.execute("INSERT INTO Customer_Pet (pet_id, customer_id) VALUES (%s, %s)", (pet_id, customer_id))

            db.commit()

            flash(f"Congratulations on adopting {pet['name']}! Welcome to the family.", "success")
            return redirect(url_for('index'))

        except mysql.connector.Error as err:
            db.rollback()
            flash(f"An error occurred during adoption: {err}", "danger")
            return redirect(url_for('adoption_checkout', store_pet_id=store_pet_id))

    return render_template('adoption_checkout.html', pet=pet)


@app.route('/products')
def products():

    sort_by = request.args.get('sort_by', 'newest')
    cursor.execute("SELECT species_id, name FROM Species ORDER BY name")
    all_species = cursor.fetchall()

    base_query = "SELECT p.*, pt.type_name FROM Product p JOIN Product_Type pt ON p.type_id = pt.type_id WHERE p.status = 'active'"

    sort_options = {'price_asc': 'ORDER BY p.price ASC', 'price_desc': 'ORDER BY p.price DESC',
                    'oldest': 'ORDER BY p.product_id ASC', 'newest': 'ORDER BY p.product_id DESC'}
    order_by_clause = sort_options.get(sort_by, sort_options['newest'])
    final_query = f"{base_query} {order_by_clause}"
    cursor.execute(final_query)
    product_list = cursor.fetchall()

    return render_template('products/products.html', products=product_list, species_list=all_species,
                           current_sort=sort_by)


def get_products_for_species(species_id):

    products_by_type = collections.OrderedDict()
    cursor.execute("SELECT type_id, type_name FROM Product_Type ORDER BY type_name")
    product_types = cursor.fetchall()

    for p_type in product_types:

        query = """
                SELECT p.* \
                FROM Product p \
                         JOIN Product_Species ps ON p.product_id = ps.product_id
                WHERE p.type_id = %s \
                  AND ps.species_id = %s \
                  AND p.status = 'active' \
                """
        cursor.execute(query, (p_type['type_id'], species_id))
        products = cursor.fetchall()
        if products:
            products_by_type[p_type['type_name']] = products

    return products_by_type


@app.route('/products/species/<string:species_name>')
def species_products(species_name):
    cursor.execute("SELECT species_id FROM Species WHERE LOWER(name) = LOWER(%s)", (species_name,))
    species_result = cursor.fetchone()
    if not species_result:
        flash(f"Sorry, we don't have a product category for '{species_name}'.", 'warning')
        return redirect(url_for('products'))
    species_id = species_result['species_id']
    products_grouped = get_products_for_species(species_id=species_id)
    return render_template('products/species_products.html', products_by_type=products_grouped,
                           species_name=species_name.capitalize())


def get_customer_cart(customer_id):

    cursor.execute("SELECT cart_id FROM Shopping_Cart WHERE customer_id = %s AND status = 'active'", (customer_id,))
    cart = cursor.fetchone()

    if cart:
        return cart['cart_id']
    else:

        cursor.execute("INSERT INTO Shopping_Cart (customer_id, status) VALUES (%s, 'active')", (customer_id,))
        db.commit()
        return cursor.lastrowid


@app.route('/cart/add/<int:product_id>', methods=['POST'])
@login_required(role="customer")
def add_to_cart(product_id):
    quantity_to_add = int(request.form.get('quantity', 1))

    cursor.execute("SELECT name, stock, price FROM Product WHERE product_id = %s", (product_id,))
    product = cursor.fetchone()

    if not product:
        flash("Product not found!", "danger")
        return redirect(url_for('products'))

    if product['stock'] < quantity_to_add:
        flash(f"Sorry, only {product['stock']} of '{product['name']}' left in stock.", "warning")
        return redirect(request.referrer or url_for('products'))

    cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
    customer = cursor.fetchone();
    customer_id = customer['customer_id']
    cart_id = get_customer_cart(customer_id)

    cursor.execute("SELECT cart_item_id, quantity FROM Cart_Item WHERE cart_id = %s AND product_id = %s",
                   (cart_id, product_id))
    item = cursor.fetchone()

    if item and (item['quantity'] + quantity_to_add > product['stock']):
        flash(f"Not enough stock for '{product['name']}'.", "warning")
        return redirect(request.referrer or url_for('products'))

    if item:
        cursor.execute("UPDATE Cart_Item SET quantity = quantity + %s WHERE cart_item_id = %s",
                       (quantity_to_add, item['cart_item_id']))
    else:

        cursor.execute(
            "INSERT INTO Cart_Item (cart_id, product_id, quantity, price_at_addition) VALUES (%s, %s, %s, %s)",
            (cart_id, product_id, quantity_to_add, product['price']))

    db.commit()
    flash(f"Added '{product['name']}' to your cart!", "success")
    return redirect(request.referrer or url_for('products'))


@app.route('/cart')
@login_required(role="customer")
def view_cart():
    """Displays the contents of the customer's shopping cart."""
    cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
    customer = cursor.fetchone()
    customer_id = customer['customer_id']
    cart_id = get_customer_cart(customer_id)

    query = """
            SELECT ci.cart_item_id, ci.quantity, p.product_id, p.name, p.price, p.image_url
            FROM Cart_Item ci
                     JOIN Product p ON ci.product_id = p.product_id
            WHERE ci.cart_id = %s \
            """
    cursor.execute(query, (cart_id,))
    cart_items = cursor.fetchall()

    total = sum(item['price'] * item['quantity'] for item in cart_items)

    return render_template('cart.html', cart_items=cart_items, total=total)


@app.route('/cart/update/<int:cart_item_id>', methods=['POST'])
@login_required(role="customer")
def update_cart_item(cart_item_id):
    """Updates the quantity of an item in the cart."""
    new_quantity = int(request.form.get('quantity', 1))
    if new_quantity > 0:
        cursor.execute("UPDATE Cart_Item SET quantity = %s WHERE cart_item_id = %s", (new_quantity, cart_item_id))
    else:

        cursor.execute("DELETE FROM Cart_Item WHERE cart_item_id = %s", (cart_item_id,))
    db.commit()
    flash("Cart updated successfully.", "success")
    return redirect(url_for('view_cart'))


@app.route('/cart/remove/<int:cart_item_id>', methods=['POST'])
@login_required(role="customer")
def remove_from_cart(cart_item_id):
    """Removes an item from the cart completely."""
    cursor.execute("DELETE FROM Cart_Item WHERE cart_item_id = %s", (cart_item_id,))
    db.commit()
    flash("Item removed from cart.", "success")
    return redirect(url_for('view_cart'))


@app.route('/checkout', methods=['GET', 'POST'])
@login_required(role="customer")
def checkout():
    cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
    customer = cursor.fetchone()
    if not customer:
        flash("Could not find customer profile.", "danger")
        return redirect(url_for('index'))
    customer_id = customer['customer_id']

    cart_id = get_customer_cart(customer_id)
    cursor.execute(
        "SELECT ci.*, p.price, p.name, p.stock FROM Cart_Item ci JOIN Product p ON ci.product_id = p.product_id WHERE ci.cart_id = %s",
        (cart_id,))
    cart_items = cursor.fetchall()

    if not cart_items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for('view_cart'))

    for item in cart_items:
        if item['quantity'] > item['stock']:
            flash(f"Item '{item['name']}' is out of stock. Please update your cart.", "danger")
            return redirect(url_for('view_cart'))

    total_amount = sum(item['price'] * item['quantity'] for item in cart_items)

    if request.method == 'POST':
        shipping_address = request.form.get('address')
        payment_type_name = request.form.get('payment_method').strip()

        try:

            cursor.execute("SELECT payment_type_id FROM Payment_Type WHERE LOWER(name) = LOWER(%s)",
                           (payment_type_name,))
            payment_type = cursor.fetchone()
            if not payment_type:
                flash(f"Payment type '{payment_type_name}' is not supported.", "danger")
                return redirect(url_for('checkout'))
            payment_type_id = payment_type['payment_type_id']

            method_id = None
            if payment_type_name.lower() == 'credit card':
                cardholder_name = request.form.get('cardholder_name')
                card_number = request.form.get('card_number', '').replace(' ', '')
                expiry_date = request.form.get('expiry_date')
                method_sql = "INSERT INTO Payment_Method (customer_id, payment_type_id, card_last_four, expiry_date, cardholder_name, billing_address) VALUES (%s, %s, %s, %s, %s, %s)"
                cursor.execute(method_sql,
                               (customer_id, payment_type_id, card_number[-4:], expiry_date, cardholder_name,
                                shipping_address))
                method_id = cursor.lastrowid

            order_sql = "INSERT INTO Orders (customer_id, total_amount, shipping_address, status) VALUES (%s, %s, %s, 'processing')"
            cursor.execute(order_sql, (customer_id, total_amount, shipping_address))
            order_id = cursor.lastrowid

            for item in cart_items:
                order_item_sql = "INSERT INTO Order_Item (order_id, product_id, quantity, unit_price, total_price) VALUES (%s, %s, %s, %s, %s)"
                cursor.execute(order_item_sql, (order_id, item['product_id'], item['quantity'], item['price'],
                                                item['price'] * item['quantity']))

                stock_update_sql = "UPDATE Product SET stock = stock - %s WHERE product_id = %s"
                cursor.execute(stock_update_sql, (item['quantity'], item['product_id']))

            payment_sql = "INSERT INTO Payment (order_id, adoption_id, payment_type_id, method_id, amount, status) VALUES (%s, NULL, %s, %s, %s, 'completed')"
            cursor.execute(payment_sql, (order_id, payment_type_id, method_id, total_amount))

            cursor.execute("DELETE FROM Cart_Item WHERE cart_id = %s", (cart_id,))
            cursor.execute("UPDATE Shopping_Cart SET status = 'ordered' WHERE cart_id = %s", (cart_id,))

            db.commit()

            flash("Thank you for your order! It has been placed successfully.", "success")
            return redirect(url_for('index'))

        except mysql.connector.Error as err:
            db.rollback()
            flash(f"An error occurred during checkout: {err}", "danger")
            return redirect(url_for('checkout'))

    return render_template('checkout.html', cart_items=cart_items, total=total_amount)


@app.route('/manager/dashboard')
@login_required(role="manager")
def manager_dashboard():
    """Displays the main dashboard for the manager."""
    return render_template('manager/dashboard.html')


@app.route('/manager/products')
@login_required(role="manager")
def manage_products():

    status_filter = request.args.get('status', 'active')

    query = "SELECT p.*, pt.type_name FROM Product p JOIN Product_Type pt ON p.type_id = pt.type_id WHERE p.status = %s ORDER BY p.product_id"
    cursor.execute(query, (status_filter,))
    all_products = cursor.fetchall()

    return render_template('manager/manage_products.html', products=all_products, current_status=status_filter)


@app.route('/manager/product/add', methods=['GET', 'POST'])
@login_required(role="manager")
def add_product():
    """Handles adding a new product and creating an initial inventory log."""
    if request.method == 'POST':
        try:

            form_data = {
                'name': request.form['name'],
                'price': float(request.form['price']),
                'cost_price': float(request.form['cost_price']),
                'stock': int(request.form.get('stock', 0)),
                'description': request.form.get('description'),
                'type_id': request.form['type_id'],
                'min_stock_level': int(request.form.get('min_stock_level', 0)),
                'weight': request.form.get('weight') or None,
                'expiry_date': request.form.get('expiry_date') or None,
                'image_url': request.form.get('image_url')
            }

            sql = "INSERT INTO Product (name, description, type_id, price, cost_price, stock, min_stock_level, weight, expiry_date, image_url) VALUES (%(name)s, %(description)s, %(type_id)s, %(price)s, %(cost_price)s, %(stock)s, %(min_stock_level)s, %(weight)s, %(expiry_date)s, %(image_url)s)"
            cursor.execute(sql, form_data)
            new_product_id = cursor.lastrowid

            if form_data['stock'] > 0:
                total_cost = form_data['stock'] * form_data['cost_price']
                log_sql = "INSERT INTO InventoryLog (product_id, quantity_added, cost_per_item, total_cost, notes) VALUES (%s, %s, %s, %s, %s)"
                cursor.execute(log_sql, (new_product_id, form_data['stock'], form_data['cost_price'], total_cost,
                                         'Initial stock'))

            selected_species_ids = request.form.getlist('species')
            if selected_species_ids:
                species_link_sql = "INSERT INTO Product_Species (product_id, species_id) VALUES (%s, %s)"
                species_data = [(new_product_id, s_id) for s_id in selected_species_ids]
                cursor.executemany(species_link_sql, species_data)

            db.commit()
            flash(f"Product '{form_data['name']}' added successfully!", "success")
            return redirect(url_for('manage_products'))
        except mysql.connector.Error as err:
            db.rollback()
            flash(f"Error adding product: {err}", "danger")

    cursor.execute("SELECT * FROM Product_Type ORDER BY type_name")
    product_types = cursor.fetchall()
    cursor.execute("SELECT * FROM Species ORDER BY name")
    all_species = cursor.fetchall()
    return render_template('manager/product_form.html', action="Add", types=product_types, all_species=all_species,
                           product={}, linked_species=[])


@app.route('/manager/product/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required(role="manager")
def edit_product(product_id):
    """Handles editing a product and logs any increase in stock."""
    cursor.execute("SELECT stock FROM Product WHERE product_id = %s", (product_id,))
    current_product = cursor.fetchone()
    old_stock = current_product['stock'] if current_product else 0

    if request.method == 'POST':
        try:

            form_data = {
                'product_id': product_id,
                'name': request.form['name'],
                'price': float(request.form['price']),
                'cost_price': float(request.form['cost_price']),
                'stock': int(request.form.get('stock', 0)),
                'description': request.form.get('description'), 'type_id': request.form['type_id'],
                'min_stock_level': int(request.form.get('min_stock_level', 0)),
                'weight': request.form.get('weight') or None,
                'expiry_date': request.form.get('expiry_date') or None, 'image_url': request.form.get('image_url')
            }

            sql = "UPDATE Product SET name=%(name)s, description=%(description)s, type_id=%(type_id)s, price=%(price)s, cost_price=%(cost_price)s, stock=%(stock)s, min_stock_level=%(min_stock_level)s, weight=%(weight)s, expiry_date=%(expiry_date)s, image_url=%(image_url)s WHERE product_id=%(product_id)s"
            cursor.execute(sql, form_data)

            new_stock = form_data['stock']
            if new_stock > old_stock:
                quantity_added = new_stock - old_stock
                total_cost = quantity_added * form_data['cost_price']
                log_sql = "INSERT INTO InventoryLog (product_id, quantity_added, cost_per_item, total_cost, notes) VALUES (%s, %s, %s, %s, %s)"
                cursor.execute(log_sql,
                               (product_id, quantity_added, form_data['cost_price'], total_cost, 'Manual stock update'))

            selected_species_ids = request.form.getlist('species')
            cursor.execute("DELETE FROM Product_Species WHERE product_id = %s", (product_id,))
            if selected_species_ids:
                species_link_sql = "INSERT INTO Product_Species (product_id, species_id) VALUES (%s, %s)"
                species_data = [(product_id, s_id) for s_id in selected_species_ids]
                cursor.executemany(species_link_sql, species_data)

            db.commit()
            flash(f"Product '{form_data['name']}' updated successfully!", "success")
            return redirect(url_for('manage_products'))
        except mysql.connector.Error as err:
            db.rollback()
            flash(f"Error updating product: {err}", "danger")

    cursor.execute("SELECT * FROM Product WHERE product_id = %s", (product_id,))
    product = cursor.fetchone()
    cursor.execute("SELECT * FROM Product_Type ORDER BY type_name")
    product_types = cursor.fetchall()
    cursor.execute("SELECT * FROM Species ORDER BY name")
    all_species = cursor.fetchall()
    cursor.execute("SELECT species_id FROM Product_Species WHERE product_id = %s", (product_id,))
    linked_species_results = cursor.fetchall()
    linked_species_ids = [s['species_id'] for s in linked_species_results]

    return render_template('manager/product_form.html', action="Edit", product=product, types=product_types,
                           all_species=all_species, linked_species=linked_species_ids)


@app.route('/manager/product/archive/<int:product_id>', methods=['POST'])
@login_required(role="manager")
def archive_product(product_id):
    """Sets a product's status to 'archived'."""
    try:
        cursor.execute("UPDATE Product SET status = 'archived' WHERE product_id = %s", (product_id,))
        db.commit()
        flash("Product archived successfully. It will no longer appear on the public site.", "success")
    except mysql.connector.Error as err:
        flash(f"Error archiving product: {err}", "danger")
        db.rollback()
    return redirect(url_for('manage_products'))


@app.route('/manager/product/reactivate/<int:product_id>', methods=['POST'])
@login_required(role="manager")
def reactivate_product(product_id):
    try:
        cursor.execute("UPDATE Product SET status = 'active' WHERE product_id = %s", (product_id,))
        db.commit()
        flash("Product reactivated successfully. It is now visible on the public site.", "success")
    except mysql.connector.Error as err:
        flash(f"Error reactivating product: {err}", "danger")
        db.rollback()

    return redirect(url_for('manage_products', status='archived'))


@app.route('/manager/pets')
@login_required(role="manager")
def manage_pets():
    status_filter = request.args.get('status', 'available')

    query = """
            SELECT sp.store_pet_id, \
                   p.name AS pet_name, \
                   s.name AS species_name, \
                   b.name AS breed_name, \
                   sp.status, \
                   sp.price
            FROM Store_Pet sp
                     JOIN Pet p ON sp.pet_id = p.pet_id
                     JOIN Species s ON p.species_id = s.species_id
                     LEFT JOIN Breed b ON p.breed_id = b.breed_id
            WHERE sp.status = %s
            ORDER BY sp.store_pet_id DESC \
            """
    cursor.execute(query, (status_filter,))
    all_pets = cursor.fetchall()

    return render_template('manager/manage_pets.html', pets=all_pets, current_status=status_filter)


@app.route('/manager/pet/add', methods=['GET', 'POST'])
@login_required(role="manager")
def add_pet():
    """Handles adding a new pet, with dynamic breed creation."""
    if request.method == 'POST':
        try:
            species_id = request.form['species_id']
            new_breed_name = request.form.get('new_breed_name', '').strip()
            breed_id = request.form.get('breed_id') or None

            if new_breed_name:

                cursor.execute("SELECT breed_id FROM Breed WHERE name = %s AND species_id = %s",
                               (new_breed_name, species_id))
                existing_breed = cursor.fetchone()
                if existing_breed:
                    breed_id = existing_breed['breed_id']
                else:
                    cursor.execute("INSERT INTO Breed (name, species_id) VALUES (%s, %s)", (new_breed_name, species_id))
                    breed_id = cursor.lastrowid

            pet_sql = "INSERT INTO Pet (name, species_id, breed_id, age, gender, vaccination_status, image_url) VALUES (%s, %s, %s, %s, %s, %s, %s)"
            cursor.execute(pet_sql, (
                request.form['name'], species_id, breed_id, request.form.get('age') or None,
                request.form['gender'], request.form['vaccination_status'], request.form.get('image_url')
            ))
            new_pet_id = cursor.lastrowid

            store_pet_sql = "INSERT INTO Store_Pet (pet_id, price, description, date_arrived) VALUES (%s, %s, %s, %s)"
            cursor.execute(store_pet_sql, (
                new_pet_id, request.form['price'], request.form.get('description'),
                request.form.get('date_arrived') or None
            ))

            db.commit()
            flash(f"Pet '{request.form['name']}' added successfully!", "success")
            return redirect(url_for('manage_pets'))

        except mysql.connector.Error as err:
            db.rollback()
            flash(f"Error adding pet: {err}", "danger")

    cursor.execute("SELECT * FROM Species ORDER BY name")
    all_species = cursor.fetchall()
    cursor.execute("SELECT * FROM Breed ORDER BY name")
    all_breeds = cursor.fetchall()
    return render_template('manager/pet_form.html', action="Add", all_species=all_species, all_breeds=all_breeds,
                           pet={})


@app.route('/manager/pet/edit/<int:store_pet_id>', methods=['GET', 'POST'])
@login_required(role="manager")
def edit_pet(store_pet_id):
    """Handles editing an existing pet's details, with dynamic breed creation."""
    cursor.execute("SELECT pet_id FROM Store_Pet WHERE store_pet_id = %s", (store_pet_id,))
    pet_result = cursor.fetchone()
    if not pet_result:
        flash("Pet not found!", "danger");
        return redirect(url_for('manage_pets'))
    pet_id = pet_result['pet_id']

    if request.method == 'POST':
        try:
            species_id = request.form['species_id']
            new_breed_name = request.form.get('new_breed_name', '').strip()
            breed_id = request.form.get('breed_id') or None

            if new_breed_name:
                cursor.execute("SELECT breed_id FROM Breed WHERE name = %s AND species_id = %s",
                               (new_breed_name, species_id))
                existing_breed = cursor.fetchone()
                if existing_breed:
                    breed_id = existing_breed['breed_id']
                else:
                    cursor.execute("INSERT INTO Breed (name, species_id) VALUES (%s, %s)", (new_breed_name, species_id))
                    breed_id = cursor.lastrowid

            pet_sql = "UPDATE Pet SET name=%s, species_id=%s, breed_id=%s, age=%s, gender=%s, vaccination_status=%s, image_url=%s WHERE pet_id=%s"
            cursor.execute(pet_sql, (
                request.form['name'], species_id, breed_id, request.form.get('age') or None,
                request.form['gender'], request.form['vaccination_status'], request.form.get('image_url'), pet_id
            ))

            store_pet_sql = "UPDATE Store_Pet SET price=%s, description=%s, date_arrived=%s, status=%s WHERE store_pet_id=%s"
            cursor.execute(store_pet_sql, (
                request.form['price'], request.form.get('description'),
                request.form.get('date_arrived') or None, request.form['status'], store_pet_id
            ))

            db.commit()
            flash("Pet details updated successfully!", "success")
            return redirect(url_for('manage_pets'))

        except mysql.connector.Error as err:
            db.rollback()
            flash(f"Error updating pet: {err}", "danger")

    cursor.execute("SELECT * FROM Pet p JOIN Store_Pet sp ON p.pet_id = sp.pet_id WHERE sp.store_pet_id = %s",
                   (store_pet_id,))
    pet_data = cursor.fetchone()
    cursor.execute("SELECT * FROM Species ORDER BY name")
    all_species = cursor.fetchall()
    cursor.execute("SELECT * FROM Breed ORDER BY name")
    all_breeds = cursor.fetchall()

    return render_template('manager/pet_form.html', action="Edit", pet=pet_data, all_species=all_species,
                           all_breeds=all_breeds)


@app.route('/manager/staff')
@login_required(role="manager")
def manage_staff():
    """Displays a list of staff members with filtering, searching, and sorting."""

    status_filter = request.args.get('status', 'active')
    search_query = request.args.get('q', '')
    sort_by = request.args.get('sort_by', 'name_asc')
    position_filter = request.args.get('position', 'all')

    query = """
            SELECT s.staff_id, \
                   s.first_name, \
                   s.last_name, \
                   s.position, \
                   s.hire_date, \
                   s.salary, \
                   s.status, \
                   u.username
            FROM Staff s
                     JOIN Users u ON s.user_id = u.user_id
            WHERE s.status = %s \
            """
    params = [status_filter]

    if search_query:
        query += " AND (s.first_name LIKE %s OR s.last_name LIKE %s)"
        search_term = f"%{search_query}%"
        params.extend([search_term, search_term])

    if position_filter != 'all':
        query += " AND s.position = %s"
        params.append(position_filter)

    sort_options = {
        'name_asc': 'ORDER BY s.first_name ASC, s.last_name ASC',
        'name_desc': 'ORDER BY s.first_name DESC, s.last_name DESC',
        'salary_asc': 'ORDER BY s.salary ASC',
        'salary_desc': 'ORDER BY s.salary DESC'
    }
    query += f" {sort_options.get(sort_by, 'ORDER BY s.first_name ASC')}"

    cursor.execute(query, params)
    all_staff = cursor.fetchall()

    cursor.execute("SELECT DISTINCT position FROM Staff WHERE position IS NOT NULL ORDER BY position")
    positions = [row['position'] for row in cursor.fetchall()]

    return render_template(
        'manager/manage_staff.html',
        staff_list=all_staff,
        current_status=status_filter,
        current_sort=sort_by,
        search_query=search_query,
        positions=positions,
        current_position=position_filter
    )


@app.route('/customer/profile/edit', methods=['GET', 'POST'])
@login_required(role="customer")
def edit_customer_profile():
    """
    Handles both displaying and updating a customer's own profile information.
    """

    cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
    customer = cursor.fetchone()
    if not customer:
        flash("Customer profile not found.", "danger")
        return redirect(url_for('index'))
    customer_id = customer['customer_id']

    if request.method == 'POST':

        try:
            first_name = request.form['first_name']
            last_name = request.form['last_name']
            address = request.form.get('address')
            phone_number = request.form.get('phone_number')
            date_of_birth = request.form.get('date_of_birth') or None

            if not first_name or not last_name:
                flash("First and last name are required.", "danger")
                return redirect(url_for('edit_customer_profile'))

            sql = """
                  UPDATE Customer
                  SET first_name    = %s, \
                      last_name     = %s, \
                      address       = %s, \
                      phone_number  = %s, \
                      date_of_birth = %s
                  WHERE customer_id = %s                   """
            cursor.execute(sql, (first_name, last_name, address, phone_number, date_of_birth, customer_id))
            db.commit()

            session['name'] = first_name

            flash("Your profile has been updated successfully!", "success")
            return redirect(url_for('index'))

        except mysql.connector.Error as err:
            db.rollback()
            flash(f"An error occurred while updating your profile: {err}", "danger")
            return redirect(url_for('edit_customer_profile'))

    cursor.execute("SELECT * FROM Customer WHERE customer_id = %s", (customer_id,))
    customer_data = cursor.fetchone()

    return render_template('edit_customer_profile.html', customer=customer_data)


@app.route('/manager/staff/edit/<int:staff_id>', methods=['GET', 'POST'])
@login_required(role="manager")
def edit_staff(staff_id):
    """Handles editing all details for a staff member, including their status."""
    if request.method == 'POST':
        try:
            new_salary = request.form.get('salary')
            new_hire_date = request.form.get('hire_date') or None
            new_status = request.form.get('status')

            sql = "UPDATE Staff SET salary = %s, hire_date = %s, status = %s WHERE staff_id = %s"
            cursor.execute(sql, (new_salary, new_hire_date, new_status, staff_id))
            db.commit()
            flash("Staff details updated successfully!", "success")
            return redirect(url_for('manage_staff'))
        except mysql.connector.Error as err:
            db.rollback()
            flash(f"Error updating staff details: {err}", "danger")

    query = "SELECT * FROM Staff WHERE staff_id = %s"
    cursor.execute(query, (staff_id,))
    staff_member = cursor.fetchone()
    return render_template('manager/staff_form.html', staff=staff_member)


@app.route('/manager/sales', methods=['GET'])
@login_required(role="manager")
def sales_report():
    """Displays a detailed, filterable profitability report."""
    today = datetime.now()
    start_date_default = today.replace(day=1).strftime('%Y-%m-%d')
    end_date_default = today.strftime('%Y-%m-%d')

    start_date_str = request.args.get('start_date', start_date_default)
    end_date_str = request.args.get('end_date', end_date_default)
    
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
    except ValueError:
        flash("Invalid date format. Please use YYYY-MM-DD.", "danger")
        return redirect(url_for('sales_report'))

    # --- 1. Revenue ---
    revenue_query = """
        SELECT 
            (SELECT SUM(total_amount) FROM Orders WHERE DATE(order_date) BETWEEN %s AND %s) as order_revenue,
            (SELECT SUM(adoption_fee) FROM Adoption WHERE DATE(adoption_date) BETWEEN %s AND %s) as adoption_revenue,
            (SELECT SUM(s.base_price) FROM Appointment ap 
             JOIN Service s ON ap.service_id = s.service_id 
             WHERE ap.status = 'completed' AND DATE(ap.appointment_date) BETWEEN %s AND %s) as service_revenue
    """
    cursor.execute(revenue_query, (start_date, end_date, start_date, end_date, start_date, end_date))
    revenue_results = cursor.fetchone()
    total_order_revenue = revenue_results['order_revenue'] or 0
    total_adoption_revenue = revenue_results['adoption_revenue'] or 0
    total_service_revenue = revenue_results['service_revenue'] or 0
    total_revenue = total_order_revenue + total_adoption_revenue + total_service_revenue

    # --- 2. Costs ---
    cursor.execute("""
        SELECT SUM(oi.quantity * p.cost_price) AS total 
        FROM Order_Item oi
        JOIN Product p ON oi.product_id = p.product_id
        JOIN Orders o ON oi.order_id = o.order_id
        WHERE DATE(o.order_date) BETWEEN %s AND %s
    """, (start_date, end_date))
    total_cost_of_goods = cursor.fetchone()['total'] or 0

    cursor.execute("""
        SELECT SUM(total_cost) AS total 
        FROM InventoryLog 
        WHERE DATE(log_date) BETWEEN %s AND %s
    """, (start_date, end_date))
    total_inventory_cost = cursor.fetchone()['total'] or 0

    # --- 2c. Staff Salary Payouts at Month End Only ---
    total_salary_cost = 0
    staff_payouts = []

    cursor.execute("""
        SELECT hire_date, salary, position, first_name, last_name 
        FROM Staff 
        WHERE status = 'active' AND salary IS NOT NULL AND hire_date IS NOT NULL
    """)
    active_staff = cursor.fetchall()


    def end_of_month(d):
        last_day = monthrange(d.year, d.month)[1]
        return date(d.year, d.month, last_day)

    # iterate through all end-of-month dates in the range
    current = date(start_date.year, start_date.month, 1)
    while current <= end_date:
        month_end = end_of_month(current)

        # Only proceed if this month-end falls within the filter window
        if start_date <= month_end <= end_date:
            for staff in active_staff:
                if staff['hire_date'] <= month_end:
                    staff_payouts.append({
                        'name': f"{staff['first_name']} {staff['last_name']}",
                        'position': staff['position'],
                        'amount': staff['salary']
                    })
                    total_salary_cost += staff['salary']

        # Move to next month
        if current.month == 12:
            current = date(current.year + 1, 1, 1)
        else:
            current = date(current.year, current.month + 1, 1)

# This section groups the individual payouts by staff member.
    aggregated_payouts_dict = {}
    for pay in staff_payouts:
        name = pay['name']
        if name not in aggregated_payouts_dict:
            # If we haven't seen this person yet, create their entry
            aggregated_payouts_dict[name] = {
                'name': name,
                'position': pay['position'],
                'total_amount': 0,
                'payout_count': 0
            }
        # Add the current payout amount and increment the payment counter
        aggregated_payouts_dict[name]['total_amount'] += pay['amount']
        aggregated_payouts_dict[name]['payout_count'] += 1

    # Convert the dictionary of aggregated data back into a list for the template
    aggregated_payouts_list = list(aggregated_payouts_dict.values())
    # --- END: NEW AGGREGATION LOGIC ---



    # --- 3. Net Profit ---
    net_profit = total_revenue - (total_cost_of_goods + total_salary_cost)

    # --- 4. Transactions ---
    cursor.execute("""
        SELECT o.order_id, o.order_date, o.total_amount, 
               CONCAT(c.first_name, ' ', c.last_name) AS customer_name 
        FROM Orders o 
        JOIN Customer c ON o.customer_id = c.customer_id 
        WHERE DATE(o.order_date) BETWEEN %s AND %s 
        ORDER BY o.order_date DESC
    """, (start_date, end_date))
    orders = cursor.fetchall()

    cursor.execute("""
        SELECT a.adoption_id, a.adoption_date, a.adoption_fee, 
               p.name as pet_name, 
               CONCAT(c.first_name, ' ', c.last_name) AS customer_name 
        FROM Adoption a 
        JOIN Customer c ON a.customer_id = c.customer_id 
        JOIN Store_Pet sp ON a.store_pet_id = sp.store_pet_id 
        JOIN Pet p ON sp.pet_id = p.pet_id 
        WHERE DATE(a.adoption_date) BETWEEN %s AND %s 
        ORDER BY a.adoption_date DESC
    """, (start_date, end_date))
    adoptions = cursor.fetchall()

    cursor.execute("""
        SELECT ap.appointment_id, ap.appointment_date, s.base_price, 
               s.name as service_name, 
               CONCAT(c.first_name, ' ', c.last_name) AS customer_name 
        FROM Appointment ap 
        JOIN Service s ON ap.service_id = s.service_id 
        JOIN Customer c ON ap.customer_id = c.customer_id 
        WHERE ap.status = 'completed' AND DATE(ap.appointment_date) BETWEEN %s AND %s 
        ORDER BY ap.appointment_date DESC
    """, (start_date, end_date))
    services_completed = cursor.fetchall()

    cursor.execute("""
        SELECT 
            i.log_date,
            i.quantity_added,
            i.cost_per_item,
            i.total_cost,
            p.name as product_name 
        FROM InventoryLog i 
        JOIN Product p ON i.product_id = p.product_id 
        WHERE DATE(i.log_date) BETWEEN %s AND %s 
        ORDER BY i.log_date DESC
    """, (start_date, end_date))
    inventory_logs = cursor.fetchall()



    return render_template(
        'manager/sales_report.html',
        orders=orders,
        adoptions=adoptions,
        services_completed=services_completed,
        inventory_logs=inventory_logs,
        
      
        aggregated_payouts=aggregated_payouts_list,
        
        total_revenue=total_revenue,
        total_order_revenue=total_order_revenue,
        total_adoption_revenue=total_adoption_revenue,
        total_service_revenue=total_service_revenue,
        total_cost_of_goods=total_cost_of_goods,
        total_inventory_cost=total_inventory_cost,
        total_salary_cost=total_salary_cost,
        net_profit=net_profit,
        start_date=start_date_str,
        end_date=end_date_str
    )


@app.route('/manager/order_details/<int:order_id>')
@login_required(role="manager")
def get_order_details(order_id):
    """Returns the line items for a specific order as JSON."""
    query = """
            SELECT oi.quantity, oi.unit_price, p.name
            FROM Order_Item oi
                     JOIN Product p ON oi.product_id = p.product_id
            WHERE oi.order_id = %s             """
    cursor.execute(query, (order_id,))
    line_items = cursor.fetchall()

    for item in line_items:
        item['unit_price'] = f"{item['unit_price']:.2f}"

    return jsonify(line_items)


@app.route('/services')
@login_required()
def services():
    cursor.execute("SELECT service_id, name, description, base_price FROM Service ORDER BY name")
    services_list = cursor.fetchall()

    user_pets = []

    if session.get('role') == 'customer':
        cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
        customer = cursor.fetchone()
        customer_id = customer['customer_id'] if customer else None

        if customer_id:
            cursor.execute("""
                           SELECT p.pet_id, p.name
                           FROM Customer_Pet cp
                                    JOIN Pet p ON cp.pet_id = p.pet_id
                           WHERE cp.customer_id = %s
                           ORDER BY p.name
                           """, (customer_id,))
            user_pets = cursor.fetchall()

    today_date = date.today().isoformat()
    return render_template("services.html", services=services_list, user_pets=user_pets, today_date=today_date)


@app.route('/services/available_slots')
def available_slots():
    service_id = request.args.get('service_id')
    date = request.args.get('date')
    cursor.execute("""
                   SELECT DISTINCT TIME_FORMAT(appointment_date, '%H:%i') AS time
                   FROM Appointment
                   WHERE service_id = %s
                     AND DATE (appointment_date) = %s
                   ORDER BY time
                   """, (service_id, date))
    reserved_times = [row['time'] for row in cursor.fetchall()]
    all_slots = [f"{hour:02d}:00" for hour in range(9, 18)]
    available_slots = [slot for slot in all_slots if slot not in reserved_times]
    return jsonify(available_slots)


@app.route('/my-pets/add', methods=['GET', 'POST'])
@login_required(role="customer")
def add_customer_pet():
    if request.method == 'POST':
        pet_name = request.form['name']
        if not pet_name.replace(' ', '').isalpha():
            flash('Pet name can only contain letters and spaces.', 'danger')
            return redirect(url_for('add_customer_pet'))
        try:
            cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
            customer = cursor.fetchone();
            customer_id = customer['customer_id']
            pet_sql = "INSERT INTO Pet (name, species_id, age, gender) VALUES (%s, %s, %s, %s)"
            cursor.execute(pet_sql, (pet_name, request.form['species_id'], request.form.get('age') or None,
                                     request.form['gender']))
            new_pet_id = cursor.lastrowid
            customer_pet_sql = "INSERT INTO Customer_Pet (pet_id, customer_id) VALUES (%s, %s)"
            cursor.execute(customer_pet_sql, (new_pet_id, customer_id))
            db.commit()
            flash(f"Register for pet {pet_name} is successful!", "success")
            return redirect(url_for('my_pets'))
        except mysql.connector.Error as err:
            flash(f"An error occurred while registering your pet: {err}", "danger")
            return redirect(url_for('add_customer_pet'))
    cursor.execute("SELECT species_id, name FROM Species ORDER BY name")
    all_species = cursor.fetchall()
    return render_template('pet_form.html', action="Add", all_species=all_species, pet={})


@app.route('/my-pets/edit/<int:pet_id>', methods=['GET', 'POST'])
@login_required(role="customer")
def edit_customer_pet(pet_id):
    if request.method == 'POST':
        pet_name = request.form['name']
        if not pet_name.replace(' ', '').isalpha():
            flash('Pet name can only contain letters and spaces.', 'danger')
            return redirect(url_for('edit_customer_pet', pet_id=pet_id))
        try:
            sql = "UPDATE Pet SET name=%s, species_id=%s, age=%s, gender=%s WHERE pet_id=%s"
            cursor.execute(sql, (
                pet_name,
                request.form['species_id'],
                request.form.get('age') or None,
                request.form['gender'],
                pet_id
            ))
            db.commit()
            flash(f"Pet {pet_name}'s details updated successfully!", "success")
            return redirect(url_for('my_pets'))
        except mysql.connector.Error as err:
            flash(f"An error occurred while updating your pet: {err}", "danger")
            return redirect(url_for('edit_customer_pet', pet_id=pet_id))
    cursor.execute("SELECT * FROM Pet WHERE pet_id = %s", (pet_id,))
    pet = cursor.fetchone()
    cursor.execute("SELECT species_id, name FROM Species ORDER BY name")
    all_species = cursor.fetchall()
    return render_template('pet_form.html', action="Edit", all_species=all_species, pet=pet)


@app.route('/my-pets/delete/<int:pet_id>', methods=['POST'])
@login_required(role="customer")
def delete_customer_pet(pet_id):
    try:
        cursor.execute("DELETE FROM Appointment WHERE pet_id = %s", (pet_id,))
        cursor.execute("DELETE FROM Vaccination_Record WHERE pet_id = %s", (pet_id,))
        cursor.execute("DELETE FROM Customer_Pet WHERE pet_id = %s", (pet_id,))
        cursor.execute("DELETE FROM Pet WHERE pet_id = %s", (pet_id,))
        db.commit()
        flash("Pet removed successfully.", "success")
    except mysql.connector.Error as err:
        db.rollback()
        flash(f"Error removing pet: {err}", "danger")
    return redirect(url_for('my_pets'))


@app.route('/vet/dashboard')
@login_required(role="vet")
def vet_dashboard():
    try:
        cursor.execute("SELECT v.vet_id FROM Vet v JOIN Staff s ON v.staff_id = s.staff_id WHERE s.user_id = %s",
                       (session['user_id'],))
        vet = cursor.fetchone()
        if not vet:
            flash("Could not find a vet profile for this user.", "danger")
            return redirect(url_for('index'))
        vet_id = vet['vet_id']

        cursor.execute("""
                       SELECT a.appointment_id,
                              a.appointment_date,
                              s.name                                 AS service_name,
                              p.name                                 AS pet_name,
                              CONCAT(c.first_name, ' ', c.last_name) AS customer_name
                       FROM Appointment a
                                JOIN Service s ON a.service_id = s.service_id
                                JOIN Pet p ON a.pet_id = p.pet_id
                                JOIN Customer c ON a.customer_id = c.customer_id
                       WHERE a.vet_id = %s
                         AND a.status = 'scheduled'
                         AND a.appointment_date >= CURDATE()
                       ORDER BY a.appointment_date ASC
                       """, (vet_id,))
        upcoming_appointments = cursor.fetchall()

        cursor.execute("""
                       SELECT ad.adoption_date,
                              p.name                                 as pet_name,
                              CONCAT(c.first_name, ' ', c.last_name) AS customer_name
                       FROM Adoption ad
                                JOIN Customer c ON ad.customer_id = c.customer_id
                                JOIN Store_Pet sp ON ad.store_pet_id = sp.store_pet_id
                                JOIN Pet p ON sp.pet_id = p.pet_id
                       ORDER BY ad.adoption_date DESC
                       """, ())
        all_adoptions = cursor.fetchall()

        cursor.execute(
            "SELECT COUNT(*) as appointment_count FROM Appointment WHERE vet_id = %s AND status IN ('scheduled', 'completed')",
            (vet_id,))
        total_appointments_result = cursor.fetchone()
        total_appointments = total_appointments_result['appointment_count'] or 0

        cursor.execute("SELECT COUNT(*) as total_adoptions FROM Adoption", ())
        total_adoptions = cursor.fetchone()['total_adoptions'] or 0

        cursor.execute(
            "SELECT s.name as service_name, COUNT(a.appointment_id) as service_count FROM Appointment a JOIN Service s ON a.service_id = s.service_id GROUP BY s.name ORDER BY service_count DESC",
            ())
        store_services_data = cursor.fetchall()
        store_service_chart_labels = [row['service_name'] for row in store_services_data]
        store_service_chart_data = [row['service_count'] for row in store_services_data]

        cursor.execute(
            "SELECT s.name as service_name, COUNT(a.appointment_id) as service_count FROM Appointment a JOIN Service s ON a.service_id = s.service_id WHERE a.vet_id = %s GROUP BY s.name ORDER BY service_count DESC",
            (vet_id,))
        vet_services_data = cursor.fetchall()
        vet_service_chart_labels = [row['service_name'] for row in vet_services_data]
        vet_service_chart_data = [row['service_count'] for row in vet_services_data]

        return render_template(
            'vet_dashboard.html',
            upcoming_appointments=upcoming_appointments,
            all_adoptions=all_adoptions,
            total_adoptions=total_adoptions,
            total_appointments=total_appointments,
            store_service_chart_labels=store_service_chart_labels,
            store_service_chart_data=store_service_chart_data,
            vet_service_chart_labels=vet_service_chart_labels,
            vet_service_chart_data=vet_service_chart_data
        )
    except Exception as err:
        flash(f"An error occurred on the dashboard: {err}", "danger")
        return redirect(url_for('index'))


@app.route('/appointment/update_status/<int:appointment_id>', methods=['POST'])
@login_required(role="vet")
def update_appointment_status(appointment_id):
    """Updates the status of an appointment to 'completed' or 'canceled'."""
    try:
        new_status = request.form.get('status')

        if new_status not in ['completed', 'canceled']:
            flash("Invalid status update.", "danger")
            return redirect(url_for('vet_dashboard'))

        cursor.execute(
            "UPDATE Appointment SET status = %s WHERE appointment_id = %s",
            (new_status, appointment_id)
        )
        db.commit()
        flash(f"Appointment has been marked as {new_status}.", "success")

    except mysql.connector.Error as err:
        db.rollback()
        flash(f"Database error: {err}", "danger")

    return redirect(url_for('vet_dashboard'))


@app.route('/my-pets')
@login_required(role="customer")
def my_pets():
    try:
        cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
        customer = cursor.fetchone()

        if not customer:
            flash("Could not find your customer profile.", "danger")
            return redirect(url_for('index'))

        customer_id = customer['customer_id']

        cursor.execute("""
                       SELECT p.pet_id, p.name, s.name as species_name, p.age, p.gender, p.image_url
                       FROM Pet p
                                JOIN Species s ON p.species_id = s.species_id
                       WHERE p.pet_id IN (SELECT pet_id FROM Customer_Pet WHERE customer_id = %s)
                       """, (customer_id,))

        pets = cursor.fetchall()

        return render_template('my_pets.html', pets=pets)

    except mysql.connector.Error as err:
        flash(f"An error occurred while fetching your pets: {err}", "danger")
        return redirect(url_for('index'))


@app.route('/my-bookings')
@login_required(role="customer")
def my_bookings():
    cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
    customer = cursor.fetchone()

    if not customer:
        flash("Could not find your customer profile.", "danger")
        return redirect(url_for('index'))

    customer_id = customer['customer_id']

    cursor.execute("""
                   SELECT a.appointment_id,
                          a.appointment_date,
                          a.status,
                          s.name                                   AS service_name,
                          p.name                                   AS pet_name,
                          CONCAT(st.first_name, ' ', st.last_name) AS vet_name
                   FROM Appointment a
                            JOIN Service s ON a.service_id = s.service_id
                            JOIN Pet p ON a.pet_id = p.pet_id
                            LEFT JOIN Vet v ON a.vet_id = v.vet_id

                            LEFT JOIN Staff st ON v.staff_id = st.staff_id
                   WHERE a.customer_id = %s
                   ORDER BY a.appointment_date DESC
                   """, (customer_id,))

    bookings = cursor.fetchall()

    return render_template('my_bookings.html', bookings=bookings)


@app.route('/book_service', methods=['POST'])
@login_required(role="customer")
def book_service():
    service_id = request.form.get('service_id')
    pet_id = request.form.get('pet_id')
    date_str = request.form.get('appointment_date')
    time_str = request.form.get('appointment_time')

    if not all([service_id, pet_id, date_str, time_str]):
        flash("Missing booking information. Please try again.", "danger")
        return redirect(url_for('services'))

    try:
        appointment_date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        if appointment_date_obj < date.today():
            flash("You cannot book an appointment for a past date.", "danger")
            return redirect(url_for('services'))
    except ValueError:
        flash("Invalid date format.", "danger")
        return redirect(url_for('services'))

    session['service_booking_details'] = {
        'service_id': service_id,
        'pet_id': pet_id,
        'appointment_datetime': f"{date_str} {time_str}:00"
    }

    return redirect(url_for('service_checkout'))


@app.route('/service-checkout', methods=['GET', 'POST'])
@login_required(role="customer")
def service_checkout():

    booking_details = session.get('service_booking_details')

    if not booking_details:
        flash("Your booking session has expired. Please select a service again.", "warning")
        return redirect(url_for('services'))

    cursor.execute("SELECT name, base_price FROM Service WHERE service_id = %s", (booking_details['service_id'],))
    service = cursor.fetchone()
    cursor.execute("SELECT name FROM Pet WHERE pet_id = %s", (booking_details['pet_id'],))
    pet = cursor.fetchone()

    if not service or not pet:
        flash("Could not retrieve booking details. Please try again.", "danger")
        session.pop('service_booking_details', None)
        return redirect(url_for('services'))

    if request.method == 'POST':
        try:
            cursor.execute("SELECT customer_id FROM Customer WHERE user_id = %s", (session['user_id'],))
            customer_id = cursor.fetchone()['customer_id']
            cursor.execute("SELECT vet_id FROM Vet LIMIT 1")
            vet_id = cursor.fetchone()['vet_id']

            appt_sql = "INSERT INTO Appointment (customer_id, pet_id, service_id, vet_id, appointment_date, status) VALUES (%s, %s, %s, %s, %s, 'scheduled')"
            cursor.execute(appt_sql, (customer_id, booking_details['pet_id'], booking_details['service_id'], vet_id,
                                      booking_details['appointment_datetime']))

            payment_sql = "INSERT INTO Payment (adoption_id, order_id, payment_type_id, amount, status, notes) VALUES (NULL, NULL, 1, %s, 'completed', 'Payment for service booking')"
            cursor.execute(payment_sql, (service['base_price'],))

            db.commit()

            session.pop('service_booking_details', None)
            flash("Service booked successfully! Payment received.", "success")
            return redirect(url_for('my_bookings'))

        except mysql.connector.Error as err:
            db.rollback()
            flash(f"An error occurred during payment. Please try again. Error: {err}", "danger")
            return redirect(url_for('service_checkout'))

    datetime_obj = datetime.strptime(booking_details['appointment_datetime'], '%Y-%m-%d %H:%M:%S')

    booking_details['formatted_datetime'] = datetime_obj.strftime('%B %d, %Y @ %I:%M %p')

    return render_template('service_checkout.html', service=service, pet=pet, booking_details=booking_details)


@app.route('/about')
def about_us():
    return render_template('about_us.html')


if __name__ == '__main__':
    app.run(debug=True)