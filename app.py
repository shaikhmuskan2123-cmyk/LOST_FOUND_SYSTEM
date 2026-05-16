from flask import Flask, render_template, request, redirect, flash, send_from_directory
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# --------- TEMP DATABASE ----------
users = {}
items = []
notifications = {}

# --------- LOGIN SETUP ----------
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin):
    def __init__(self, id, password, gender):
        self.id = id
        self.password = password
        self.gender = gender

@login_manager.user_loader
def load_user(user_id):
    return users.get(user_id)

# --------- ROUTES ----------

@app.route('/')
def home():
    return redirect('/login')

# REGISTER
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        gender = request.form['gender']

        users[username] = User(username, password, gender)
        notifications[username] = []

        flash("Registered successfully")
        return redirect('/login')

    return render_template('register.html')

# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = users.get(request.form['username'])

        if user and user.password == request.form['password']:
            login_user(user)
            flash("Login successful")
            return redirect('/dashboard')
        else:
            flash("Invalid credentials")

    return render_template('login.html')

# DASHBOARD
@app.route('/dashboard')
@login_required
def dashboard():
    search = request.args.get('search', '')

    filtered_items = [
        i for i in items
        if search.lower() in i['item'].lower()
    ]

    total_lost = len([i for i in items if i['status'] == "Lost"])
    total_found = len([i for i in items if i['status'] == "Found"])

    user_notifications = notifications.get(current_user.id, [])

    return render_template(
        'dashboard.html',
        items=filtered_items,
        notifications=user_notifications,
        search=search,
        total_lost=total_lost,
        total_found=total_found
    )

# REPORT ITEM
@app.route('/report', methods=['GET', 'POST'])
@login_required
def report():
    if request.method == 'POST':
        file = request.files['image']
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        items.append({
            'id': len(items),
            'user': current_user.id,
            'gender': current_user.gender,
            'item': request.form['item'],
            'description': request.form['description'],
            'contact': request.form['contact'],
            'image': filename,
            'status': "Lost",
            'found_by': None,
            'time': datetime.now().strftime("%d %b %Y, %I:%M %p")
        })

        flash("Item reported!")
        return redirect('/dashboard')

    return render_template('report.html')

# MARK AS FOUND
@app.route('/found/<int:item_id>')
@login_required
def mark_found(item_id):
    item = items[item_id]

    item['status'] = "Found"
    item['found_by'] = current_user.id

    owner = item['user']
    finder = current_user.id

    # ensure lists exist
    if owner not in notifications:
        notifications[owner] = []
    if finder not in notifications:
        notifications[finder] = []

    # OWNER notification
    notifications[owner].append(
        f"🎉 Your item '{item['item']}' was found by {finder}"
    )

    # FINDER notification
    notifications[finder].append(
        f"✅ You marked '{item['item']}' as found"
    )

    flash("Marked as found!")
    return redirect('/dashboard')

# LOGOUT
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/login')

# IMAGE SERVE
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# RUN
if __name__ == '__main__':
    os.makedirs('uploads', exist_ok=True)
    app.run(debug=True)