import psycopg2

import environ


env = environ.Env()
env.read_env(env.str("ENV_PATH", "../.env.dependencies"))

db_config = {
    "dbname": env("POSTGRES_DB"),
    "user": env("POSTGRES_USER"),
    "password": env("POSTGRES_PASSWORD"),
    "host": "db",
    "port": "5432",
}

factors = [
    (1, "x10", 0.5, "delta1", 0.5),
    (1, "x20", 6.0, "delta2", 1.0),
    (1, "x30", 10.0, "delta3", 2.0),
    (1, "x40", 0.0, "delta4", 0.0),
    # (2, "x10", 1.5, "delta1", 0.5),
]
planning_experiments = [
    (4.0, 0.05),
    # (3.0, 0.01),
]

with psycopg2.connect(**db_config) as conn:
    with conn.cursor() as cursor:
        for m, alpha in planning_experiments:
            cursor.execute(
                """
            INSERT INTO experiment_plannings (m, alpha) VALUES (%s, %s)
            """,
                (m, alpha),
            )

        for (
            experiment_id,
            factor_name,
            factor_value,
            delta_name,
            delta_value,
        ) in factors:
            cursor.execute(
                """
            INSERT INTO factors (experiment_planning_id, factor_name, factor_value, delta_name, delta_value) VALUES (%s, %s, %s, %s, %s)
            """,
                (experiment_id, factor_name, factor_value, delta_name, delta_value),
            )
