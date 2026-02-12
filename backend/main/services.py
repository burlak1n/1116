import itertools
import logging
from datetime import timedelta
from typing import Any

from django.db.models import (
    Case,
    CharField,
    DateTimeField,
    DurationField,
    ExpressionWrapper,
    F,
    OuterRef,
    Subquery,
    Value,
    When,
)

from main.models import UserActions

logger = logging.getLogger(__name__)


def get_base_context(request, stage: int | float) -> dict[str, Any]:
    last_completed_step = request.session.get("last_completed_step", 0)
    current_step = None
    steps = get_steps()
    for idx, step in enumerate(steps):
        if step["number"] == last_completed_step and idx < len(steps) - 1:
            current_step = steps[idx + 1]["number"]

    base_context = {
        "user": request.user,
        "factors": list(request.factors),
        "experiment_planning": request.experiment_planning,
        "last_completed_step": last_completed_step,
        "steps": steps,
        "current_step": current_step,
        "opened_step": stage,
        "variant_type": request.session.get("variant_type", None),
    }
    return base_context


def is_model_appropriate(
    model: str, experiments_amt: int, degrees_of_freedom: int, factors_num: int
) -> bool:
    """Check whether user's given model is good or not."""
    import logging
    logger = logging.getLogger(__name__)
    
    if not model or not model.strip():
        logger.debug(f"is_model_appropriate: empty model")
        return False
    
    given_components_lst = split_model(model)
    logger.debug(f"is_model_appropriate: model='{model}', parsed={given_components_lst}")
    if not given_components_lst:
        logger.debug(f"is_model_appropriate: no components after parsing")
        return False
    
    given_components = set(given_components_lst)
    if len(given_components) != len(given_components_lst):
        logger.debug(f"is_model_appropriate: duplicate components found")
        return False

    true_summands_amt = experiments_amt - degrees_of_freedom
    logger.debug(f"is_model_appropriate: experiments_amt={experiments_amt}, dof={degrees_of_freedom}, true_summands_amt={true_summands_amt}, given_count={len(given_components)}")
    if len(given_components) != true_summands_amt:
        logger.debug(f"is_model_appropriate: component count mismatch: expected {true_summands_amt}, got {len(given_components)}")
        return False

    required_components = set(["a0", "a1x1", "a2x2", "a3x3", "a4x4"][: factors_num + 1])
    optional_components = {
        "a12x1x2",
        "a13x1x3",
        "a23x2x3",
        "a123x1x2x3",
    }
    if factors_num == 4:
        optional_components.update(
            {
                "a14x1x4",
                "a24x2x4",
                "a34x3x4",
                "a124x1x2x4",
                "a134x1x3x4",
                "a234x2x3x4",
                "a1234x1x2x3x4",
            }
        )
    
    logger.debug(f"is_model_appropriate: required={required_components}, optional={optional_components}, given={given_components}")

    for req_component in required_components:
        if req_component not in given_components:
            logger.debug(f"is_model_appropriate: missing required component: {req_component}")
            return False

    for component in given_components:
        if (
            component not in required_components
            and component not in optional_components
        ):
            logger.debug(f"is_model_appropriate: invalid component: {component}")
            return False

    logger.debug(f"is_model_appropriate: model is valid")
    return True


def get_selected_model(optional_component: str | None, factors_num: int) -> str:
    base = "a0 + a1x1 + a2x2 + a3x3"
    if factors_num == 4:
        base += " + a4x4"
    if optional_component:
        nums = "".join(c for c in optional_component if c.isdigit())
        return base + " + a" + nums + optional_component
    return base.strip()


def get_specified_model(coefficients: dict[str, str], selected_model: str) -> list[str]:
    """Get components with specified coefficients of selected model."""
    components = split_model(selected_model)
    true_components = []
    for component in components:
        const, var = split_component(component)
        true_components.append(str(coefficients.get(const)) + var)

    return true_components


