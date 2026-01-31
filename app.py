import os
import pymysql
from datetime import timedelta
from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

pymysql.install_as_MySQLdb()
load_dotenv()

db = SQLAlchemy()
migrate = Migrate()

app = Flask(__name__)
CORS(app)

# -------------------------
# Database Configuration
# -------------------------
app.config['SQLALCHEMY_DATABASE_URI'] = (
    f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASS')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# -------------------------
# JWT Configuration
# -------------------------
app.config['JWT_SECRET_KEY'] = os.getenv("JWT_SECRET_KEY", "dev-secret-key")
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)

jwt = JWTManager(app)

blacklist = set()


@jwt.token_in_blocklist_loader
def check_if_token_in_blacklist(jwt_header, jwt_payload):
    return jwt_payload["jti"] in blacklist


# -------------------------
# JWT Blacklist (Token Revoke)
# -------------------------

db.init_app(app)
migrate.init_app(app, db)

import config.handleError
import models
import front.routes
import admin.routes

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
