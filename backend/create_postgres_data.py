import environ
import os

import django
import psycopg2
from datetime import datetime, timedelta
from django.contrib.auth.hashers import make_password
from psycopg2 import sql

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")
django.setup()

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
    (1, "x10", 0.5, "Δ1", 0.5),
    (1, "x20", 6.0, "Δ2", 1.0),
    (1, "x30", 10.0, "Δ3", 2.0),
    (1, "x40", 0.0, "Δ4", 0.0),
    (2, "x10", 1.5, "Δ1", 0.5),
    (2, "x20", 8.0, "Δ2", 2.0),
    (2, "x30", 10.0, "Δ3", 2.0),
    (2, "x40", 12.0, "Δ4", 2.0),
    (3, "x10", 8.2, "Δ1", 1.2),
    (3, "x20", 4.4, "Δ2", 0.8),
    (3, "x30", 12.0, "Δ3", 3.0),
    (3, "x40", 15.3, "Δ4", 0.0),
]
planning_experiments = [
    # m, alpha, dof
    (4.0, 0.05, 3),
    (5.0, 0.1, 10),
    (4.0, 0.1, 4),
]

test_users = [
    {"username": "user1", "password": "pass1", "email": "user1@example.com", "first_name": "Ivanov Ivan"},
    {"username": "user2", "password": "pass2", "email": "user2@example.com", "first_name": "Иванов Иван"},
    {"username": "user3", "password": "pass3", "email": "user3@example.com", "first_name": "Петров Петр Петрович"},
    {"username": "user4", "password": "pass4", "email": "user4@example.com", "first_name": "Ivanov Ivan Ivanovich"},
    {"username": "user5", "password": "pass5", "email": "user5@example.com", "first_name": "Кызы Кызы"},
    {"username": "user6", "password": "pass6", "email": "user6@example.com", "first_name": "Иванова Анна Игоревна"},
    {"username": "user7", "password": "pass7", "email": "user7@example.com", "first_name": "Петрова Анна Игоревна"},
    {"username": "admin", "password": "admin", "email": "admin@admin.ru", "first_name": "Алексеев Алексей Алексеевич"},
    {"username": "vasya", "password": "promprog", "email": "vasya@vasya.ru", "first_name": "Ван"},
]

test_data = [
    (7, "TRADITIONAL", 1, datetime.now() - timedelta(days=50, minutes=50), 0, 0, 1),
    # can't be 0th attempt, but for testing
    (4, "TRADITIONAL", 1, datetime.now() - timedelta(days=50, minutes=61, seconds=5), 0, 0, 1),
    (6, "TRADITIONAL", 1, datetime.now() - timedelta(days=50, minutes=89, seconds=33), 0, 0, 1),
    (3, "TRADITIONAL", 1, datetime.now() - timedelta(days=50, minutes=91), 0, 0, 1),
    (8, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(days=50, seconds=30), 0, 0, 2),
    (7, "TRADITIONAL", 1, datetime.now() - timedelta(days=50), 0, 17, 1),
    (4, "TRADITIONAL", 1, datetime.now() - timedelta(days=50, minutes=1), 0, 17, 1),
    (6, "TRADITIONAL", 1, datetime.now() - timedelta(days=50), 0, 17, 1),
    (3, "TRADITIONAL", 1, datetime.now() - timedelta(days=50), 0, 17, 1),
    (8, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(days=50), 0, 17, 2),
    (1, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=30), 1, 5, 2),
    (1, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=30), 2, 4, 3),
    (1, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=20), 1, 10, 2),
    # должно вывести 4 (за последний час сделал несколько попыток)
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=10), 1, 7, 1),
    (
        2,
        "EXPERIMENT_PLANNING",
        1,
        datetime.now() - timedelta(minutes=5),
        1,
        15,
        1,
    ),  # attempt, completed_step, variant
    # должно вывести 15 (одна попытка, несколько выполненных шагов)
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=37), 3, 3, 1),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=35), 3, 8, 1),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=35), 3, 9, 1),
    # должно вывести 9 (одна попытка, несколько выполненных шагов)
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=35), 1, 10, 3),
    # должно вывести 10 (одна попытка, один выполненный шаг)
    (5, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=86), 3, 0, 1),
    (5, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=85), 3, 1, 1),
    # должно вывести ничего (все попытки за пределами часа)
    (6, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=80), 1, 9, 1),
    (
        6,
        "EXPERIMENT_PLANNING",
        1,
        datetime.now() - timedelta(minutes=37),
        2,
        3,
        1,
    ),
    # должно вывести 3 (одна попытка за пределом часа)
    (
        7,
        "EXPERIMENT_PLANNING",
        1,
        datetime.now() - timedelta(minutes=30),
        1,
        5,
        2,
    ),  # attempt, completed_step, variant
    (7, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=30), 2, 3, 1),
    (7, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=20), 1, 10, 2),
    # должно вывести 3 (за последний час сделал несколько попыток)
    (8, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=80), 1, 5, 2),
    (8, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=30), 2, 7, 1),
    (8, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=80), 1, 10, 2),
    # должно вывести 7 (некоторые попытки за пределом часа)
    (9, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=10), 2, 7, 1),
    (
        9,
        "EXPERIMENT_PLANNING",
        1,
        datetime.now() - timedelta(minutes=5),
        2,
        14,
        1,
    ),  # attempt, completed_step, variant
    # должно вывести 14 (одна попытка, несколько выполненных шагов)
    # итого 4 15 9 10 3 3 7 14 (актуально только при фильтре в час)
]

with psycopg2.connect(**db_config) as conn:
    with conn.cursor() as cursor:
        cursor.execute(
            "TRUNCATE TABLE auth_user, experiment_plannings, factors, user_actions RESTART IDENTITY CASCADE;"
        )

        for user_data in test_users:
            hashed_password = make_password(user_data["password"])
            cursor.execute(
                """
                INSERT INTO auth_user (username, password, email, is_superuser, is_staff, is_active, date_joined, first_name, last_name, study_group)
                VALUES (%s, %s, %s, %s, %s, %s, NOW(), %s, %s, %s)
                """,
                (
                    user_data["username"],
                    hashed_password,
                    user_data["email"],
                    False,
                    True if user_data["username"] == "admin" else False,
                    True,
                    user_data["first_name"],
                    "",
                    "МКС234",
                ),
            )

        for m, alpha, dof in planning_experiments:
            cursor.execute(
                """
            INSERT INTO experiment_plannings (m, alpha, dof) VALUES (%s, %s, %s)
            """,
                (m, alpha, dof),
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

        cursor.execute(
            """
            INSERT INTO exams (comment, is_active) VALUES (%s, %s)
            """,
            ("тестовое занятие", False),
        )
        insert_query = sql.SQL(
            """
                    INSERT INTO user_actions (user_id, regression_analysis_type, exam_id, completed_step_at, attempt_num, completed_step_num, variant_num)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
        )

        for record in test_data:
            cursor.execute(insert_query, record)