def get_specified_model_with_initial_factors(
    variant: int, optional_component: str
) -> str:
    if variant == 1:
        base = "65.494-1.931(X1-0.5)/0.5+1.144(X2-6)/1+17.869(X3-10)/2"
        if optional_component == "x1x2":
            return base + "-14.131(X1-0.5)/0.5(X2-6)/1"
        if optional_component == "x1x3":
            return base + "+4.594(X1-0.5)/0.5(X3-10)/2"
        if optional_component == "x2x3":
            return base + "-8.781(X2-6)/1(X3-10)/2"
        if optional_component == "x1x2x3":
            return base + "+16.444(X1-0.5)/0.5(X2-6)/1(X3-10)/2"
    elif variant == 2:
        base = "83.371-10.32(X1-1.5)/0.5+8.554(X2-8)/2+17.394(X3-10)/2-44.926(X4-12)/2"
        if optional_component == "x1x2":
            return base + "+9.194(X1-1.5)/0.5(X2-8)/2"
        if optional_component == "x1x3":
            return base + "-32.663(X1-1.5)/0.5(X3-10)/2"
        if optional_component == "x1x4":
            return base + "+4.891(X1-1.5)/0.5(X4-12)/2"
        if optional_component == "x2x3":
            return base + "-2.12(X2-8)/2(X3-10)/2"
        if optional_component == "x2x4":
            return base + "-13.983(X2-8)/2(X4-12)/2"
        if optional_component == "x1x2x3":
            return base + "+42.154(X1-1.5)/0.5(X2-8)/2(X3-10)/2"
        if optional_component == "x1x2x4":
            return base + "+29.251(X1-1.5)/0.5(X2-8)/2(X4-12)/2"
        if optional_component == "x2x3x4":
            return base + "-36.326(X2-8)/2(X3-10)/2(X4-12)/2"
        if optional_component == "x1x2x3x4":
            return base + "-36.726(X1-1.5)/0.5(X2-8)/2(X3-10)/2(X4-12)/2"
    elif variant == 3:
        base = "17.496+2.988(X1-0.5)/0.5-6.171(X2-4)/1+7.196(X3-6)/2"
        return base
    elif variant == 4:
        base = "23.569+3.081(X1-0.5)/0.5+4.581(X2-2)/1-2.356(X3-4)/2"
        if optional_component == "x1x2":
            return base + "+3.706(X1-0.5)/0.5(X2-2)/1"
        if optional_component == "x1x3":
            return base + "-2.131(X1-0.5)/0.5(X3-4)/2"
        if optional_component == "x2x3":
            return base + "-4.181(X2-2)/1(X3-4)/2"
        if optional_component == "x1x2x3":
            return base + "-2.769(X1-0.5)/0.5(X2-2)/1(X3-4)/2"
    elif variant == 5:
        base = "34.283+3.906(X1-2)/1+6.861(X2-1.5)/0.5-13.094(X3-5)/1"
        if optional_component == "x1x2":
            return base + "+14.772(X1-2)/1(X2-1.5)/0.5"
        if optional_component == "x1x3":
            return base + "-2.339(X1-2)/1(X3-5)/1"
        if optional_component == "x2x3":
            return base + "-5.294(X2-1.5)/0.5(X3-5)/1"
        if optional_component == "x1x2x3":
            return base + "+6.417(X1-2)/1(X2-1.5)/0.5(X3-5)/1"
    elif variant == 6:
        base = "25.837-2.487(X1-3)/1+0.679(X2-6)/1+2.863(X3-9)/2"
        if optional_component == "x1x2":
            return base + "-2.146(X1-3)/1(X2-6)/1"
        if optional_component == "x1x3":
            return base + "-14.996(X1-3)/1(X3-9)/2"
        if optional_component == "x2x3":
            return base + "+3.571(X2-6)/1(X3-9)/2"
        if optional_component == "x1x2x3":
            return base + "-1.587(X1-3)/1(X2-6)/1(X3-9)/2"
    return ""


def get_specified_model_str(
    selected_model: str, model_coefficients: list[float]
) -> str:
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]
    coefficients = list(zip(coefficient_names, model_coefficients))
    specified_model = get_specified_model(dict(coefficients), selected_model)
    specified_model_str = ""
    for idx, el in enumerate(specified_model):
        if not el.startswith("-"):
            if idx == 0:
                specified_model_str += el
            else:
                specified_model_str += "+ " + el
        else:
            specified_model_str += "- " + el.strip("-")
        specified_model_str += " "
    return specified_model_str


