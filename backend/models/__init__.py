from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from models.user import User
from models.message import Message
from models.file import FileRecord
from models.network_log import NetworkLog
