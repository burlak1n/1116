import itertools
from typing import Any


def get_base_context(request, stage: int | float) -> dict[str, Any]:
    last_completed_step = request.session.get("last_completed_step", 0)
    current_step = None
    steps = get_steps()
    for idx, step in enumerate(steps):
        if step["number"] == last_completed_step and idx < len(steps) - 1:
            current_step = steps[idx + 1]["number"]

    base_context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "last_completed_step": last_completed_step,
        "steps": steps,
        "current_step": current_step,
        "opened_step": stage,
    }
    return base_context


def is_model_appropriate(model: str, experiments_amt: int, degrees_of_freedom: int) -> bool:
    """Check whether user's given model is good or not."""
    true_summands_amt = experiments_amt - degrees_of_freedom
    given_components = set(split_model(model))

    if len(given_components) != true_summands_amt:
        return False

    # true_summands_amt = 5
    required_components = ["a0", "a1x1", "a2x2", "a3x3"]
    optional_components = ["a12x1x2", "a13x1x3", "a23x2x3", "a123x1x2x3"]
    if true_summands_amt == 6:
        required_components.append("a4x4")
        optional_components.extend(
            [
                "a14x1x4",
                "a24x2x4",
                "a34x3x4",
                "a124x1x2x4",
                "a134x1x3x4",
                "a234x2x3x4",
                "a1234x1x2x3x4",
            ]
        )

    for req_component in required_components:
        if req_component not in given_components:
            return False

    optional_components_count = sum(1 for component in optional_components if component in given_components)
    if optional_components_count != 1:
        return False

    return True


def get_selected_model(optional_component: str, factors_num: int) -> str:
    base = "a0 + a1x1 + a2x2 + a3x3 "
    if factors_num == 4:
        base += "+ a4x4 "
    nums = "".join(c for c in optional_component if c.isdigit())
    return base + "+ a" + nums + optional_component


def get_specified_model(coefficients: dict[str, str], selected_model: str) -> list[str]:
    """Get components with specified coefficients of selected model."""
    components = split_model(selected_model)
    true_components = []
    for component in components:
        const, var = split_component(component)
        true_components.append(str(coefficients.get(const)) + var)

    return true_components


def get_specified_model_with_initial_factors(variant: int, optional_component: str) -> str:
    if variant == 1:
        base = "65.556-1.869(X1-0.5)/0.5+1.081(X2-6)/1+17.806(X3-10)/2"
        if optional_component == "x1x2":
            return base + "-14.194(X1-0.5)/0.5(X2-6)/1"
        if optional_component == "x1x3":
            return base + "+4.531(X1-0.5)/0.5(X3-10)/2"
        if optional_component == "x2x3":
            return base + "-8.719(X2-6)/1(X3-10)/2"
        if optional_component == "x1x2x3":
            return base + "+16.506(X1-0.5)/0.5(X2-6)/1(X3-10)/2"


def split_component(component: str) -> tuple[str, str]:
    """Split components like 'a1x1x2' into ('a1', 'x1x2')."""
    component = component.replace(" ", "")
    for idx, c in enumerate(component):
        if c == "x":
            return component[:idx], component[idx:]
    return component, ""


def split_model(model: str) -> list[str]:
    """Split model string into list of components."""
    model = model.replace(" ", "")
    components = []
    prev_idx = 0
    for idx, el in enumerate(model):
        if el == "+" or el == "-":
            components.append(model[prev_idx:idx].strip("+"))
            prev_idx = idx
    components.append(model[prev_idx:].strip("+"))
    return components


def get_planning_matrix_col(column: str, factors_num: int) -> list[int | None]:
    values = [-1, 1]
    combinations = list(itertools.product(values, repeat=factors_num))

    if column == "x0":
        return [1 for _ in range(2**factors_num)]

    if len(column) == 2:
        idx = int(column[-1]) - 1
        return [comb[idx] for comb in combinations]

    return [None for _ in range(2**factors_num)]


