import os
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import db, User, Product, CartItem, Order, OrderItem

app = Flask(__name__)
app.config['SECRET_KEY'] = 'glofy-secret-key-123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///shop.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

UPLOAD_FOLDER = os.path.join('static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.login_message = "กรุณาเข้าสู่ระบบก่อนทำรายการ"
login_manager.login_message_category = "warning"
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('คุณไม่ได้รับอนุญาตให้เข้าถึงหน้านี้', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# --- Auth Routes ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash('เข้าสู่ระบบสำเร็จ', 'success')
            next_page = request.args.get('next')
            if user.is_admin:
                return redirect(next_page or url_for('admin_dashboard'))
            return redirect(next_page or url_for('index'))
        else:
            flash('ชื่อผู้ใช้งานหรือรหัสผ่านไม่ถูกต้อง', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('รหัสผ่านไม่ตรงกัน', 'danger')
            return redirect(url_for('register'))
            
        user_exists = User.query.filter_by(username=username).first()
        if user_exists:
            flash('ชื่อผู้ใช้งานนี้มีในระบบแล้ว', 'danger')
            return redirect(url_for('register'))
            
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        
        flash('สมัครสมาชิกสำเร็จ กรุณาเข้าสู่ระบบ', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('ออกจากระบบสำเร็จ', 'info')
    return redirect(url_for('index'))

# --- Public Routes ---
@app.route('/')
def index():
    recommended_products = Product.query.filter_by(is_recommended=True).all()
    return render_template('index.html', products=recommended_products)

@app.route('/products')
def products():
    all_products = Product.query.all()
    return render_template('products.html', products=all_products)

@app.route('/product/<int:id>')
def product_detail(id):
    product = Product.query.get_or_404(id)
    return render_template('product_detail.html', product=product)

# --- Cart Routes ---
@app.route('/cart')
@login_required
def view_cart():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total=total)

@app.route('/cart/add/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get('quantity', 1))
    
    cart_item = CartItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(user_id=current_user.id, product_id=product_id, quantity=quantity)
        db.session.add(cart_item)
        
    db.session.commit()
    flash('เพิ่มสินค้าลงในตะกร้าแล้ว', 'success')
    return redirect(url_for('view_cart'))

@app.route('/cart/update/<int:item_id>', methods=['POST'])
@login_required
def update_cart(item_id):
    cart_item = CartItem.query.get_or_404(item_id)
    if cart_item.user_id != current_user.id:
        return redirect(url_for('view_cart'))
        
    quantity = int(request.form.get('quantity', 1))
    if quantity > 0:
        cart_item.quantity = quantity
        db.session.commit()
        flash('อัปเดตจำนวนสินค้าแล้ว', 'success')
    return redirect(url_for('view_cart'))

@app.route('/cart/remove/<int:item_id>', methods=['POST'])
@login_required
def remove_from_cart(item_id):
    cart_item = CartItem.query.get_or_404(item_id)
    if cart_item.user_id == current_user.id:
        db.session.delete(cart_item)
        db.session.commit()
        flash('ลบสินค้าออกจากตะกร้าแล้ว', 'success')
    return redirect(url_for('view_cart'))

# --- Checkout & Order Routes ---
@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not cart_items:
        flash('ไม่มีสินค้าในตะกร้า', 'warning')
        return redirect(url_for('view_cart'))
        
    total = sum(item.product.price * item.quantity for item in cart_items)
    
    if request.method == 'POST':
        # Create order
        new_order = Order(user_id=current_user.id, total_amount=total)
        db.session.add(new_order)
        db.session.commit() # Commit to get order ID
        
        # Add order items
        for item in cart_items:
            order_item = OrderItem(
                order_id=new_order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price_at_time=item.product.price
            )
            db.session.add(order_item)
            db.session.delete(item) # Clear cart
            
        # Handle payment slip
        if 'payment_slip' in request.files:
            file = request.files['payment_slip']
            if file and file.filename != '':
                filename = secure_filename(f"slip_{new_order.id}_{file.filename}")
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                new_order.payment_slip_url = url_for('static', filename=f'uploads/{filename}')
                new_order.status = 'paid'
                
        db.session.commit()
        flash('สั่งซื้อสินค้าสำเร็จและรอตรวจสอบการชำระเงิน', 'success')
        return redirect(url_for('order_history'))
        
    return render_template('checkout.html', cart_items=cart_items, total=total)

@app.route('/history')
@login_required
def order_history():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('order_history.html', orders=orders)

# --- Admin Routes ---
@app.route('/admin')
@admin_required
def admin_dashboard():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin_dashboard.html', orders=orders)

@app.route('/admin/products')
@admin_required
def admin_products():
    products = Product.query.all()
    return render_template('manage_products.html', products=products)

@app.route('/admin/product/add', methods=['GET', 'POST'])
@admin_required
def add_product():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        is_recommended = request.form.get('is_recommended') == 'on'
        
        image_url = ''
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                image_url = url_for('static', filename=f'uploads/{filename}')
            else:
                image_url = request.form.get('image_url') # allow fallback URL
                
        new_product = Product(
            name=name, description=description, price=price, 
            is_recommended=is_recommended, image_url=image_url
        )
        db.session.add(new_product)
        db.session.commit()
        flash('เพิ่มสินค้าสำเร็จ', 'success')
        return redirect(url_for('admin_products'))
        
    return render_template('edit_product.html', product=None)

@app.route('/admin/product/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_product(id):
    product = Product.query.get_or_404(id)
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        product.price = float(request.form.get('price'))
        product.is_recommended = request.form.get('is_recommended') == 'on'
        
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                product.image_url = url_for('static', filename=f'uploads/{filename}')
            elif request.form.get('image_url'):
                product.image_url = request.form.get('image_url')
                
        db.session.commit()
        flash('แก้ไขข้อมูลสินค้าสำเร็จ', 'success')
        return redirect(url_for('admin_products'))
        
    return render_template('edit_product.html', product=product)

@app.route('/admin/product/delete/<int:id>', methods=['POST'])
@admin_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    
    db.session.delete(product)
    db.session.commit()
    flash('ลบสินค้าสำเร็จ', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/order/approve/<int:id>', methods=['POST'])
@admin_required
def approve_order(id):
    order = Order.query.get_or_404(id)
    order.status = 'approved'
    db.session.commit()
    flash('อนุมัติคำสั่งซื้อเรียบร้อยแล้ว', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/order/reject/<int:id>', methods=['POST'])
@admin_required
def reject_order(id):
    order = Order.query.get_or_404(id)
    order.status = 'rejected'
    db.session.commit()
    flash('ปฏิเสธคำสั่งซื้อเรียบร้อยแล้ว', 'success')
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