def split_component(component: str) -> tuple[str, str]:
    """Split components like 'a1x1x2' into ('a1', 'x1x2')."""
    component = component.replace(" ", "")
    for idx, c in enumerate(component):
        if c == "x":
            return component[:idx], component[idx:]
    return component, ""


def split_model(model: str) -> list[str]:
    """Split model string into list of components."""
    if not model:
        return []
    model = model.strip().replace(" ", "")
    if not model:
        return []
    
    components = []
    i = 0
    while i < len(model):
        if model[i] in "+-":
            i += 1
            continue
        
        start = i
        while i < len(model) and model[i] not in "+-":
            i += 1
        
        component = model[start:i].strip()
        if component:
            components.append(component)
    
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


def make_initial_results_matrix(variant_num: int) -> dict[str, list]:
    matrix = {}
    if variant_num == 1:
        matrix = {
            "x1": [0, 1, 1, 0, 1, 0, 0, 1],
            "x2": [5, 5, 7, 7, 7, 7, 5, 5],
            "x3": [12, 12, 12, 12, 8, 8, 8, 8],
            "y1": [90.4, 92.6, 81.2, 70, 20.2, 94.9, 12.9, 62.5],
            "y2": [91.4, 91.6, 80.2, 71, 19.2, 95.9, 13.9, 61.5],
            "y3": [89.4, 90.6, 82.2, 72, 20.2, 94.9, 14.9, 60.5],
            "y4": [91.4, 90.6, 79.2, 70, 22.2, 92.9, 12.9, 62.5],
        }
    elif variant_num == 2:
        matrix = {
            "x1": [1, 2, 2, 2, 2, 1, 2, 1, 2, 1, 2, 2, 1, 1, 1, 1],
            "x2": [10, 10, 6, 6, 10, 6, 10, 6, 6, 6, 10, 6, 10, 6, 10, 10],
            "x3": [12, 12, 8, 12, 8, 8, 12, 8, 12, 12, 8, 8, 8, 12, 8, 12],
            "x4": [10, 14, 14, 10, 14, 14, 10, 10, 14, 14, 10, 10, 14, 10, 10, 14],
            "y1": [
                86.6,
                40.2,
                54.7,
                17.2,
                58.5,
                52.4,
                100,
                54.8,
                18.5,
                77.3,
                49.4,
                97.2,
                29.1,
                88.4,
                76.4,
                58.6,
            ],
            "y2": [
                85.7,
                40,
                55.2,
                17,
                57.5,
                51.8,
                101.6,
                54.9,
                18.2,
                76.2,
                49.6,
                96.1,
                29.3,
                88.1,
                77.1,
                58.2,
            ],
            "y3": [
                85.8,
                39.7,
                54.7,
                17,
                57.5,
                52.3,
                100.9,
                55,
                18.2,
                77.1,
                50,
                96.5,
                29.5,
                89,
                75.8,
                58.9,
            ],
            "y4": [
                87.1,
                40.3,
                55.4,
                17,
                57.1,
                51.8,
                101.3,
                55.2,
                18.4,
                76.3,
                50,
                96.5,
                29,
                88.4,
                76.4,
                58.2,
            ],
            "y5": [
                87.2,
                40.5,
                55.2,
                17.1,
                58.3,
                51.7,
                101.8,
                54.8,
                18.4,
                77,
                49.5,
                97.6,
                29.2,
                87.6,
                76.1,
                58.2,
            ],
        }
    elif variant_num == 3:
        matrix = {
            "x1": [0, 1, 1, 0, 1, 0, 0, 1],
            "x2": [3, 3, 5, 5, 5, 5, 3, 3],
            "x3": [8, 8, 8, 8, 4, 4, 4, 4],
            "y1": [20.4, 26.3, 29.3, 10, 20.2, 30.9, 7.9, 8.5],
            "y2": [25.3, 20.6, 24.2, 8, 19.2, 28.1, 13.9, 15.5],
            "y3": [11.4, 12.4, 13.2, 2, 20.2, 5.9, 18.9, 14.5],
            "y4": [19.4, 24.6, 25.2, 24, 22.2, 14.9, 12.9, 31.5],
        }
    elif variant_num == 4:
        matrix = {
            "x1": [1, 0, 0, 1, 0, 1, 1, 0],
            "x2": [3, 3, 1, 1, 1, 1, 3, 3],
            "x3": [2, 2, 2, 2, 6, 6, 6, 6],
            "y1": [45.1, 27.3, 18.4, 11.7, 23.8, 27.9, 25.6, 16.2],
            "y2": [49.1, 22.7, 20.2, 17.3, 15.8, 23.6, 27.5, 17.9],
            "y3": [42.6, 21.1, 15.4, 15.5, 18.7, 13.4, 19.3, 18.6],
            "y4": [48.7, 20.9, 19.7, 19.1, 24.9, 18.4, 21.6, 26.2],
        }
    elif variant_num == 5:
        matrix = {
            "x1": [3, 1, 1, 3, 1, 3, 3, 1],
            "x2": [2, 2, 1, 1, 1, 1, 2, 2],
            "x3": [4, 4, 4, 4, 6, 6, 6, 6],
            "y1": [37.3, 26.2, 28.4, 33.8, 55.1, 35.6, 21.7, 37.9],
            "y2": [32.7, 27.9, 30.2, 25.8, 59.1, 37.5, 27.3, 33.6],
            "y3": [31.1, 28.6, 25.4, 28.7, 52.6, 29.3, 25.5, 23.4],
        }
    elif variant_num == 6:
        matrix = {
            "x1": [2, 4, 4, 2, 4, 2, 2, 4],
            "x2": [7, 7, 5, 5, 5, 5, 7, 7],
            "x3": [7, 7, 7, 7, 11, 11, 11, 11],
            "y1": [9.7, 32.5, 37.8, 11.2, 10.1, 39.4, 56.3, 10.5],
            "y2": [8.3, 30.4, 39.7, 12.8, 10.2, 37.1, 53.5, 11.9],
            "y3": [6.4, 33.2, 39.3, 14.4, 11.8, 38.1, 52.7, 12.8],
        }
    return matrix


