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
