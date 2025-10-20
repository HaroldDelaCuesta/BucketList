from flask import Flask, render_template, request, redirect, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy

# --- App Setup ---
app = Flask(__name__)
app.secret_key = "bucket_list_secret" # Change this to a secure secret key

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///bucketlist.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# --- Database Models ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    items = db.relationship('BucketListItem', backref='owner', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class BucketListItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.Text, nullable=False)
    completed = db.Column(db.Boolean, default=False) # New field to track completion
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


# --- Route Handlers ---

@app.route('/')
def index():
    """Renders the landing page, redirects to dashboard if logged in."""
    if 'username' in session:
        return redirect(url_for('dashboard'))

    # You'll need an 'index.html' template for login/register forms
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    """Renders the user's bucket list dashboard."""
    if 'username' not in session:
        return redirect(url_for('index'))

    # Get the current user
    user = User.query.filter_by(username=session['username']).first()
    
    # Get all bucket list items for the current user, ordered by completed status
    user_items = BucketListItem.query.filter_by(user_id=user.id).order_by(BucketListItem.completed).all()

    # You'll need a 'dashboard.html' template
    return render_template('dashboard.html', username=session['username'], items=user_items)

@app.route('/login', methods=['POST'])
def login():
    """Handles user login."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            session['username'] = username
            return redirect(url_for('dashboard'))
        
    # If login fails, redirect back to the index page
    return redirect(url_for('index'))

@app.route('/register', methods=['POST'])
def register():
    """Handles new user registration."""
    if request.method == 'POST':
        username = request.form['new_username']
        password = request.form['new_password']
        user = User.query.filter_by(username=username).first()
        
        if user:
            # You might want to pass an error message to 'index.html' here
            return render_template('index.html', error="Username already exists.")
        else:
            new_user = User(username=username)
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
            session['username'] = username
            return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    """Clears the session and logs the user out."""
    session.pop('username', None)
    return redirect(url_for('index'))

@app.route('/item/add', methods=['POST'])
def add_item():
    """Adds a new item to the bucket list."""
    if 'username' not in session:
        return redirect(url_for('index'))

    description = request.form['description']
    user = User.query.filter_by(username=session['username']).first()
    
    # 'completed' defaults to False in the model
    new_item = BucketListItem(description=description, user_id=user.id) 
    db.session.add(new_item)
    db.session.commit()

    return redirect(url_for('dashboard'))

@app.route('/item/complete/<int:item_id>')
def complete_item(item_id):
    """Marks a bucket list item as completed."""
    if 'username' not in session:
        return redirect(url_for('index'))

    item = BucketListItem.query.get(item_id)
    user = User.query.filter_by(username=session['username']).first()

    # Ensure the item exists and belongs to the current user
    if item and item.user_id == user.id:
        item.completed = True # Mark as complete
        db.session.commit()

    return redirect(url_for('dashboard'))

# --- Application Entry Point ---
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)