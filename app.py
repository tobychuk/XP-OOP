from flask import Flask, render_template, request, redirect, url_for
from datetime import date

app = Flask(__name__)
app.secret_key = "questlog-secret"


@app.route('/')
def index():
    return render_template('index.html',)

@app.route('/game_detail')
def game_detail():
    return render_template('game_detail.html',)


@app.route('/diary')
def diary():
    return render_template('diary.html',)

@app.route('/reviews')
def reviews():
    return render_template('reviews.html',)

@app.route('/user_profile')
def user_profile():
    return render_template('user_profile.html',)



if __name__ == '__main__':
    app.run(debug=True, port=5000)