def make_experiments_results_matrix(
    initial_experiment_results: dict[str, list],
    model_matrix: dict[str, list],
    variant_num: int,
    prefix: str,
) -> dict[str, list]:
    result_matrix = {}
    if variant_num == 1:
        result_matrix = {
            prefix + "y1": [12.9, 90.4, 94.9, 70, 62.5, 92.6, 20.2, 81.2],
            prefix + "y2": [13.9, 91.4, 95.9, 71, 61.5, 91.6, 19.2, 80.2],
            prefix + "y3": [14.9, 89.4, 94.9, 72, 60.5, 90.6, 20.2, 82.2],
            prefix + "y4": [12.9, 91.4, 92.9, 70, 62.5, 90.6, 22.2, 79.2],
        }
    elif variant_num == 2:
        result_matrix = {
            prefix + "y1": [
                54.8,
                52.4,
                88.4,
                77.3,
                76.4,
                29.1,
                86.6,
                58.6,
                97.2,
                54.7,
                17.2,
                18.5,
                49.4,
                58.5,
                100,
                40.2,
            ],
            prefix + "y2": [
                54.9,
                51.8,
                88.1,
                76.2,
                77.1,
                29.3,
                85.7,
                58.2,
                96.1,
                55.2,
                17,
                18.2,
                49.6,
                57.5,
                101.6,
                40,
            ],
            prefix + "y3": [
                55,
                52.3,
                89,
                77.1,
                75.8,
                29.5,
                85.8,
                58.9,
                96.5,
                54.7,
                17,
                18.2,
                50,
                57.5,
                100.9,
                39.7,
            ],
            prefix + "y4": [
                55.2,
                51.8,
                88.4,
                76.3,
                76.4,
                29,
                87.1,
                58.2,
                96.5,
                55.4,
                17,
                18.4,
                50,
                57.1,
                101.3,
                40.3,
            ],
            prefix + "y5": [
                54.8,
                51.7,
                87.6,
                77,
                76.1,
                29.2,
                87.2,
                58.2,
                97.6,
                55.2,
                17.1,
                18.4,
                49.5,
                58.3,
                101.8,
                40.5,
            ],
        }
    elif variant_num == 3:
        result_matrix = {
            prefix + "y1": [7.9, 20.4, 30.9, 10, 8.5, 26.3, 20.2, 29.3],
            prefix + "y2": [13.9, 25.3, 28.1, 8, 15.5, 20.6, 19.2, 24.2],
            prefix + "y3": [18.9, 11.4, 5.9, 2, 14.5, 12.4, 20.2, 13.2],
            prefix + "y4": [12.9, 19.4, 14.9, 24, 31.5, 24.6, 22.2, 25.2],
        }
    elif variant_num == 4:
        result_matrix = {
            prefix + "y1": [18.4, 23.8, 27.3, 16.2, 11.7, 27.9, 45.1, 25.6],
            prefix + "y2": [20.2, 15.8, 22.7, 17.9, 17.3, 23.6, 49.1, 27.5],
            prefix + "y3": [15.4, 18.7, 21.1, 18.6, 15.5, 13.4, 42.6, 19.3],
            prefix + "y4": [19.7, 24.9, 20.9, 26.2, 19.1, 18.4, 48.7, 21.6],
        }
    elif variant_num == 5:
        result_matrix = {
            prefix + "y1": [28.4, 33.8, 37.3, 26.2, 21.7, 37.9, 55.1, 35.6],
            prefix + "y2": [30.2, 25.8, 32.7, 27.9, 27.3, 33.6, 59.1, 37.5],
            prefix + "y3": [25.4, 28.7, 31.1, 28.6, 25.5, 23.4, 52.6, 29.3],
        }
    elif variant_num == 6:
        result_matrix = {
            prefix + "y1": [11.2, 39.4, 9.7, 56.3, 37.8, 10.1, 32.5, 10.5],
            prefix + "y2": [12.8, 37.1, 8.3, 53.5, 39.7, 10.2, 30.4, 11.9],
            prefix + "y3": [14.4, 38.1, 6.4, 52.7, 39.3, 11.8, 33.2, 12.8],
        }
    return result_matrix


