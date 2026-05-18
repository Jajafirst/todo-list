from flask import Flask, render_template, request, redirect, session
import sqlite3
import bcrypt

app = Flask(__name__)
app.secret_key = 'supersecretkey'
DB = 'todo_app.db'

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    conn.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL
    )''')
    conn.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        description TEXT DEFAULT '',
        is_done INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )''')
    conn.commit()
    conn.close()

@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm = request.form['confirm']
        if len(password) < 6:
            error = 'รหัสผ่านต้องมีอย่างน้อย 6 ตัว'
        elif password != confirm:
            error = 'รหัสผ่านไม่ตรงกัน'
        else:
            try:
                hashed = bcrypt.hashpw(
                    password.encode('utf-8'),
                    bcrypt.gensalt()
                ).decode('utf-8')
                conn = get_db()
                conn.execute(
                    'INSERT INTO users (username, password) VALUES (?, ?)',
                    (username, hashed)
                )
                conn.commit()
                conn.close()
                return redirect('/login')
            except Exception as e:
                print("Register error:", e)
                error = 'ชื่อผู้ใช้นี้มีอยู่แล้ว'
    return render_template('register.html', error=error)

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db()
        user = conn.execute(
            'SELECT * FROM users WHERE username = ?', (username,)
        ).fetchone()
        conn.close()

        if user:
            stored = user['password']
            if isinstance(stored, str):
                stored = stored.encode('utf-8')
            print("stored:", stored)
            print("input:", password.encode('utf-8'))
            match = bcrypt.checkpw(password.encode('utf-8'), stored)
            print("match:", match)
            if match:
                session['user_id'] = user['id']
                session['username'] = user['username']
                return redirect('/')
            else:
                error = 'รหัสผ่านไม่ถูกต้อง'
        else:
            error = 'ไม่พบชื่อผู้ใช้'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    tasks = conn.execute(
        'SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    return render_template('index.html', tasks=tasks, username=session['username'])

@app.route('/add', methods=['POST'])
def add():
    if 'user_id' not in session:
        return redirect('/login')
    title = request.form['title']
    conn = get_db()
    conn.execute(
        'INSERT INTO tasks (user_id, title) VALUES (?, ?)',
        (session['user_id'], title)
    )
    conn.commit()
    conn.close()
    return redirect('/')

@app.route('/edit/<int:task_id>', methods=['GET', 'POST'])
def edit(task_id):
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        is_done = 1 if request.form['status'] == 'done' else 0
        conn.execute(
            'UPDATE tasks SET title=?, description=?, is_done=? WHERE id=? AND user_id=?',
            (title, description, is_done, task_id, session['user_id'])
        )
        conn.commit()
        conn.close()
        return redirect('/')
    task = conn.execute(
        'SELECT * FROM tasks WHERE id=? AND user_id=?',
        (task_id, session['user_id'])
    ).fetchone()
    conn.close()
    return render_template('edit.html', task=task)

@app.route('/toggle/<int:task_id>')
def toggle(task_id):
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    conn.execute(
        'UPDATE tasks SET is_done = 1 - is_done WHERE id=? AND user_id=?',
        (task_id, session['user_id'])
    )
    conn.commit()
    conn.close()
    return redirect('/')

@app.route('/delete/<int:task_id>')
def delete(task_id):
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    conn.execute(
        'DELETE FROM tasks WHERE id=? AND user_id=?',
        (task_id, session['user_id'])
    )
    conn.commit()
    conn.close()
    return redirect('/')

if __name__ == '__main__':
    init_db()
    app.run(debug=True)