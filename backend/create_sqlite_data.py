import sqlite3

conn = sqlite3.connect("db.sqlite3")
cursor = conn.cursor()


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

for m, alpha in planning_experiments:
    cursor.execute(
        """
    INSERT INTO experiment_plannings (m, alpha) VALUES (?, ?)
    """,
        (m, alpha),
    )

for experiment_id, factor_name, factor_value, delta_name, delta_value in factors:
    cursor.execute(
        """
    INSERT INTO factors (experiment_planning_id, factor_name, factor_value, delta_name, delta_value) VALUES (?, ?, ?, ?, ?)
    """,
        (experiment_id, factor_name, factor_value, delta_name, delta_value),
    )

conn.commit()
conn.close()
