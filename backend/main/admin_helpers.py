from main.models import UserActions, Exams
from main.services import (
    get_planning_matrix_dct,
    make_experiments_results_matrix,
    make_initial_results_matrix,
    get_selected_model,
    get_specified_model,
    get_specified_model_str,
    get_specified_model_with_initial_factors,
    lists_to_dict,
    get_grubbs_criterion,
    get_fisher,
    get_student,
    is_model_appropriate,
    split_model,
    split_component,
)
from django.db.models import Max, OuterRef, Subquery


def get_correct_values_for_stage(request, stage):
    """
    Возвращает правильные значения для указанного этапа.
    Используется только администраторами для автозаполнения форм.
    """
    if not request.user.is_staff:
        return None
    
    variant_number = request.session.get("variant_number")
    if not variant_number:
        return None
    
    correct_values = {}
    
    if stage == 2:
        true_factors = request.factors.exclude(delta_value=0)
        correct_values = {
            "central": [factor.factor_value for factor in true_factors],
            "variation_interval": [factor.delta_value for factor in true_factors],
            "positive_level": [
                factor.factor_value + factor.delta_value for factor in true_factors
            ],
            "negative_level": [
                factor.factor_value - factor.delta_value for factor in true_factors
            ],
        }
    
    elif stage == 3:
        true_experiments_amt = 2**request.factors_num
        true_m = request.experiment_planning.m
        
        required_components_count = request.factors_num + 1
        true_summands_amt = true_experiments_amt - request.experiment_planning.dof
        optional_components_needed = true_summands_amt - required_components_count
        
        optional_component = request.session.get("selected_optional_model_component")
        if optional_components_needed > 0 and not optional_component:
            optional_components = ["x1x2", "x1x3", "x2x3", "x1x2x3"]
            if request.factors_num == 4:
                optional_components.extend(["x1x4", "x2x4", "x3x4", "x1x2x4", "x1x3x4", "x2x3x4", "x1x2x3x4"])
            optional_component = optional_components[0] if optional_components else None
        
        selected_model = get_selected_model(
            optional_component=optional_component if optional_components_needed > 0 else None,
            factors_num=request.factors_num,
        )
        correct_values = {
            "experiments_amt": [true_experiments_amt],
            "m": [int(true_m)],
            "model": [selected_model],
        }
    
    elif stage == 4.1:
        true_planning_matrix_columns = request.planning_matrix_columns.copy()
        optional_component = request.session.get("selected_optional_model_component")
        for i in range(len(true_planning_matrix_columns)):
            if (
                true_planning_matrix_columns[i] not in {"x0", "x1", "x2", "x3", "x4"}
                and true_planning_matrix_columns[i] != optional_component
            ):
                true_planning_matrix_columns[i] = None
        correct_values = {
            "stage4_1_columns": [
                col for col in true_planning_matrix_columns if col is not None
            ],
        }
    
    elif stage == 4.2:
        prefix = "stage4_2_"
        initial_results_matrix = make_initial_results_matrix(
            variant_num=variant_number
        )
        true_cols_dct = get_planning_matrix_dct(
            request.planning_matrix_columns,
            optional_component=request.session.get("selected_optional_model_component"),
            factors_num=request.factors_num,
        )
        true_experiments_results_matrix = make_experiments_results_matrix(
            initial_results_matrix,
            model_matrix={},
            variant_num=variant_number,
            prefix=prefix,
        )
        
        correct_values = {}
        for col, true_lst in true_cols_dct.items():
            correct_values[prefix + col] = true_lst
        for col in request.experiment_results_columns:
            correct_values[prefix + col] = true_experiments_results_matrix[prefix + col]
    
    elif stage == 5:
        prefix = "stage5_"
        from main.decorators import get_experiment_data
        
        calculations = request.calculations if hasattr(request, "calculations") else None
        if not calculations:
            return None
        
        true_calculated_values = lists_to_dict(
            calculations["calculated_lists_matrix"],
            ["y_avg", "s2", "s", "u_min", "u_max"],
        )
        correct_values = {
            prefix + "y_avg": true_calculated_values["y_avg"],
            prefix + "s2": true_calculated_values["s2"],
            prefix + "s": true_calculated_values["s"],
            prefix + "u_min": true_calculated_values["u_min"],
            prefix + "u_max": true_calculated_values["u_max"],
        }
    
    elif stage == 6:
        true_u_table_value = get_grubbs_criterion(
            m=request.experiment_planning.m, alpha=request.experiment_planning.alpha
        )
        correct_values = {
            "stage6_u_table_value": [true_u_table_value],
        }
    
    elif stage == 7:
        correct_values = {
            "stage7_are_standout_values": "no",
        }
    
    elif stage == 8:
        fisher_dof = int(request.experiment_planning.m) - 1
        true_fisher_table_value = get_fisher(
            fisher_dof, fisher_dof, request.experiment_planning.alpha
        )
        correct_values = {
            "stage8_fisher": [true_fisher_table_value],
        }
    
    elif stage == 9:
        prefix = "stage9_"
        if hasattr(request, "filtered_true_exp_results"):
            correct_values = {}
            for key, values in request.filtered_true_exp_results.items():
                out_key = (prefix + key) if not key.startswith(prefix) else key
                correct_values[out_key] = values
            if hasattr(request, "calculations_after_filter"):
                correct_values[prefix + "fisher_value"] = [
                    request.calculations_after_filter["fisher"]
                ]
            is_homogenous_answer = "yes"
            if len(list(request.filtered_true_exp_results.values())[0]) != len(
                request.calculations_after_filter["calculated_lists_matrix"]
            ):
                is_homogenous_answer = "no"
            correct_values[prefix + "is_homogenous"] = is_homogenous_answer
        else:
            return None
    
    elif stage == 10:
        prefix = "stage10_"
        if hasattr(request, "calculations_after_filter"):
            correct_values = {
                prefix + "model_coefficients": request.calculations_after_filter[
                    "model_coefficients"
                ],
            }
        else:
            return None
    
    elif stage == 11:
        prefix = "stage11_"
        if hasattr(request, "calculations_after_filter"):
            correct_values = {
                prefix + "s2_y": [request.calculations_after_filter["s2_y"]],
                prefix + "s2_a": [request.calculations_after_filter["s2_a"]],
                prefix + "t_criterion": request.calculations_after_filter["t_criterion"],
            }
        else:
            return None
    
    elif stage == 12:
        if hasattr(request, "cleaned_true_exp_results"):
            N = len(list(request.cleaned_true_exp_results.values())[0])
            true_t_table = get_student(
                m=request.experiment_planning.m,
                N=N,
                alpha=request.experiment_planning.alpha,
            )
            correct_values = {
                "stage12_coefficient_stat_significance": [true_t_table],
            }
        else:
            return None
    
    elif stage == 13:
        prefix = "stage13_"
        if hasattr(request, "calculations_after_filter"):
            student_coef = get_student(
                m=request.experiment_planning.m,
                N=len(list(request.cleaned_true_exp_results.values())[0]),
                alpha=request.experiment_planning.alpha,
            )
            true_significance = set()
            for t in request.calculations_after_filter["t_criterion"]:
                if t > student_coef:
                    true_significance.add(t)
            correct_values = {
                prefix + "significance": list(true_significance),
            }
        else:
            return None
    
    elif stage == 14:
        prefix = "stage14_"
        if hasattr(request, "calculations_after_filter"):
            selected_model = get_selected_model(
                optional_component=request.session.get("selected_optional_model_component"),
                factors_num=request.factors_num,
            )
            coefficient_names = [
                split_component(comp)[0] for comp in split_model(selected_model)
            ]
            coefficients = list(
                zip(
                    coefficient_names,
                    request.calculations_after_filter["model_coefficients"],
                )
            )
            true_specified_model = get_specified_model(dict(coefficients), selected_model)
            model_str = " + ".join(true_specified_model)
            correct_values = {
                prefix + "specified_model": [model_str],
            }
        else:
            return None
    
    elif stage == 15:
        prefix = "stage15_"
        true_specified_model_with_initial_factors = (
            get_specified_model_with_initial_factors(
                variant=variant_number,
                optional_component=request.session.get("selected_optional_model_component"),
            )
        )
        correct_values = {
            prefix + "specified_model_with_initial_factors": [true_specified_model_with_initial_factors],
        }
    
    elif stage == 16:
        prefix = "stage16_"
        if hasattr(request, "calculations_after_filter"):
            correct_values = {
                prefix + "y_triangle": request.calculations_after_filter["y_triangle"],
                prefix + "s2_ad": [request.calculations_after_filter["s2_ad"]],
            }
        else:
            return None
    
    elif stage == 17:
        prefix = "stage17_"
        if hasattr(request, "calculations_after_filter"):
            fisher_dof = int(request.experiment_planning.m) - 1
            true_f_table = get_fisher(
                row=fisher_dof * request.calculations_after_filter["N"],
                col=request.calculations_after_filter["N"]
                - request.calculations_after_filter["significant_coefs"],
                alpha=request.experiment_planning.alpha,
            )
            is_adequate_answer = (
                "yes"
                if request.calculations_after_filter["f_calc"] <= true_f_table
                else "no"
            )
            correct_values = {
                prefix + "f_calc": [request.calculations_after_filter["f_calc"]],
                prefix + "f_table": [true_f_table],
                prefix + "is_adequate": is_adequate_answer,
            }
        else:
            return None
    
    return correct_values