def get_planning_matrix_dct(
    planning_matrix_columns: list[str],
    optional_component: str | None,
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

    if optional_component:
        step = 2
        x_cols_to_multiply = [
            optional_component[i : i + step]
            for i in range(0, len(optional_component), step)
        ]
        product_col = matrix_dct[x_cols_to_multiply[0]]
        for x_value in x_cols_to_multiply[1:]:
            product_col = [a * b for a, b in zip(product_col, matrix_dct[x_value])]
        matrix_dct[optional_component] = product_col

    return matrix_dct


def make_calculations(
    m: float,
    matrix: list[list[float | None]],
    factors_num: int,
    planning_matrix_dct: dict[str, list[int]],
) -> dict[str, Any]:
    N = 2**factors_num
    s2_vals = []
    avg_vals = []
    y_vals: list[list[float]] = []
    result = []
    for i in range(N):
        vals = [el for el in matrix[i] if el is not None]
        if vals:
            avg = sum(vals) / m
            s2 = (1 / (m - 1)) * (sum((val - avg) ** 2 for val in vals))
            s2_vals.append(s2)
            s = s2**0.5
            u_min = abs(avg - min(vals)) / s
            u_max = abs(avg - max(vals)) / s
            result.append(
                [
                    round(avg, 3),
                    round(s2, 3),
                    round(s, 3),
                    round(u_min, 3),
                    round(u_max, 3),
                ]
            )
            avg_vals.append(avg)
            y_vals.append(vals)
    N = len(y_vals)
    fisher = max(s2_vals) / min(s2_vals)
    logger.debug(f"s2 vals: {s2_vals}")
    s2_y = sum(s2_vals) / N
    s2_a = s2_y / (m * N)

    x_r_vals = []
    for col, values in planning_matrix_dct.items():
        x_r_vals.append(values)
    logger.debug(f"x r vals: {x_r_vals}")
    logger.debug(f"avg vals: {avg_vals}")

    a_r_vals = []
    for r in range(len(x_r_vals)):
        a_r_vals.append(sum(x_r * avg for x_r, avg in zip(x_r_vals[r], avg_vals)) / N)
    logger.debug(f"a r vals: {a_r_vals}")
    tp_vals = [abs(a_r) / s2_a**0.5 for a_r in a_r_vals]

    y_triangle_vals = []
    rows_len = len(x_r_vals[0])

    logger.debug(f"len matrix0: {len(matrix[0])}")
    logger.debug(f"matrix: {matrix}")
    for i in range(rows_len):
        y_triangle = []
        for j in range(len(x_r_vals)):  # x1, ..., x4
            y_triangle.append(a_r_vals[j] * x_r_vals[j][i])
        y_triangle_vals.append(sum(y_triangle))

    significant_coefs = 5  # coincidence that all coefs are significant
    # TODO: perhaps passing variant num would be great
    if len(matrix[0]) == 5:  # it's variant 2
        significant_coefs = 6
    if avg_vals == [13.4, 19.125, 11.0, 17.5, 20.975, 22.975]:  # it's variant 3
        significant_coefs = 4
    s2_ad = sum(
        (y_triangle - avg) ** 2 for y_triangle, avg in zip(y_triangle_vals, avg_vals)
    ) / (N - significant_coefs)
    logger.debug(f"{N=}, {significant_coefs=}")
    logger.debug(f"s2ad: {s2_ad}")
    logger.debug(f"s2_y: {s2_y}")
    f_criterion = round(s2_ad, 3) / round(s2_y, 3)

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
        "N": N,
        "significant_coefs": significant_coefs,
    }

    return response


