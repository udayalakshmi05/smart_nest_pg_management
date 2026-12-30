from sqlalchemy import create_engine, text
from config import Config

try:
    engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)

    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT DATABASE()")
        )

        print("Database Connection Successful!")
        print("Connected Database:", result.scalar())

    engine.dispose()

except Exception as error:
    print("Database Connection Failed!")
    print(error)