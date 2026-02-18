import os
from datetime import datetime
from flask import Flask, render_template, request, flash, redirect, url_for
from sqlalchemy import or_
from data_models import db, Author, Book


def create_app() -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")

    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"sqlite:///{os.path.join(basedir, 'data/library.sqlite')}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.route("/", methods=["GET", "POST"])
    def home():
        """Display the library homepage with optional sorting and search."""
        sort = request.args.get("sort", "title")
        query_string = request.args.get("q", "").strip()

        query = Book.query.join(Author)

        if query_string:
            pattern = f"%{query_string}%"
            query = query.filter(
                or_(
                    Book.title.ilike(pattern),
                    Author.name.ilike(pattern),
                    Book.isbn.ilike(pattern),
                )
            )

        if sort == "author":
            query = query.order_by(Author.name, Book.title)
        else:
            query = query.order_by(Book.title)

        books = query.all()
        return render_template("home.html", books=books, q=query_string)

    @app.route("/add_author", methods=["GET", "POST"])
    def add_author():
        """Create a new author from form data or show the author form."""
        if request.method == "POST":
            name = request.form["name"]

            birth_date_str = request.form.get("birth_date") or None
            death_date_str = request.form.get("date_of_death") or None

            birth_date = (
                datetime.strptime(birth_date_str, "%Y-%m-%d").date()
                if birth_date_str
                else None
            )
            date_of_death = (
                datetime.strptime(death_date_str, "%Y-%m-%d").date()
                if death_date_str
                else None
            )

            author = Author(
                name=name,
                birth_date=birth_date,
                date_of_death=date_of_death,
            )
            db.session.add(author)
            db.session.commit()
            flash("Author added successfully!")
            return redirect(url_for("add_author"))

        return render_template("add_author.html")

    @app.route("/add_book", methods=["GET", "POST"])
    def add_book():
        """Create a new book from form data or show the book form."""
        authors = Author.query.all()

        if request.method == "POST":
            isbn = request.form["isbn"]
            title = request.form["title"]
            publication_year = request.form.get("publication_year")
            author_id = request.form["author_id"]

            book = Book(
                isbn=isbn,
                title=title,
                publication_year=publication_year,
                author_id=author_id,
            )
            db.session.add(book)
            db.session.commit()
            flash("Book added successfully!")
            return redirect(url_for("home"))

        return render_template("add_book.html", authors=authors)

    @app.route("/book/<int:book_id>/delete", methods=["POST"])
    def delete_book(book_id: int):
        """Delete a book (and its author if orphaned), then redirect home."""
        book = Book.query.get_or_404(book_id)
        author = book.author

        db.session.delete(book)
        db.session.commit()

        if not author.books:
            db.session.delete(author)
            db.session.commit()

        flash("Book deleted successfully!")
        return redirect(url_for("home"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
