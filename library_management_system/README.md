# Library Management System — DBMS Mini Project

A small Flask + SQLite web app for managing book inventory, members, book issue/return transactions, and reports.

## Quick start (Windows)
1. Extract the ZIP folder.
2. Double-click **`start.bat`**. It creates a local virtual environment, installs Flask, and starts the app.
3. The browser opens at **http://127.0.0.1:5000**.
4. To stop the app, go to the black terminal window and press **Ctrl+C**.

Python 3.10+ must be installed. On first run, an internet connection is needed to install Flask. If Windows cannot find Python, install it from https://www.python.org/downloads/ and check **Add Python to PATH** during setup.

## Features
- Dashboard with book, copy, member, and active-issue counts
- Add and search books (book ID, title, author, category, copy count)
- Register members
- Issue books with a due date; inventory count is reduced
- Return books; inventory count is restored
- Reports: inventory, category grouping, issue counts, active issues
- SQLite database, foreign keys, CHECK constraints, UNIQUE constraints, indexes, and a view
- Seeded example records on first launch so the screens are populated

## Database
The database file `library.db` is created automatically in this folder on first run. Tables: `AUTHOR`, `BOOK`, `MEMBER`, `BOOK_ISSUE`. The SQL examples are in `library_queries.sql`.


## Academic prototype note
This is a local demonstration project. It has no login/authentication or fine calculation and is not intended to be deployed publicly as-is.
