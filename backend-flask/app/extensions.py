from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData

# Solo describe el esquema; Flask nunca crea tablas.
db = SQLAlchemy(metadata=MetaData(schema="content"))