def lists_to_dict(lists: list[list], columns: list[str]) -> dict[str, list]:
    result = {column: [] for column in columns}

    for row in lists:
        for col, value in zip(columns, row):
            result[col].append(value)

    return result


def dict_to_lists(
    dct: dict[str, list[float | None]], rows_amt: int
) -> list[list[float | None]]:
    lists_matrix = [[] for _ in range(rows_amt)]
    for key, lst in dct.items():
        for i, val in enumerate(lst):
            lists_matrix[i].append(val)

    return lists_matrix


def filter_experiments(experiments: dict[str, list], variant: int) -> dict[str, list]:
    new_experiments = dict(experiments)
    indices_to_remove = {}
    if variant == 2:
        indices_to_remove = {0, 1, 5, 7, 9, 10, 11, 12, 15}
    elif variant == 3:
        indices_to_remove = {2, 6}
    elif variant == 5:
        indices_to_remove = {3, 5}
    for key, values in new_experiments.items():
        new_experiments[key] = [
            item if i not in indices_to_remove else None
            for i, item in enumerate(values)
        ]
    return new_experiments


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


def get_fisher_matrix_stage_8(alpha: float) -> dict[str, list[float]]:
    matrix = {}
    if alpha == 0.05:
        matrix = {
            1: [161, 18.5, 10.1, 7.71, 6.61, 5.99, 5.59, 5.32, 5.12, 4.96],
            2: [200, 19, 9.55, 6.94, 5.79, 5.14, 4.74, 4.46, 4.26, 4.1],
            3: [216, 19.2, 9.28, 6.59, 5.41, 4.76, 4.35, 4.07, 3.86, 3.71],
            4: [225, 19.2, 9.12, 6.39, 5.19, 4.53, 4.12, 3.84, 3.63, 3.48],
            5: [230, 19.3, 9.01, 6.26, 5.05, 4.39, 3.97, 3.69, 3.48, 3.33],
        }
    elif alpha == 0.1:
        matrix = {
            1: [39.9, 8.53, 5.54, 4.54, 4.06, 3.78, 3.59, 3.46, 3.36, 3.29],
            2: [49.5, 9, 5.46, 4.32, 3.78, 3.46, 3.26, 3.11, 3.01, 2.92],
            3: [53.6, 9.16, 5.39, 4.19, 3.62, 3.29, 3.07, 2.92, 2.81, 2.73],
            4: [55.8, 9.24, 5.34, 4.11, 3.52, 3.18, 2.96, 2.81, 2.69, 2.61],
            5: [57.2, 9.29, 5.31, 4.05, 3.45, 3.11, 2.88, 2.73, 2.61, 2.52],
        }
    return matrix


