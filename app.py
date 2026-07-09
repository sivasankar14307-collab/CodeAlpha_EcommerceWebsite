"""
MyShop - a simple Flask e-commerce app.
Run it with:  python app.py
Then open:    http://127.0.0.1:5000/
"""

import os
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# ---------- App setup ----------

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change-this-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///myshop.db'
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')

db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'


# ---------- Models ----------

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)
    image = db.Column(db.String(300), default='')
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'))
    category = db.relationship('Category', backref='products')


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    total = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), default='Placed')

    user = db.relationship('User', backref='orders')


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)  # price at time of order

    order = db.relationship('Order', backref='items')
    product = db.relationship('Product')


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ---------- Cart helpers (stored in session) ----------

def get_cart():
    return session.setdefault('cart', {})


def cart_items():
    cart = get_cart()
    items = []
    total = 0
    for product_id, qty in cart.items():
        product = db.session.get(Product, int(product_id))
        if product:
            subtotal = product.price * qty
            total += subtotal
            items.append({'product': product, 'quantity': qty, 'subtotal': subtotal})
    return items, total


# ---------- Routes: shop ----------

@app.route('/')
def index():
    category_id = request.args.get('category')
    query = Product.query
    if category_id:
        query = query.filter_by(category_id=category_id)
    products = query.all()
    categories = Category.query.all()
    return render_template('index.html', products=products, categories=categories)


@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        flash('Product not found.')
        return redirect(url_for('index'))
    return render_template('product_detail.html', product=product)


# ---------- Routes: cart ----------

@app.route('/cart')
def cart():
    items, total = cart_items()
    return render_template('cart.html', items=items, total=total)


@app.route('/cart/add/<int:product_id>', methods=['POST'])
def cart_add(product_id):
    cart_dict = get_cart()
    key = str(product_id)
    cart_dict[key] = cart_dict.get(key, 0) + 1
    session.modified = True
    flash('Added to cart.')
    return redirect(url_for('cart'))


@app.route('/cart/remove/<int:product_id>', methods=['POST'])
def cart_remove(product_id):
    cart_dict = get_cart()
    cart_dict.pop(str(product_id), None)
    session.modified = True
    return redirect(url_for('cart'))


# ---------- Routes: checkout / orders ----------

@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    items, total = cart_items()
    if not items:
        flash('Your cart is empty.')
        return redirect(url_for('cart'))

    order = Order(user_id=current_user.id, total=total)
    db.session.add(order)
    db.session.flush()  # get order.id before commit

    for item in items:
        db.session.add(OrderItem(
            order_id=order.id,
            product_id=item['product'].id,
            quantity=item['quantity'],
            price=item['product'].price,
        ))

    db.session.commit()
    session['cart'] = {}
    session.modified = True

    flash(f'Order #{order.id} placed successfully!')
    return redirect(url_for('order_detail', order_id=order.id))


@app.route('/orders')
@login_required
def orders():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.id.desc()).all()
    return render_template('orders.html', orders=user_orders)


@app.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    order = db.session.get(Order, order_id)
    if not order or order.user_id != current_user.id:
        flash('Order not found.')
        return redirect(url_for('orders'))
    return render_template('order_detail.html', order=order)


# ---------- Routes: auth ----------

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']

        if User.query.filter_by(username=username).first():
            flash('That username is already taken.')
            return redirect(url_for('register'))
        if User.query.filter_by(email=email).first():
            flash('That email is already registered.')
            return redirect(url_for('register'))

        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('Account created! Welcome.')
        return redirect(url_for('index'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully.')
            return redirect(url_for('index'))
        flash('Invalid username or password.')
        return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


# ---------- Routes: simple admin (add products) ----------

@app.route('/add-product', methods=['GET', 'POST'])
@login_required
def add_product():
    categories = Category.query.all()

    if request.method == 'POST':
        name = request.form['name'].strip()
        description = request.form.get('description', '')
        price = float(request.form['price'])
        stock = int(request.form.get('stock', 0))
        category_name = request.form['category'].strip()

        category = Category.query.filter_by(name=category_name).first()
        if not category:
            category = Category(name=category_name)
            db.session.add(category)
            db.session.commit()

        image_filename = ''
        image_file = request.files.get('image')
        if image_file and image_file.filename:
            image_filename = secure_filename(image_file.filename)
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

        product = Product(
            name=name, description=description, price=price,
            stock=stock, category=category, image=image_filename
        )
        db.session.add(product)
        db.session.commit()
        flash(f'Product "{name}" added.')
        return redirect(url_for('index'))

    return render_template('add_product.html', categories=categories)


# ---------- Run ----------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