def make_initial_results_matrix() -> dict[str, list]:  # TODO: generate this
    matrix = {
        "x1": [0, 1, 1, 0, 1, 0, 0, 1],
        "x2": [5, 5, 7, 7, 7, 7, 5, 5],
        "x3": [12, 12, 12, 12, 8, 8, 8, 8],
        "y1": [90.4, 92.6, 81.2, 70, 20.2, 94.9, 12.9, 62.5],
        "y2": [91.4, 91.6, 80.2, 71, 19.2, 95.9, 13.9, 61.5],
        "y3": [89.4, 90.6, 82.2, 72, 20.2, 94.9, 14.9, 62.5],
        "y4": [91.4, 90.6, 79.2, 70, 22.2, 92.9, 12.9, 62.5],
        # "y5": [91.4, 92.6, 80.2, 72, 20.2, 93.9, 13.9, 62.5],
        # "y6": [91.4, 93.6, 81.2, 71, 20.2, 94.9, 12.9, 60.5],
        # "y7": [91.4, 91.6, 81.2, 69, 21.2, 92.9, 14.9, 62.5],
        # "y8": [92.4, 90.6, 83.2, 70, 18.2, 95.9, 13.9, 63.5],
    }
    return matrix


def make_experiments_results_matrix(
    initial_experiment_results: dict[str, list],
    model_matrix: dict[str, list],
    prefix: str,
) -> dict[str, list]:
    # TODO: generate this
    result_matrix = {
        prefix + "y1": [12.9, 90.4, 94.9, 70, 62.5, 92.6, 20.2, 81.2],
        prefix + "y2": [13.9, 91.4, 95.9, 71, 61.5, 91.6, 19.2, 80.2],
        prefix + "y3": [14.9, 89.4, 94.9, 72, 62.5, 90.6, 20.2, 82.2],
        prefix + "y4": [12.9, 91.4, 92.9, 70, 62.5, 90.6, 22.2, 79.2],
        # prefix + "y5": [None for _ in range(8)],
        # prefix + "y6": [None for _ in range(8)],
        # prefix + "y7": [None for _ in range(8)],
        # prefix + "y8": [None for _ in range(8)],
    }
    return result_matrix


def get_planning_matrix_dct(
    planning_matrix_columns: list[str],
    optional_component: str,
    factors_num: int,
) -> dict[str, list[int]]:

    matrix_dct = {}
    for col in planning_matrix_columns:
        next_col = get_planning_matrix_col(
            column=col,
            factors_num=factors_num,
        )
        if any(next_col):
            matrix_dct[col] = next_col

    step = 2
    x_cols_to_multiply = [optional_component[i : i + step] for i in range(0, len(optional_component), step)]
    product_col = matrix_dct[x_cols_to_multiply[0]]
    for x_value in x_cols_to_multiply[1:]:
        product_col = [a * b for a, b in zip(product_col, matrix_dct[x_value])]
    matrix_dct[optional_component] = product_col

    return matrix_dct