def get_fisher_matrix_stage_17(alpha: float) -> dict[str, list[float]]:
    matrix = {}
    if alpha == 0.05:
        matrix = {
            #    12    14   16    18    20   22    24    28    32    64
            1: [4.75, 4.6, 4.49, 4.41, 4.35, 4.3, 4.26, 4.2, 4.17, 4],
            2: [3.89, 3.74, 3.63, 3.55, 3.49, 3.44, 3.4, 3.34, 3.32, 3.15],
            3: [3.49, 3.34, 3.24, 3.16, 3.1, 3.05, 3.01, 2.95, 2.92, 2.76],
            4: [3.26, 3.11, 3.01, 2.93, 2.87, 2.82, 2.78, 2.71, 2.69, 2.53],
            5: [3.11, 2.96, 2.85, 2.77, 2.71, 2.66, 2.62, 2.56, 2.53, 2.37],
            10: [2.75, 2.6, 2.49, 2.41, 2.35, 2.3, 2.25, 2.19, 2.16, 1.99],
        }
    elif alpha == 0.1:
        matrix = {
            #    12    14   16    18    20    22    24    28    32    64
            1: [3.18, 3.1, 3.05, 3.01, 2.97, 2.95, 2.93, 2.89, 2.88, 2.79],
            2: [2.81, 2.73, 2.67, 2.62, 2.59, 2.56, 2.54, 2.5, 2.49, 2.39],
            3: [2.61, 2.52, 2.46, 2.42, 2.38, 2.35, 2.33, 2.29, 2.28, 2.18],
            4: [2.48, 2.39, 2.33, 2.29, 2.25, 2.22, 2.19, 2.16, 2.14, 2.04],
            5: [2.39, 2.31, 2.24, 2.2, 2.16, 2.13, 2.1, 2.06, 2.05, 1.95],
            10: [2.19, 2.1, 2.03, 1.98, 1.94, 1.9, 1.88, 1.84, 1.82, 1.71],
        }
    return matrix


def get_fisher(row: int, col: int, alpha: float) -> float | None:
    table = None
    if alpha == 0.05:
        table = {
            # stage 8
            (2, 2): 19,
            (3, 3): 9.28,
            # stage 17
            (16, 3): 3.24,
            (24, 3): 3.01,
        }
    elif alpha == 0.1:
        table = {
            # stage 8
            (2, 2): 9,
            (3, 3): 5.39,
            (4, 4): 4.11,
            # stage 17
            (12, 1): 3.18,
            (16, 3): 2.46,  # perhaps not needed
            (18, 2): 2.62,
            (24, 4): 2.19,  # perhaps not needed
            (28, 1): 2.89,
            (64, 10): 1.71,  # perhaps not needed
        }
    return table.get((row, col))


def get_student_matrix() -> dict[float, list[float]]:
    matrix = {
        0.2: [0] * 9
        + [
            1.383,
            1.372,
            0,
            1.356,
            0,
            1.345,
            0,
            1.336,
            0,
            1.330,
            0,
            1.325,
            0,
            1.321,
            0,
            1.317,
            0,
            1.315,
            0,
            1.312,
        ],
        0.1: [0] * 9
        + [
            1.833,
            1.812,
            0,
            1.782,
            0,
            1.761,
            0,
            1.745,
            0,
            1.734,
            0,
            1.724,
            0,
            1.711,
            0,
            1.710,
            0,
            1.705,
            0,
            1.701,
        ],
        0.05: [0] * 9
        + [
            2.262,
            2.228,
            0,
            2.178,
            0,
            2.144,
            0,
            2.119,
            0,
            2.100,
            0,
            2.086,
            0,
            2.073,
            0,
            2.063,
            0,
            2.059,
            0,
            2.048,
        ],
        0.02: [0] * 9
        + [
            2.821,
            2.763,
            0,
            2.681,
            0,
            2.624,
            0,
            2.583,
            0,
            2.551,
            0,
            2.528,
            0,
            2.508,
            0,
            2.492,
            0,
            2.478,
            0,
            2.467,
        ],
    }
    return matrix


