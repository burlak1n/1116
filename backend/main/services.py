def is_model_appropriate(model: str, experiments_amt: int, degrees_of_freedom: int) -> bool:
    """Check whether user's given model is good or not."""
    true_summands_amt = experiments_amt - degrees_of_freedom
    components = split_model(model)
    if len(components) != true_summands_amt:
        return False

    if len(components) != len(set(components)):
        return False

    true_components = {"a0", "a1x1", "a2x2", "a3x3", "a12x1x2", "a13x1x3", "a23x2x3", "a123x1x2x3"}  # TODO: generate set?
    for component in components:
        if component not in true_components:
            return False

    return True


def get_specified_model(coefficients: dict[str, str], selected_model: str) -> list[str]:
    """Get components with specified coefficients of selected model."""
    components = split_model(selected_model)
    true_components = []
    for component in components:
        const, var = split_component(component)
        true_components.append(str(coefficients.get(const)) + var)

    return true_components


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


def make_experiments_results_matrix(
        initial_experiment_results: dict[str, list],
        model_matrix: dict[str, list],
        prefix: str
) -> dict[str, list]:
    # TODO: generate this
    result_matrix = {
        prefix + "y1": [12.9, 90.4, 94.9, 70, 62.5, 92.6, 20.2, 81.2],
        prefix + "y2": [13.9, 91.4, 95.9, 71, 61.5, 91.6, 19.2, 80.2],
        prefix + "y3": [14.9, 89.4, 94.9, 72, 62.5, 90.6, 20.2, 82.2],
        prefix + "y4": [12.9, 91.4, 92.9, 70, 62.5, 90.6, 22.2, 79.2],
        prefix + "y5": [None for _ in range(8)],
        prefix + "y6": [None for _ in range(8)],
        prefix + "y7": [None for _ in range(8)],
        prefix + "y8": [None for _ in range(8)],
    }
    return result_matrix


def make_calculations(N, m, matrix):
    s2_vals = []
    avg_vals = []
    y_vals: list[list[float]] = []
    result = []
    for i in range(N):
        vals = [el for el in matrix[i] if el is not None]
        avg = sum(vals) / m
        s2 = (1 / (m - 1)) * (sum((val - avg) ** 2 for val in vals))
        s2_vals.append(s2)
        s = s2 ** 0.5
        u_min = abs(avg - min(vals)) / s
        u_max = abs(avg - max(vals)) / s
        result.append([avg, round(s2, 3), round(s, 3), round(u_min, 3), round(u_max, 3)])
        avg_vals.append(avg)
        y_vals.append(vals)

    fisher = max(s2_vals) / min(s2_vals)

    x_r_vals: list[list[int]] = [  # TODO: get from stage4
        [1, 1, 1, 1, 1, 1, 1, 1],  # x0_r
        [-1, -1, -1, -1, 1, 1, 1, 1],  # x1_r
        [-1, -1, 1, 1, -1, -1, 1, 1],  # x2_r
        [-1, 1, -1, 1, -1, 1, -1, 1],  # x3_r
        [1, 1, -1, -1, -1, -1, 1, 1],  # x1x2_r
    ]

    a_r_vals = []
    for r in range(len(x_r_vals)):
        a_r_vals.append(sum(x_r * avg for x_r, avg in zip(x_r_vals[r], avg_vals)) / N)

    s2_y = sum(s2_vals) / N
    s2_a = s2_y / (m * N)
    tp_vals = [abs(a_r) / s2_a ** 0.5 for a_r in a_r_vals]

    y_triangle_vals = []
    for i in range(len(x_r_vals[0])):
        y_triangle = (
                a_r_vals[0] +
                a_r_vals[1] * x_r_vals[1][i] +
                a_r_vals[2] * x_r_vals[2][i] +
                a_r_vals[3] * x_r_vals[3][i] +
                a_r_vals[4] * x_r_vals[4][i]
        )
        y_triangle_vals.append(y_triangle)
    # print("y^:", *[round(y_triangle, 3) for y_triangle in y_triangle_vals])

    s2_ad = sum((y_triangle - avg) ** 2 for y_triangle, avg in zip(y_triangle_vals, avg_vals)) / (
                N - 5)  # 5 - кол-во значимых коэф
    # print("S2_ад:", round(s2_ad, 3))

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


def dict_to_lists(dct, rows_amt):
    lists_matrix = [[] for _ in range(rows_amt)]
    for key, lst in dct.items():
        for i, val in enumerate(lst):
            lists_matrix[i].append(val)

    return lists_matrix


def get_grubbs_matrix():
    matrix = {
        0.1: [1.148, 1.425, 1.602, 1.729, 1.828, 1.909, 1.977, 2.036],
        0.05: [1.153, 1.463, 1.672, 1.822, 1.938, 2.032, 2.11, 2.176],
        0.025: [1.155, 1.481, 1.715, 1.887, 2.02, 2.126, 1.215, 2.29],
        0.01: [1.155, 1.492, 1.749, 1.944, 2.097, 2.221, 2.323, 2.41],
        0.001: [1.155, 1.499, 1.78, 2.011, 2.201, 2.358, 2.492, 2.606],
    }
    return matrix


def get_grubbs_criterion(m, alpha):
    table = get_grubbs_matrix()
    if alpha in table and m-3 < len(table[alpha]):
        return table[alpha][int(m-3)]


def get_fisher(row, col, alpha):
    table = None
    if alpha == 0.05:
        table = {
            (3, 3): 9.28,
            (3, 24): 8.64,
        }
    elif alpha == 0.1:
        table = {
            (0, 0): 0,
        }
    return table.get((row, col))


def get_student(m, N, alpha):
    f_sy2 = (m - 1) * N
    table = {
        (24, 0.05): 2.0639,
    }
    return table.get((f_sy2, alpha))