def make_calculations(
    m: float,
    matrix: list[list[float | None]],
    factors_num: int,
    planning_matrix_dct: dict[str, [int | None]],
) -> dict[str, Any]:
    N = 2**factors_num
    s2_vals = []
    avg_vals = []
    y_vals: list[list[float]] = []
    result = []
    for i in range(N):
        vals = [el for el in matrix[i] if el is not None]
        avg = sum(vals) / m
        s2 = (1 / (m - 1)) * (sum((val - avg) ** 2 for val in vals))
        s2_vals.append(s2)
        s = s2**0.5
        u_min = abs(avg - min(vals)) / s
        u_max = abs(avg - max(vals)) / s
        result.append([avg, round(s2, 3), round(s, 3), round(u_min, 3), round(u_max, 3)])
        avg_vals.append(avg)
        y_vals.append(vals)

    fisher = max(s2_vals) / min(s2_vals)

    s2_y = sum(s2_vals) / N
    s2_a = s2_y / (m * N)

    x_r_vals = []
    for col, values in planning_matrix_dct.items():
        if None not in values:
            x_r_vals.append(values)

    a_r_vals = []
    for r in range(len(x_r_vals)):
        a_r_vals.append(sum(x_r * avg for x_r, avg in zip(x_r_vals[r], avg_vals)) / N)

    tp_vals = [abs(a_r) / s2_a**0.5 for a_r in a_r_vals]

    y_triangle_vals = []
    for i in range(len(x_r_vals[0])):
        y_triangle = (
            a_r_vals[0]
            + a_r_vals[1] * x_r_vals[1][i]
            + a_r_vals[2] * x_r_vals[2][i]
            + a_r_vals[3] * x_r_vals[3][i]
            + a_r_vals[4] * x_r_vals[4][i]
        )
        y_triangle_vals.append(y_triangle)

    s2_ad = sum((y_triangle - avg) ** 2 for y_triangle, avg in zip(y_triangle_vals, avg_vals)) / (
        N - 5
    )  # 5 - кол-во значимых коэф

    f_criterion = s2_ad / s2_y

    response = {
        "calculated_lists_matrix": result,
        "fisher": round(fisher, 3),
        "model_coefficients": [round(a_r, 3) for a_r in a_r_vals],
        "s2_y": round(s2_y, 3),
        "s2_a": round(s2_a, 3),
        "t_criterion": [round(tp, 3) for tp in tp_vals],
        "y_triangle": [round(y_triangle, 3) for y_triangle in y_triangle_vals],
        "s2_ad": round(s2_ad, 3),
        "f_calc": round(f_criterion, 3),
    }

    return response


def lists_to_dict(lists: list[list], columns: list[str]) -> dict[str, list]:
    result = {column: [] for column in columns}

    for row in lists:
        for col, value in zip(columns, row):
            result[col].append(value)

    return result


def dict_to_lists(dct: dict[str, list[float | None]], rows_amt: int) -> list[list[float | None]]:
    lists_matrix = [[] for _ in range(rows_amt)]
    for key, lst in dct.items():
        for i, val in enumerate(lst):
            lists_matrix[i].append(val)

    return lists_matrix


def get_grubbs_matrix() -> dict[float, list[float]]:
    matrix = {
        0.1: [1.148, 1.425, 1.602, 1.729, 1.828, 1.909, 1.977, 2.036],
        0.05: [1.153, 1.463, 1.672, 1.822, 1.938, 2.032, 2.11, 2.176],
        0.025: [1.155, 1.481, 1.715, 1.887, 2.02, 2.126, 1.215, 2.29],
        0.01: [1.155, 1.492, 1.749, 1.944, 2.097, 2.221, 2.323, 2.41],
        0.001: [1.155, 1.499, 1.78, 2.011, 2.201, 2.358, 2.492, 2.606],
    }
    return matrix


def get_grubbs_criterion(m: float, alpha: float) -> float:
    table = get_grubbs_matrix()
    if alpha in table and m - 3 < len(table[alpha]):
        return table[alpha][int(m - 3)]


def get_fisher_matrix(alpha: float) -> dict[str, list[float]]:
    matrix = {}
    if alpha == 0.05:
        matrix.update({})
    if alpha == 0.1:
        matrix.update({})
    return matrix


def get_fisher(row: int, col: int, alpha: float) -> float | None:
    table = None
    if alpha == 0.05:
        table = {
            (3, 3): 9.28,
            (3, 24): 8.64,
        }
    elif alpha == 0.1:
        table = {
            (0, 0): 0.0,
        }
    return table.get((row, col))


def get_student(m: float, N: int, alpha: float) -> float | None:
    f_sy2 = (int(m) - 1) * N
    table = {
        (24, 0.05): 2.0639,
    }
    return table.get((f_sy2, alpha))


def partly_int_format(values: list[float]) -> list[float | int]:
    return [int(el) if int(el) == el else el for el in values]


def get_steps() -> list[dict[str, Any]]:
    steps = [{"number": i, "url": f"experiment_planning_{i}"} for i in range(1, 18)]
    steps[3] = {"number": 4.1, "url": f"experiment_planning_4_1"}
    steps.insert(4, {"number": 4.2, "url": f"experiment_planning_4_2"})
    return steps


def is_almost_equal(given_value: float, true_value: float, precision: float) -> bool:
    if abs(true_value - given_value) < precision + 1e-9:
        return True
    return False
