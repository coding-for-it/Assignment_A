from sqlalchemy import inspect, text

import models  # noqa: F401  (registers all tables)
from database import Base, engine

columns = [c["name"] for c in inspect(engine).get_columns("agents")]

with engine.begin() as connection:
    if "api_key_hash" not in columns:
        connection.execute(text("ALTER TABLE agents ADD COLUMN api_key_hash VARCHAR(64) NULL"))
        connection.execute(
            text("ALTER TABLE agents ADD UNIQUE INDEX uq_agents_api_key_hash (api_key_hash)")
        )
        print("Added agents.api_key_hash")
    else:
        print("agents.api_key_hash already exists")

Base.metadata.create_all(engine)  # creates any missing tables, e.g. subscriptions
print("Migration done")