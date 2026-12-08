"""One immutable checkpoint path per benign detector and seed, across families."""
def checkpoint_path(directory, family, seed, model):
    if model in {'kNN', 'IF_benign_selected'}:
        return directory / f'shared_{seed}_{model}.joblib'
    return directory / f'{family}_{seed}_{model}.joblib'


def existing_checkpoint(directory, family, seed, model):
    canonical = checkpoint_path(directory, family, seed, model)
    if canonical.is_file():
        return canonical
    # Compatibility with the pre-cleanup family-named copies.
    return directory / f'{family}_{seed}_{model}.joblib'
