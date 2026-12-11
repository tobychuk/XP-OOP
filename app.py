<<<<<<< HEAD
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from flask_wtf import FlaskForm
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from wtforms import StringField, SelectField, TextAreaField, FloatField, SubmitField, PasswordField
from wtforms.validators import DataRequired, Length, Optional, Regexp, NumberRange
from request import find_best_game, get_game_detail, suggest_games, suggest_news, suggest_game_of_the_day
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import joinedload

import requests
from datetime import datetime
import enum

app = Flask(__name__)
app.secret_key = "xplog-secret"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///xp.db'
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

class Rating(enum.Enum):
    POOR = "Poor"
    FAIR = "Fair"
    GOOD = "Good"
    VERY_GOOD = "Very Good"
    EXCELLENT = "Excellent"


class Platform(enum.Enum):
    PC = "PC"
    XBOX = "Xbox"
    PS = "PlayStation"
    NS = "Nintendo Switch"


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(15), unique=False)
    username = db.Column(db.String(15), unique=True, index=True)
    town = db.Column(db.String(25))
    bio = db.Column(db.Text(200), nullable=True)
    hours_logged = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)
    logs = db.relationship("Log",back_populates="user")
    password = db.Column(db.String(250), nullable=False)


class Log(db.Model):
    __tablename__ = 'reviews'
    id = db.Column(db.Integer, primary_key=True)
    game = db.Column(db.String(100), unique=False)
    game_id = db.Column(db.String(100), unique=False)
    image = db.Column(db.String(500), nullable=True)
    description = db.Column(db.String(500), nullable=True)
    platform = db.Column(db.Enum(Platform), nullable=False)
    rating = db.Column(db.Enum(Rating), nullable=False)
    context = db.Column(db.Text(200))
    hours = db.Column(db.Float, unique=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    user = db.relationship("User", back_populates="logs")
    created_at = db.Column(db.DateTime, default=datetime.now)


class UserForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=15)])
    username = StringField("Username", validators=[
        DataRequired(),
        Length(min=3, max=15),
    ])
    town = StringField("Town", validators=[Optional(), Length(max=25)])
    bio = TextAreaField("Bio", validators=[Optional(), Length(max=200)])
    password = StringField("Password", validators=[Optional(), Length(max=200)])
    submit = SubmitField("Create profile")


class LogForm(FlaskForm):
    game_id = StringField("ID", validators=[DataRequired(), Length(max=100)])
    game = StringField("Game", validators=[DataRequired(), Length(max=100)])
    platform = SelectField(
        "Platform",
        choices=[(p.name, p.value) for p in Platform],
        validators=[DataRequired()],
    )
    rating = SelectField(
        "Rating",
        choices=[(r.name, r.value) for r in Rating],
        validators=[DataRequired()],
    )
    context = TextAreaField("Review / notes", validators=[Optional(), Length(max=200)])
    hours = FloatField("Hours played", validators=[Optional(), NumberRange(min=0)])
    image = StringField("Image", validators=[DataRequired(), Length(max=100)])
    submit = SubmitField("Save")


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log in")

class UpdateUserForm(UserForm):
    password = PasswordField("New password (leave blank to keep)", validators=[Optional(), Length(min=6, max=200)])
    submit = SubmitField("Save changes")


# from app import app, db
#
# with app.app_context():
#     db.drop_all()
#     db.create_all()


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/')
@login_required
def index():
    games = []
    game_suggestion = suggest_game_of_the_day()
    try:
        games = suggest_games()
    except requests.RequestException:
            flash("Game search is unavailable right now.")

    try:
        news = suggest_news()
    except requests.RequestException:
            flash("News search is unavailable right now.")

    return render_template('index.html', games=games, news=news, game_d=game_suggestion)


