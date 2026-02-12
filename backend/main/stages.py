"""
Фиксированный список этапов планирования эксперимента.
В БД хранится индекс (0..19), для отображения и API — значение этапа (1, 2, 3, 4, 4.1, 4.2, 5, …, 18).
"""

STAGES = [1, 2, 3, 4, 4.1, 4.2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18]

STAGE_INDEX_START = 0
STAGE_INDEX_COMPLETED = len(STAGES) - 1  # 18 → индекс 19


def stage_to_index(stage) -> int:
    """Этап (1, 4.1, 18, …) → индекс в STAGES (0..19). 0 и None → 0."""
    if stage is None:
        return 0
    s = float(stage) if isinstance(stage, (int, float)) else stage
    if s == 0:
        return 0
    try:
        return STAGES.index(s)
    except ValueError:
        return 0


def index_to_stage(index) -> int | float:
    """Индекс в STAGES → этап для отображения."""
    if index is None or index < 0 or index >= len(STAGES):
        return 0
    return STAGES[index]


def old_step_number_to_index(step_num: int) -> int:
    """Старая нумерация (0,1,…,18 без 4.1/4.2) → новый индекс. Для миграции и create_postgres_data."""
    if step_num == 0:
        return 0
    if 1 <= step_num <= 4:
        return step_num - 1
    return step_num + 1  # 5→6, …, 18→19
