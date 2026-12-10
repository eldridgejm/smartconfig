# CLAUDE.md

## Project Overview

**smartconfig** is a Python library that extends standard configuration formats (JSON, YAML, TOML) with "smart" features: string interpolation (`${...}` syntax), function calls, Jinja2 templating, and type validation.

- **Docs**: https://eldridgejm.github.io/smartconfig/

## Development Commands

```bash
# Run all checks (lint, type check, tests, doctests, coverage)
uv run make checks

# Run tests
uv run pytest                      # All tests
uv run pytest -v                   # Verbose
uv run pytest --cov=src tests/     # With coverage

# Lint and format
uv run ruff check src tests        # Lint
uv run ruff format src tests       # Format
uv run ruff check --fix src tests  # Auto-fix

# Build documentation
cd docs && uv run make html        # Build HTML docs
cd docs && uv run make doctest     # Run doctests
```

## Project Structure

```
src/smartconfig/
├── __init__.py            # Public API: resolve(), Prototype, DEFAULT_FUNCTIONS, DEFAULT_CONVERTERS
├── _resolve.py            # resolve() function, defaults, function flattening
├── _internals.py          # Node types, unresolved containers, make_node() (see docstring)
├── _core_functions.py     # Core functions: if, let, raw, resolve, fully_resolve, splice, template, use
├── prototypes.py          # Prototype (dataclass-based schemas), schema(), template(), schema_of(), instantiate()
├── _schemas.py            # Schema validation
├── _utils.py              # Shared utilities (deep_update)
├── converters.py          # Type converters (int, float, bool, date, datetime)
├── types.py               # Type definitions, protocols and the Template class
├── exceptions.py          # Error, InvalidSchemaError, ResolutionError (and subclasses), ConversionError
└── stdlib/                # Namespaced built-in functions
    ├── __init__.py         # Docstring only; each module has its own *_FUNCTIONS dict
    ├── datetime.py         # datetime.at, datetime.offset, datetime.first, datetime.parse
    ├── dict.py             # dict.update, dict.update_shallow, dict.from_items
    ├── list.py             # list.loop, list.concatenate, list.filter, list.range, list.zip
    └── python.py           # python (opt-in, not in DEFAULT_FUNCTIONS): runs code from the config

tests/
├── test_converters.py          # Converter tests
├── test_core_functions.py      # Core function tests
├── test_jinja.py               # Jinja2 integration tests
├── test_prototypes/            # Prototype tests (incl. automata's configs as Prototypes)
├── test_validate_schema.py     # Schema validation tests
├── test_resolve/               # Resolution tests
├── test_stdlib/                # Stdlib function tests
└── test_templates/             # Template field and Template class tests

docs/source/
├── *.rst                       # The documentation; shipped in the wheel at smartconfig/docs/
├── agent_cheatsheet.rst        # The whole config language on one page (for agents)
├── conf.py                     # Sphinx config (not shipped)
└── _static/                    # Sphinx assets (not shipped)
```

## Architecture

1. **Tree-Based Processing**: Configurations become typed node trees (`_DictNode`, `_ListNode`, `_ValueNode`, `_FunctionCallNode`, `_TemplateNode`) defined in `_internals.py`
2. **Lazy Evaluation**: Unresolved containers (`_UnresolvedDict`, `_UnresolvedList`) defer computation until accessed
3. **Three-Phase Pipeline**: Build tree → Interpolate strings (Jinja2) → Convert types
4. **Schema-Driven**: Schemas guide structure validation and type conversion
5. **Functions**: Core functions (control flow, splicing) in `_core_functions.py`; stdlib functions (datetime, list, dict) namespaced under `stdlib/`

## Key Conventions

