def is_model_appropriate(model: str, experiments_amt: int, degrees_of_freedom: int) -> bool:
    """Check whether user's given model is good or not."""
    true_summands_amt = experiments_amt - degrees_of_freedom
    components = [m.strip() for m in model.split("+")]
    if len(components) != true_summands_amt:
        return False

    if len(components) != len(set(components)):
        return False

    true_components = {"a0", "a1x1", "a2x2", "a3x3", "a12x1x2", "a13x1x3", "a23x2x3", "a123x1x2x3"}  # TODO: generate set?
    for component in components:
        if component not in true_components:
            return False

    return True


def make_initial_results_matrix() -> dict[str, list]:  # TODO: generate this
    matrix = {
        "x1": [0, 1, 1, 0, 1, 0, 0, 1],
        "x2": [5, 5, 7, 7, 7, 7, 5, 5, ],
        "x3": [12, 12, 12, 12, 8, 8, 8, 8],
        "y1": [90.4, 92.6, 81.2, 70, 20.2, 94.9, 12.9, 62.5],
        "y2": [91.4, 91.6, 80.2, 71, 19.2, 95.9, 13.9, 61.5],
        "y3": [89.4, 90.6, 82.2, 72, 20.2, 94.9, 14.9, 62.5],
        "y4": [91.4, 90.6, 79.2, 70, 22.2, 92.9, 12.9, 62.5],
        "y5": [91.4, 92.6, 80.2, 72, 20.2, 93.9, 13.9, 62.5],
        "y6": [91.4, 93.6, 81.2, 71, 20.2, 94.9, 12.9, 60.5],
        "y7": [91.4, 91.6, 81.2, 69, 21.2, 92.9, 14.9, 62.5],
        "y8": [92.4, 90.6, 83.2, 70, 18.2, 95.9, 13.9, 63.5]
    }
    return matrix


def make_experiments_results_matrix(initial_experiment_results: dict[str, list], model_matrix: dict[str, list]) -> dict[str, list]:
    # TODO: generate this
    result_matrix = {
        "y1": [12.9, 90.4, 94.9, 70, 62.5, 92.6, 20.2, 81.2],
        "y2": [13.9, 91.4, 95.9, 74, 61.5, 91.6, 19.2, 80.2],
        "y3": [14.9, 89.4, 94.9, 74, 62.5, 90.6, 20.2, 82.2],
        "y4": [12.9, 91.4, 92.9, 70, 62.5, 90.6, 22.2, 79.2],
        "y5": [None for _ in range(8)],
        "y6": [None for _ in range(8)],
        "y7": [None for _ in range(8)],
        "y8": [None for _ in range(8)],
    }
    return result_matrix
