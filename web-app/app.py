import os

from dotenv import load_dotenv


from flask import Flask, redirect, request, url_for
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect


from werkzeug.middleware.proxy_fix import ProxyFix

from account.routes import bp as account, load_user

from audio.routes import bp as audio
from db import close_db


from meetings.routes import bp as meetings
from members.routes import bp as members
from review.routes import bp as review


def create_app(config=None):


    load_dotenv()

    app=Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY"),

        INVITE=os.getenv("INVITE",""),

        MONGO_URI=os.getenv("MONGO_URI", "mongodb://localhost:27017"),

        MONGO_DB=os.getenv("MONGO_DB", "standup"),




        SITE=os.getenv("SITE","http://localhost:8000"),

        RECORDING_MODES=("upload", "room", "online"),

        MAX_CONTENT_LENGTH=200*1024*1024 + 64*1024,
        
        WTF_CSRF_TIME_LIMIT=None,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )


    app.config.update(config or {})


    if app.config["SITE"].startswith("https://"):
        app.config["SESSION_COOKIE_SECURE"]=True
        app.wsgi_app=ProxyFix(app.wsgi_app,x_proto=1)


    login=LoginManager(app)

    login.login_view="account.login"
    login.user_loader(load_user)




    @app.before_request
    def require_login():
        public={"health","static","account.register","account.login"}


        if request.endpoint not in public and request.endpoint and not current_user.is_authenticated:
            return login.unauthorized()


    CSRFProtect(app)
    app.teardown_appcontext(close_db)


    for blueprint in (account,members,meetings,review,audio):
        app.register_blueprint(blueprint)




    @app.get("/")
    def home():
        return redirect(url_for("meetings.index"))

    @app.get("/health")
    def health():
        return {"ok":True}

    return app
