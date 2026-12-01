from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path
from datetime import date, timedelta


app = Flask(__name__)
app.secret_key = 'library-management-system-local-demo'
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / 'library.db'


def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn



def init_db():
    with connect_db() as conn:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS AUTHOR (
            AUTHOR_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            AUTHOR_NAME TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS BOOK (
            BOOKID TEXT PRIMARY KEY,
            TITLE TEXT NOT NULL,
            AUTHOR_ID INTEGER,
            CATEGORY TEXT NOT NULL DEFAULT 'General',
            TOTAL_COPIES INTEGER NOT NULL DEFAULT 1 CHECK (TOTAL_COPIES >= 0),
            AVAILABLE_COPIES INTEGER NOT NULL DEFAULT 1 CHECK (AVAILABLE_COPIES >= 0 AND AVAILABLE_COPIES <= TOTAL_COPIES),
            FOREIGN KEY (AUTHOR_ID) REFERENCES AUTHOR(AUTHOR_ID)
        );
        CREATE TABLE IF NOT EXISTS MEMBER (
            MEMBER_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            MEMBER_NAME TEXT NOT NULL,
            EMAIL TEXT UNIQUE,
            PHONE TEXT
        );
        CREATE TABLE IF NOT EXISTS BOOK_ISSUE (
            ISSUE_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            BOOKID TEXT NOT NULL,
            MEMBER_ID INTEGER NOT NULL,
            ISSUE_DATE TEXT NOT NULL,
            DUE_DATE TEXT NOT NULL,
            RETURN_DATE TEXT,
            STATUS TEXT NOT NULL DEFAULT 'ISSUED' CHECK (STATUS IN ('ISSUED','RETURNED')),
            FOREIGN KEY (BOOKID) REFERENCES BOOK(BOOKID),
            FOREIGN KEY (MEMBER_ID) REFERENCES MEMBER(MEMBER_ID)
        );
        CREATE INDEX IF NOT EXISTS IDX_BOOK_TITLE ON BOOK(TITLE);
        CREATE INDEX IF NOT EXISTS IDX_ISSUE_STATUS ON BOOK_ISSUE(STATUS);
        CREATE VIEW IF NOT EXISTS ISSUE_DETAILS AS
        SELECT I.ISSUE_ID, B.TITLE, M.MEMBER_NAME, I.ISSUE_DATE, I.DUE_DATE, I.RETURN_DATE, I.STATUS
        FROM BOOK_ISSUE I JOIN BOOK B ON I.BOOKID=B.BOOKID JOIN MEMBER M ON I.MEMBER_ID=M.MEMBER_ID;
        ''')
        # Seed sample data once, so the application opens with usable records.
        if conn.execute('SELECT COUNT(*) FROM BOOK').fetchone()[0] == 0:
            authors = ['George Orwell', 'J.K. Rowling', 'R.K. Narayan', 'Paulo Coelho', 'Stephen Hawking']
            for name in authors:
                conn.execute('INSERT OR IGNORE INTO AUTHOR(AUTHOR_NAME) VALUES (?)', (name,))
            author_ids = {r['AUTHOR_NAME']: r['AUTHOR_ID'] for r in conn.execute('SELECT * FROM AUTHOR')}
            books = [
                ('B101', '1984', author_ids['George Orwell'], 'Fiction', 3, 3),
                ('B102', 'Animal Farm', author_ids['George Orwell'], 'Fiction', 2, 2),
                ('B103', 'Harry Potter and the Philosopher\'s Stone', author_ids['J.K. Rowling'], 'Fantasy', 4, 4),
                ('B104', 'The Guide', author_ids['R.K. Narayan'], 'Literature', 2, 2),
                ('B105', 'The Alchemist', author_ids['Paulo Coelho'], 'Fiction', 3, 3),
                ('B106', 'A Brief History of Time', author_ids['Stephen Hawking'], 'Science', 2, 2),
            ]
            conn.executemany('INSERT INTO BOOK VALUES (?,?,?,?,?,?)', books)
            members = [('Aarav Sharma','aarav@example.com','9876500011'),('Meera Singh','meera@example.com','9876500012'),('Kabir Verma','kabir@example.com','9876500013')]
            conn.executemany('INSERT INTO MEMBER(MEMBER_NAME,EMAIL,PHONE) VALUES (?,?,?)', members)


@app.route('/')
def dashboard():
    with connect_db() as conn:
        stats = {
            'books': conn.execute('SELECT COUNT(*) FROM BOOK').fetchone()[0],
            'copies': conn.execute('SELECT COALESCE(SUM(TOTAL_COPIES),0) FROM BOOK').fetchone()[0],
            'available': conn.execute('SELECT COALESCE(SUM(AVAILABLE_COPIES),0) FROM BOOK').fetchone()[0],
            'members': conn.execute('SELECT COUNT(*) FROM MEMBER').fetchone()[0],
            'issued': conn.execute("SELECT COUNT(*) FROM BOOK_ISSUE WHERE STATUS='ISSUED'").fetchone()[0],
        }
        recent = conn.execute('SELECT * FROM ISSUE_DETAILS ORDER BY ISSUE_ID DESC LIMIT 6').fetchall()
    return render_template('dashboard.html', stats=stats, recent=recent)


@app.route('/books', methods=['GET','POST'])
def books():
    if request.method == 'POST':
        book_id = request.form.get('book_id','').strip()
        title = request.form.get('title','').strip()
        author = request.form.get('author','').strip()
        category = request.form.get('category','General').strip() or 'General'
        try:
            copies = max(1, int(request.form.get('copies','1')))
            if not book_id or not title or not author:
                raise ValueError('Please enter Book ID, title, and author.')
            with connect_db() as conn:
                conn.execute('INSERT OR IGNORE INTO AUTHOR(AUTHOR_NAME) VALUES (?)',(author,))
                author_id = conn.execute('SELECT AUTHOR_ID FROM AUTHOR WHERE AUTHOR_NAME=?',(author,)).fetchone()['AUTHOR_ID']
                conn.execute('INSERT INTO BOOK VALUES (?,?,?,?,?,?)',(book_id,title,author_id,category,copies,copies))
            flash('Book added successfully.', 'success')
        except sqlite3.IntegrityError:
            flash('Book ID already exists. Use a unique Book ID.', 'error')
        except (ValueError, TypeError):
            flash('Please enter valid book details and a positive number of copies.', 'error')
        return redirect(url_for('books'))
    q = request.args.get('q','').strip()
    with connect_db() as conn:
        if q:
            records = conn.execute('SELECT B.*, A.AUTHOR_NAME FROM BOOK B LEFT JOIN AUTHOR A ON B.AUTHOR_ID=A.AUTHOR_ID WHERE B.TITLE LIKE ? OR B.BOOKID LIKE ? OR A.AUTHOR_NAME LIKE ? ORDER BY B.TITLE', (f'%{q}%',f'%{q}%',f'%{q}%')).fetchall()
        else:
            records = conn.execute('SELECT B.*, A.AUTHOR_NAME FROM BOOK B LEFT JOIN AUTHOR A ON B.AUTHOR_ID=A.AUTHOR_ID ORDER BY B.TITLE').fetchall()
    return render_template('books.html', books=records, q=q)


@app.route('/members', methods=['GET','POST'])
def members():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        email = request.form.get('email','').strip() or None
        phone = request.form.get('phone','').strip() or None
        if not name:
            flash('Member name is required.', 'error')
        else:
            try:
                with connect_db() as conn:
                    conn.execute('INSERT INTO MEMBER(MEMBER_NAME,EMAIL,PHONE) VALUES (?,?,?)',(name,email,phone))
                flash('Member registered successfully.', 'success')
            except sqlite3.IntegrityError:
                flash('This email is already registered.', 'error')
        return redirect(url_for('members'))
    with connect_db() as conn:
        records = conn.execute('SELECT * FROM MEMBER ORDER BY MEMBER_ID DESC').fetchall()
    return render_template('members.html', members=records)


@app.route('/issues', methods=['GET','POST'])
def issues():
    if request.method == 'POST':
        book_id = request.form.get('book_id','').strip()
        member_id = request.form.get('member_id','').strip()
        due_date = request.form.get('due_date','').strip()
        if not due_date:
            due_date = (date.today()+timedelta(days=14)).isoformat()
        try:
            with connect_db() as conn:
                book = conn.execute('SELECT AVAILABLE_COPIES FROM BOOK WHERE BOOKID=?',(book_id,)).fetchone()
                member = conn.execute('SELECT MEMBER_ID FROM MEMBER WHERE MEMBER_ID=?',(member_id,)).fetchone()
                if not book:
                    flash('Book not found.', 'error')
                elif not member:
                    flash('Member not found.', 'error')
                elif book['AVAILABLE_COPIES'] <= 0:
                    flash('No copies are currently available.', 'error')
                else:
                    conn.execute('INSERT INTO BOOK_ISSUE(BOOKID,MEMBER_ID,ISSUE_DATE,DUE_DATE,STATUS) VALUES (?,?,?,?,?)',(book_id,member_id,date.today().isoformat(),due_date,'ISSUED'))
                    conn.execute('UPDATE BOOK SET AVAILABLE_COPIES=AVAILABLE_COPIES-1 WHERE BOOKID=?',(book_id,))
                    flash('Book issued successfully.', 'success')
        except sqlite3.Error as e:
            flash(f'Could not issue book: {e}', 'error')
        return redirect(url_for('issues'))
    with connect_db() as conn:
        active = conn.execute("SELECT I.*, B.TITLE, M.MEMBER_NAME FROM BOOK_ISSUE I JOIN BOOK B ON I.BOOKID=B.BOOKID JOIN MEMBER M ON I.MEMBER_ID=M.MEMBER_ID WHERE I.STATUS='ISSUED' ORDER BY I.ISSUE_ID DESC").fetchall()
        history = conn.execute('SELECT * FROM ISSUE_DETAILS ORDER BY ISSUE_ID DESC LIMIT 30').fetchall()
        book_options = conn.execute('SELECT BOOKID,TITLE,AVAILABLE_COPIES FROM BOOK WHERE AVAILABLE_COPIES>0 ORDER BY TITLE').fetchall()
        member_options = conn.execute('SELECT MEMBER_ID,MEMBER_NAME FROM MEMBER ORDER BY MEMBER_NAME').fetchall()
    return render_template('issues.html', active=active, history=history, books=book_options, members=member_options, default_due=(date.today()+timedelta(days=14)).isoformat())


@app.route('/return/<int:issue_id>', methods=['POST'])
def return_book(issue_id):
    with connect_db() as conn:
        issue = conn.execute("SELECT BOOKID FROM BOOK_ISSUE WHERE ISSUE_ID=? AND STATUS='ISSUED'",(issue_id,)).fetchone()
        if issue:
            conn.execute("UPDATE BOOK_ISSUE SET STATUS='RETURNED', RETURN_DATE=? WHERE ISSUE_ID=?",(date.today().isoformat(),issue_id))
            conn.execute('UPDATE BOOK SET AVAILABLE_COPIES=AVAILABLE_COPIES+1 WHERE BOOKID=?',(issue['BOOKID'],))
            flash('Book returned successfully.', 'success')
        else:
            flash('Issue record not found or already returned.', 'error')
    return redirect(url_for('issues'))


@app.route('/reports')
def reports():
    with connect_db() as conn:
        inventory = conn.execute('SELECT B.BOOKID,B.TITLE,A.AUTHOR_NAME,B.CATEGORY,B.TOTAL_COPIES,B.AVAILABLE_COPIES FROM BOOK B LEFT JOIN AUTHOR A ON B.AUTHOR_ID=A.AUTHOR_ID ORDER BY B.TITLE').fetchall()
        category = conn.execute('SELECT CATEGORY,COUNT(*) AS BOOK_COUNT,SUM(TOTAL_COPIES) AS COPIES FROM BOOK GROUP BY CATEGORY ORDER BY CATEGORY').fetchall()
        issue_counts = conn.execute('SELECT B.TITLE,COUNT(I.ISSUE_ID) AS ISSUE_COUNT FROM BOOK B LEFT JOIN BOOK_ISSUE I ON B.BOOKID=I.BOOKID GROUP BY B.BOOKID ORDER BY ISSUE_COUNT DESC,B.TITLE').fetchall()
        issued = conn.execute("SELECT * FROM ISSUE_DETAILS WHERE STATUS='ISSUED' ORDER BY DUE_DATE").fetchall()
    return render_template('reports.html', inventory=inventory, category=category, issue_counts=issue_counts, issued=issued)


@app.route('/health')
def health():
    return {'status':'ok','database':str(DB_PATH.name)}



if __name__ == '__main__':
    init_db()
    print('Library Management System is starting at http://127.0.0.1:5000')
    app.run(host='127.0.0.1', port=5000, debug=False)
