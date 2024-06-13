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
