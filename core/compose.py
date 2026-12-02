"""Lab 7: combine single-input functions into a pipeline."""


def pipe(value, *funcs):
    """Apply functions left to right: pipe(x, f, g) means g(f(x))."""
    for function in funcs:
        value = function(value)
    return value


def compose(*funcs):
    """compose(g, f)(x) means g(f(x)); no functions gives identity."""

    def combined(value):
        return pipe(value, *reversed(funcs))

    return combined