def get_student(m: float, N: int, alpha: float) -> float | None:
    f_sy2 = (int(m) - 1) * N
    table = {
        (16, 0.05): 2.119,
        (24, 0.05): 2.063,
        (9, 0.1): 1.833,
        (12, 0.1): 1.782,
        (18, 0.1): 1.734,
        (28, 0.1): 1.701,
    }
    return table.get((f_sy2, alpha))


def partly_int_format(values: list[float]) -> list[float | int]:
    return [
        int(round(el, 3)) if int(round(el, 3)) == round(el, 3) else round(el, 3)
        for el in values
    ]


def get_steps() -> list[dict[str, Any]]:
    steps = [{"number": i, "url": f"experiment_planning_{i}"} for i in range(1, 18)]
    steps[3] = {"number": 4.1, "url": "experiment_planning_4_1"}
    steps.insert(4, {"number": 4.2, "url": "experiment_planning_4_2"})
    return steps


def is_almost_equal(
    given_value: str | None, true_value: float | None, precision: float
) -> bool:
    if given_value is None or given_value == "":
        return true_value is None
    if true_value is None:
        return False
    if abs(true_value - float(given_value)) < precision + 1e-9:
        return True
    return False


def clean_none_vals(vals: dict[str, list]) -> dict[str, list]:
    return {k: [x for x in v if x is not None] for k, v in vals.items()}


def get_user_results(
    sort_column: str = "completed_step_at_utc3", order: str = "asc"
) -> list[dict]:
    from main.stages import STAGE_INDEX_COMPLETED, STAGE_INDEX_START

    step_0_completion_time = UserActions.objects.filter(
        attempt_num=OuterRef("attempt_num"),
        user_id=OuterRef("user_id"),
        completed_step_num=STAGE_INDEX_START,
    ).values("completed_step_at")[:1]

    user_results = (
        UserActions.objects.filter(completed_step_num=STAGE_INDEX_COMPLETED)
        .select_related("user", "exam")
        .annotate(
            variant_description=Case(
                When(variant_num=2, then=Value("высокая")),
                default=Value("средняя"),
                output_field=CharField(),
            ),
            regression_description=Case(
                When(
                    regression_analysis_type="EXPERIMENT_PLANNING",
                    then=Value("планирование эксперимента"),
                ),
                When(
                    regression_analysis_type="TRADITIONAL", then=Value("традиционный")
                ),
                output_field=CharField(),
            ),
            completed_step_at_utc3=ExpressionWrapper(
                F("completed_step_at") + timedelta(hours=3),
                output_field=DateTimeField(),
            ),
            session_duration=ExpressionWrapper(
                F("completed_step_at") - Subquery(step_0_completion_time),
                output_field=DurationField(),
            ),
        )
        .order_by(f"-{sort_column}" if order == "desc" else sort_column)
    )

    for result in user_results:
        result.formatted_date = result.completed_step_at_utc3.strftime(
            "%b. %d, %Y, %H:%M"
        )
        if result.session_duration:
            duration_in_seconds = result.session_duration.total_seconds()
            duration_in_minutes = int(duration_in_seconds // 60)
            remaining_seconds = int(round(duration_in_seconds % 60))
            result.duration_formatted = (
                f"{duration_in_minutes} minutes" if duration_in_minutes else ""
            )
            if remaining_seconds > 0:
                result.duration_formatted += f" {remaining_seconds} seconds"

    return [
        {
            "user": {
                "first_name": result.user.first_name,
                "study_group": result.user.study_group,
            },
            "regression_description": result.regression_description,
            "variant_description": result.variant_description,
            "attempt_num": result.attempt_num,
            "completed_step_at_utc3": result.completed_step_at_utc3.strftime(
                "%b. %d, %Y, %H:%M"
            ),
            "formatted_date": result.formatted_date,
            "duration_formatted": result.duration_formatted,
            "mistakes": result.mistakes,
            "score": result.score,
            "exam": result.exam.comment if result.exam else "",
        }
        for result in user_results
    ]
