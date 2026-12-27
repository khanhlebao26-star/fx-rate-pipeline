import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql

TEST_DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 5435,
    "dbname": "fx_rates_test",
    "user": "fx_test",
    "password": "fx_test_password",
}

@pytest.fixture
def db_connect():
    if os.getenv("FX_RUN_INTEGRATION") != "1":
        pytest.skip("Set FX_RUN_INTEGRATION=1 to run integration tests")
        
    schema_name = f"test_{uuid4().hex}"
    
    schema_file = (
        Path(__file__).resolve().parents[2]
        / "sql"
        / "01_create_table.sql"
    )
    
    with psycopg.connect(
        **TEST_DB_CONFIG,
        autocommit=True,
    ) as admin:
        
        database_name, user_name = admin.execute(
            "SELECT current_database(), current_user"
        ).fetchone()
        
        if database_name != "fx_rates_test" or user_name != "fx_test":
            raise RuntimeError("Unexpected database or user")
        
        admin.execute(
            sql.SQL("CREATE SCHEMA {}").format(
                sql.Identifier(schema_name)
            )
        )
        
        def connect():
            return psycopg.connect(
                **TEST_DB_CONFIG,
                options=f"-c search_path={schema_name}",
            )
            
        try:
            with connect() as conn:
                conn.execute(
                    schema_file.read_text(encoding="utf-8")
                )
            yield connect
            
        finally:
            admin.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(
                    sql.Identifier(schema_name)
                )
            )