- **Private modules**: Implementation files prefixed with `_` (e.g., `_resolve.py`, `_internals.py`)
- **Public API**: The top-level exports are in `__init__.py`; the public modules (`types`, `exceptions`, `converters`, `prototypes`, `stdlib`) are public too. See Versioning below
- **Error context**: All errors include keypaths for debugging (e.g., `"foo.bar.baz"`)
- **Bundled docs**: `pyproject.toml` ships `docs/source/*.rst` inside the package, and the package docstring points agents to `docs/agent_cheatsheet.rst`. When a function, its argument keys, a schema key or a converter changes, update `agent_cheatsheet.rst` too
- **Pre-commit**: Uses ruff for linting/formatting via `.pre-commit-config.yaml`
- **Docstrings**: NumPy style (Parameters, Returns, Raises sections)
- **Type aliases**: Use PEP 695 `type` statements (e.g., `type Foo = int | str`)
- **Union types**: Use `X | Y` syntax, not `Union[X, Y]`

## Versioning

- From version 1.0 on, smartconfig follows semantic versioning
  (https://semver.org). The public interface is what a configuration or the
  code that calls smartconfig relies on:
  - the configuration language: `${...}` interpolation (with the names it can
    see and the names it rejects), the `__name__` function-call syntax, and
    what `__raw__`, `__template__` and the other core functions do;
  - the default functions (`smartconfig.DEFAULT_FUNCTIONS`, `CORE_FUNCTIONS`),
    their names, argument keys and results, and the opt-in
    `smartconfig.stdlib.python.python`; the stdlib modules' dicts
    (`LIST_FUNCTIONS`, `DICT_FUNCTIONS`, `DATETIME_FUNCTIONS`) and the functions
    in them (`smartconfig.stdlib.datetime.parse`, ...);
  - the schema format (types, `required_keys`, `optional_keys`,
    `extra_keys_schema`, `element_schema`, `default`, `nullable`, template
    schemas with `parameters`, dynamic schemas) and what `validate_schema`
    accepts;
  - `resolve()`: its parameters (`cfg` and `spec` by position, the rest by
    keyword only), their names and defaults, and its results, including
    `preserve_type`;
  - `Prototype` and `smartconfig.prototypes` (`schema`, `template`,
    `schema_of`, `instantiate`): the type hints a field accepts, the schema each
    gives, and the `extra_keys` option;
  - the converters (`DEFAULT_CONVERTERS`, `smartconfig.converters`) and the
    values each accepts;
  - `smartconfig.types` as documented in `docs/source/types.rst`: `Template`
    and `evaluate`, `Function`, `FunctionArgs`, `Resolver`,
    `ResolutionContext`, the unresolved containers and the type aliases;
  - the exceptions in `smartconfig.exceptions`, their hierarchy and their
    documented attributes (`reason`, `keypath`, `name`, `available`, ...).

  The text of error messages, anything named with a leading underscore and
  the private modules are not part of it. Nor is making a `FunctionArgs` or a
  `ResolutionContext` yourself (smartconfig makes them; adding a field is
  minor), or the class of what `prototypes.schema()` and `template()` return.
- Raising the minimum Python version, or the minimum major version of Jinja2
  (whose expressions and filters show through `${...}`), is breaking.
- A change that would make a working configuration, or code that calls
  smartconfig, fail or behave differently is breaking and needs a major
  version. That includes rejecting input that used to be accepted and raising
  a different exception class. A new feature that leaves those working is a
  minor version; a bug fix is a patch. When a change is breaking, say so
  before making it, so the maintainer can decide whether it's worth a major
  version.
- Note each change under "Unreleased" in `CHANGELOG.md`, as breaking, added or
  fixed. A change to the public interface also updates the docs, and
  `agent_cheatsheet.rst` (see Bundled docs above).
- The version is `version` in `pyproject.toml`, and a release is tagged
  `X.Y.Z` (no `v`). Bump the version and tag only when the maintainer asks.

## Key Dependencies

- **jinja2**: String templating for `${...}` interpolation
- **pytest**: Testing framework
- **ruff**: Linter and formatter
- **sphinx**: Documentation (RST format)

## Entry Points for Understanding Code

1. `src/smartconfig/__init__.py` - Public API surface
2. `src/smartconfig/_internals.py` - Internal tree representation (extensive docstring explains the full resolution algorithm)
3. `src/smartconfig/_resolve.py` - Public `resolve()` function and defaults
4. `tests/test_resolve/` - Best examples of usage patterns
