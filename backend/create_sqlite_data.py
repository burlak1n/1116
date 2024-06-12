import sqlite3

# Подключение к базе данных (создаст файл базы данных, если его нет)
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()


factors = [
    ('x1', 0.5, 'delta1', 0.5),
    ('x2', 6.0, 'delta2', 1.0),
    ('x3', 10.0, 'delta3', 2.0),
    ('x4', 0.0, 'delta4', 0.0),
]
planning_experiments = [
    (4.0, 0.05),
]

# Заполнение данных
for m, alpha in planning_experiments:
    # Вставка планирования эксперимента
    cursor.execute('''
    INSERT INTO experiment_plannings (m, alpha) VALUES (?, ?)
    ''', (m, alpha))

    # Получение id последнего вставленного планирования
    experiment_id = cursor.lastrowid

    for factor_name, factor_value, delta_name, delta_value in factors:
        cursor.execute('''
        INSERT INTO factors (experiment_planning_id, factor_name, factor_value, delta_name, delta_value) VALUES (?, ?, ?, ?, ?)
        ''', (experiment_id, factor_name, factor_value, delta_name, delta_value))

# Сохранение изменений
conn.commit()

# Закрытие соединения с базой данных
conn.close()
