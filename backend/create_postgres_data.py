import environ
import os

import django
import psycopg2
from datetime import datetime, timedelta
from django.contrib.auth.hashers import make_password
from psycopg2 import sql

from main.stages import old_step_number_to_index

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
    #
    (2, "x10", 1.5, "Δ1", 0.5),
    (2, "x20", 8.0, "Δ2", 2.0),
    (2, "x30", 10.0, "Δ3", 2.0),
    (2, "x40", 12.0, "Δ4", 2.0),
    #
    (3, "x10", 0.5, "Δ1", 0.5),
    (3, "x20", 4.0, "Δ2", 1.0),
    (3, "x30", 6.0, "Δ3", 2.0),
    (3, "x40", 8.0, "Δ4", 0.0),
    #
    (4, "x10", 0.5, "Δ1", 0.5),
    (4, "x20", 2.0, "Δ2", 1.0),
    (4, "x30", 4.0, "Δ3", 2.0),
    (4, "x40", 14.0, "Δ4", 0.0),
    #
    (5, "x10", 2.0, "Δ1", 1.0),
    (5, "x20", 1.5, "Δ2", 0.5),
    (5, "x30", 5.0, "Δ3", 1.0),
    (5, "x40", 15.0, "Δ4", 0.0),
    #
    (6, "x10", 3.0, "Δ1", 1.0),
    (6, "x20", 6.0, "Δ2", 1.0),
    (6, "x30", 9.0, "Δ3", 2.0),
    (6, "x40", 6.5, "Δ4", 0.0),
]
planning_experiments = [
    # m, alpha, dof
    (4.0, 0.05, 3),
    (5.0, 0.1, 10),
    (4.0, 0.1, 4),
    (4.0, 0.05, 3),
    (3.0, 0.1, 3),
    (3.0, 0.05, 3),
]

test_users = [
    {"username": "user1", "password": "b?r2teYhtn", "email": "user1@example.com", "first_name": "Ivanov Ivan"},
    {"username": "user2", "password": "b?r2teYhtn", "email": "user2@example.com", "first_name": "Иванов Иван"},
    {"username": "user3", "password": "b?r2teYhtn", "email": "user3@example.com", "first_name": "Петров Петр Петрович"},
    {"username": "user4", "password": "b?r2teYhtn", "email": "user4@example.com", "first_name": "Ivanov Ivan Ivanovich"},
    {"username": "user5", "password": "b?r2teYhtn", "email": "user5@example.com", "first_name": "Григорий"},
    {"username": "user6", "password": "b?r2teYhtn", "email": "user6@example.com", "first_name": "Иванова Анна Игоревна"},
    {"username": "user7", "password": "b?r2teYhtn", "email": "user7@example.com", "first_name": "Петрова Анна Игоревна"},
    {"username": "vasya", "password": "b?r2teYhtn", "email": "vasya@vasya.ru", "first_name": "Ван"},
    {"username": "admin", "password": "dcPx6()X#v", "email": "admin@admin.ru", "first_name": "Варнавский Александр Николаевич"},
]


test_data = [
    # user_id, ra_type, exam_id, completed_step_at, attempt, completed_step, variant, mistakes, score
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1200, seconds=30), 1, 0, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1200, seconds=25), 1, 1, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1193, seconds=26), 1, 2, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1186, seconds=27), 1, 3, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1178, seconds=28), 1, 4, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1170, seconds=29), 1, 5, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1163, seconds=30), 1, 6, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1155, seconds=31), 1, 7, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1147, seconds=32), 1, 8, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1139, seconds=33), 1, 9, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1132, seconds=34), 1, 10, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1124, seconds=35), 1, 11, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1116, seconds=36), 1, 12, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1108, seconds=37), 1, 13, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1101, seconds=38), 1, 14, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1093, seconds=39), 1, 15, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1082, seconds=15), 1, 16, 1, None, None),
    (2, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1070, seconds=32), 1, 17, 1, 2, 158),
    #
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1200, seconds=45), 1, 0, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1198, seconds=15), 1, 1, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1191, seconds=33), 1, 2, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1184, seconds=27), 1, 3, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1176, seconds=49), 1, 4, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1168, seconds=12), 1, 5, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1161, seconds=30), 1, 6, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1153, seconds=45), 1, 7, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1146, seconds=28), 1, 8, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1138, seconds=55), 1, 9, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1131, seconds=20), 1, 10, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1123, seconds=42), 1, 11, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1115, seconds=55), 1, 12, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1107, seconds=18), 1, 13, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1100, seconds=50), 1, 14, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1092, seconds=22), 1, 15, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1081, seconds=10), 1, 16, 1, None, None),
    (3, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1069, seconds=39), 1, 17, 1, 9, 119),
    #
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1195, seconds=40), 1, 0, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1187, seconds=22), 1, 1, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1179, seconds=55), 1, 2, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1173, seconds=10), 1, 3, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1165, seconds=35), 1, 4, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1158, seconds=20), 1, 5, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1150, seconds=45), 1, 6, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1143, seconds=18), 1, 7, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1135, seconds=49), 1, 8, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1128, seconds=30), 1, 9, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1120, seconds=55), 1, 10, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1113, seconds=40), 1, 11, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1106, seconds=12), 1, 12, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1098, seconds=35), 1, 13, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1091, seconds=5), 1, 14, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1083, seconds=25), 1, 15, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1075, seconds=40), 1, 16, 3, None, None),
    (4, "EXPERIMENT_PLANNING", 1, datetime.now() - timedelta(minutes=1066, seconds=20), 1, 17, 3, 0, 194),
    #
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=8, minutes=13), 1, 0, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=8, minutes=3), 1, 1, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=7, minutes=51), 1, 2, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=7, minutes=38), 1, 3, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=7, minutes=25), 1, 4, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=7, minutes=11), 1, 5, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=6, minutes=58), 1, 6, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=6, minutes=45), 1, 7, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=6, minutes=32), 1, 8, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=6, minutes=19), 1, 9, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=6, minutes=5), 1, 10, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=5, minutes=52), 1, 11, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=5, minutes=39), 1, 12, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=5, minutes=25), 1, 13, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=5, minutes=11), 1, 14, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=4, minutes=56), 1, 15, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=4, minutes=42), 1, 16, 3, None, None),
    (5, "EXPERIMENT_PLANNING", 2, datetime.now() - timedelta(hours=4, minutes=27), 1, 17, 3, 0, 149),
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
                    "" if user_data["username"] == "admin" else "МКС234",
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
        cursor.execute(
            """
            INSERT INTO exams (comment, is_active) VALUES (%s, %s)
            """,
            ("МКС123 01.09", False),
        )
        insert_query = sql.SQL(
            """
                    INSERT INTO user_actions (user_id, regression_analysis_type, exam_id, completed_step_at, attempt_num, completed_step_num, variant_num, mistakes, score)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
        )

        for record in test_data:
            row = list(record)
            row[5] = old_step_number_to_index(row[5])  # completed_step_num = index
            cursor.execute(insert_query, tuple(row))