@app.route("/game/<int:game_id>", methods=["GET", "POST"])
@login_required
def game_detail(game_id):
    try:
        game = get_game_detail(game_id)

    except requests.RequestException:
        flash("Couldn't load that game right now.")
        return redirect(url_for("search"))

    if game is None:
        flash("Game not found.")
        return redirect(url_for("search"))

    form = LogForm()
    if form.validate_on_submit():
        hours = form.hours.data or 0
        log = Log(
            game_id=form.game_id.data,
            game=form.game.data.strip(),
            platform=Platform[form.platform.data],
            rating=Rating[form.rating.data],
            context=form.context.data or None,
            hours=form.hours.data,
            user_id=current_user.id,
            image=form.image.data,
        )
        db.session.add(log)
        current_user.hours_logged = (current_user.hours_logged or 0) + hours
        db.session.commit()
        flash("Log saved!")
        return redirect(url_for("index"))

    if form.is_submitted():
        for field_name, errors in form.errors.items():
            label = getattr(form, field_name).label.text
            for error in errors:
                print(error)
                flash(f"{label}: {error}", "error")

    return render_template("game_detail.html", game=game, form=form, user=current_user)


@app.route('/diary')
@login_required
def diary():
    return render_template('diary.html', user=current_user)


@app.route('/search_games', methods=["GET", "POST"])
@login_required
def search():
    query = request.args.get("query", "").strip().lower()
    game = None
    if query:
        try:
            game = find_best_game(query)
        except requests.RequestException:
            flash("Game search is unavailable right now.")
    return render_template("search_games.html", game=game, query=query)

@app.route('/user_profile')
@login_required
def user_profile():
    fav_logs = (
        Log.query
        .filter(Log.user_id == current_user.id, Log.rating == Rating.EXCELLENT)
        .order_by(func.random())
        .limit(4)
        .all()
    )
    recent_logs = (
        Log.query
        .filter(Log.user_id == current_user.id)
        .order_by(Log.created_at.desc())
        .limit(6)
        .all()
    )
    return render_template(
        'user_profile.html',
        user=current_user,
        fav_logs=fav_logs,
        recent_logs=recent_logs,
        is_own=True,
    )


def get_profile():
    return User.query.first()


@app.route("/setup_user", methods=["GET", "POST"])
def create_profile():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    form = UserForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            return render_template("profile_setup.html", error="Username already taken!")
        hashed_password = generate_password_hash(form.password.data, method="pbkdf2:sha256")
        db.session.add(User(name=form.name.data, username=form.username.data, town=form.town.data, bio=form.bio.data, password=hashed_password))
        db.session.commit()
        return redirect(url_for("index"))
    return render_template("profile_setup.html", form=form)


@app.route("/update_user", methods=["GET", "POST"])
@login_required
def update_profile():
    user = User.query.first()
    form = UserForm(obj=user)

    if form.validate_on_submit():
        form.populate_obj(user)
        db.session.commit()
        return redirect(url_for("user_profile"))
    return render_template("profile_update.html", form=form, current=user)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    form = LoginForm()
    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("index"))
        else:
            return render_template("login.html", error="Invalid username or password", form=form)
    return render_template("login.html", form=form)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/reviews")
@login_required
def reviews():
    recent = (
        Log.query
        .options(joinedload(Log.user))
        .order_by(Log.created_at.desc())
        .limit(15)
        .all()
    )
    return render_template("reviews.html", reviews=recent)


def render_profile(profile_user):
    fav_logs = (
        Log.query
        .filter(Log.user_id == profile_user.id, Log.rating == Rating.EXCELLENT)
        .order_by(func.random())
        .limit(4)
        .all()
    )
    recent_logs = (
        Log.query
        .filter(Log.user_id == profile_user.id)
        .order_by(Log.created_at.desc())
        .limit(6)
        .all()
    )
    return render_template(
        'user_profile.html',
        user=profile_user,
        fav_logs=fav_logs,
        recent_logs=recent_logs,
        is_own=(profile_user.id == current_user.id),
    )


@app.route('/u/<username>')
@login_required
def public_profile(username):
    profile_user = User.query.filter_by(username=username).first_or_404()
    return render_profile(profile_user)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
=======
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, Regexp
from request import find_best_game, get_game_detail
import requests
from datetime import datetime
import enum

app = Flask(__name__)
app.secret_key = "questlog-secret"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///xp.db'
db = SQLAlchemy(app)


class Rating(enum.Enum):
    POOR = "Poor"
    FAIR = "Fair"
    GOOD = "Good"
    VERY_GOOD = "Very Good"
    EXCELLENT = "Excellent"


class Platform(enum.Enum):
    PC = "PC"
    XBOX = "Xbox"
    PS = "PlayStation"
    NS = "Nintendo Switch"



class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(15), unique=False)
    username = db.Column(db.String(15), unique=True, index=True)
    town = db.Column(db.String(25))
    bio = db.Column(db.Text(200), nullable=True)
    hours_logged = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)
    logs = db.relationship("Log",back_populates="user")

class Log(db.Model):
    __tablename__ = 'reviews'
    id = db.Column(db.Integer, primary_key=True)
    game = db.Column(db.String(25), unique=False)
    platform = db.Column(db.Enum(Platform), nullable=False)
    rating = db.Column(db.Enum(Rating), nullable=False)
    context = db.Column(db.Text(200))
    hours = db.Column(db.Float, unique=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    user = db.relationship("User", back_populates="logs")
    created_at = db.Column(db.DateTime, default=datetime.now)


@app.route('/')
def index():
    return render_template('index.html',)

@app.route("/game/<int:game_id>", methods=["GET", "POST"])
def game_detail(game_id):
    try:
        game = get_game_detail(game_id)
    except requests.RequestException:
        flash("Couldn't load that game right now.")
        return redirect(url_for("search"))

    if game is None:
        flash("Game not found.")
        return redirect(url_for("search"))

    # form = LogForm()
    # if form.validate_on_submit():
    #     log = Log(
    #         game_id=game["id"],
    #         game_title=game["title"],
    #         game_year=game["year"],
    #         game_developer=game["developer"],
    #         game_rating=game["rating"],
    #         game_image=game["image"],
    #         platform=Platform[form.platform.data],
    #         rating=Rating[form.rating.data],
    #         context=form.context.data,
    #         user_id=User.query.first().id,
    #     )
    #     db.session.add(log)
    #     db.session.commit()
    #     flash("Logged!")
    #     return redirect(url_for("index"))

    return render_template("game_detail.html", game=game,)


@app.route('/diary')
def diary():
    return render_template('diary.html',)

@app.route('/reviews')
def reviews():
    return render_template('reviews.html',)

@app.route('/search_games', methods=["GET", "POST"])
def search():
    query = request.args.get("query", "").strip().lower()
    game = None
    if query:
        try:
            game = find_best_game(query)
        except requests.RequestException:
            flash("Game search is unavailable right now.")
    return render_template("search_games.html", game=game, query=query)

@app.route('/user_profile')
def user_profile():
    return render_template('user_profile.html',user=User.query.first())

def get_profile():
    return User.query.first()

@app.before_request
def require_user():

    if request.endpoint in ("create_profile", "static"):
        return
    if get_profile() is None:
        return redirect(url_for("create_profile"))

class UserForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=15)])
    username = StringField("Username", validators=[
        DataRequired(),
        Length(min=3, max=15),
    ])
    town = StringField("Town", validators=[Optional(), Length(max=25)])
    bio = TextAreaField("Bio", validators=[Optional(), Length(max=200)])
    submit = SubmitField("Create profile")

@app.route("/setup_user", methods=["GET", "POST"])
def create_profile():
    if get_profile() is not None:
        return redirect(url_for("index"))

    form = UserForm()
    if form.validate_on_submit():
        db.session.add(User(name=form.name.data, username=form.username.data, town=form.town.data, bio=form.bio.data))
        db.session.commit()
        return redirect(url_for("index"))
    return render_template("profile_setup.html", form=form)



if __name__ == '__main__':
    app.run(debug=True, port=5000)
>>>>>>> eefea5677b4f9aa72d897e45c3e702358209ca11
