"""Tests for basic resolution."""

from smartconfig import resolve, exceptions
from smartconfig.types import (
    ConfigurationDict,
    ConfigurationList,
    Schema,
)

from pytest import raises


def test_raises_if_required_keys_are_missing():
    # given
    schema: Schema = {
        "type": "dict",
        "required_keys": {
            "foo": {"type": "any"},
            "bar": {"type": "any"},
        },
    }

    cfg: ConfigurationDict = {"foo": 42}

    # when
    with raises(exceptions.ResolutionError) as excinfo:
        resolve(cfg, schema)

    assert excinfo.value.keypath == ("bar",)
    assert (
        str(excinfo.value)
        == 'Cannot resolve keypath "bar": Dictionary is missing required key "bar".'
    )


def test_raises_if_required_keys_are_missing_in_nested_dict():
    # given
    schema: Schema = {
        "type": "dict",
        "required_keys": {
            "foo": {
                "type": "dict",
                "required_keys": {
                    "bar": {"type": "any"},
                },
            }
        },
    }

    cfg: ConfigurationDict = {"foo": {}}

    # when
    with raises(exceptions.ResolutionError) as excinfo:
        resolve(cfg, schema)

    assert excinfo.value.keypath == ("foo", "bar")
    assert (
        str(excinfo.value)
        == 'Cannot resolve keypath "foo.bar": Dictionary is missing required key "bar".'
    )


def test_raises_if_extra_keys_without_extra_keys_schema():
    # given
    schema: Schema = {"type": "dict", "required_keys": {}}

    cfg: ConfigurationDict = {"foo": 42}

    # when
    with raises(exceptions.ResolutionError) as exc:
        resolve(cfg, schema)

    assert (
        str(exc.value)
        == 'Cannot resolve keypath "foo": Dictionary contains unexpected extra key "foo".'
    )


def test_allows_extra_keys_with_extra_keys_schema():
    # given
    schema: Schema = {"type": "dict", "extra_keys_schema": {"type": "any"}}

    cfg: ConfigurationDict = {"foo": 42}

    # when
    result = resolve(cfg, schema)

    # then
    assert result["foo"] == 42


def test_extra_keys_keep_their_input_order():
    # given: enough keys that an arbitrary (e.g. set) order would not match
    keys = [f"key{i}" for i in range(50)]
    schema: Schema = {"type": "dict", "extra_keys_schema": {"type": "integer"}}
    cfg: ConfigurationDict = {key: i for i, key in enumerate(keys)}

    # when
    result = resolve(cfg, schema)

    # then
    assert list(result) == keys


def test_dicts_of_type_any_keep_their_input_order():
    keys = [f"key{i}" for i in range(50)]
    cfg: ConfigurationDict = {"outer": {key: i for i, key in enumerate(keys)}}

    result = resolve(cfg, {"type": "any"})

    assert list(result["outer"]) == keys


def test_unexpected_extra_keys_error_names_the_first_one():
    schema: Schema = {"type": "dict", "required_keys": {}}
    cfg: ConfigurationDict = {f"key{i}": i for i in range(50)}

    with raises(exceptions.ResolutionError) as exc:
        resolve(cfg, schema)

    assert 'unexpected extra key "key0"' in str(exc.value)


def test_fills_in_missing_value_with_default_if_provided():
    # given
    schema: Schema = {
        "type": "dict",
        "optional_keys": {"foo": {"default": 42, "type": "integer"}},
    }

    cfg: ConfigurationDict = {}

    # when
    result = resolve(cfg, schema)

    # then
    assert result["foo"] == 42


def test_allows_missing_keys_if_required_is_false():
    # given
    schema: Schema = {
        "type": "dict",
        "optional_keys": {
            "foo": {"type": "integer"},
            "bar": {
                "type": "integer",
            },
        },
    }

    cfg: ConfigurationDict = {"bar": 42}

    # when
    result = resolve(cfg, schema)

    # then
    assert result["bar"] == 42
    assert "foo" not in result


def test_list_of_dicts():
    # given
    schema: Schema = {
        "type": "list",
        "element_schema": {
            "type": "dict",
            "required_keys": {"foo": {"type": "integer"}},
        },
    }

    cfg: ConfigurationList = [{"foo": 42}, {"foo": 10}]

    # when
    result = resolve(cfg, schema)

    # then
    assert result == [{"foo": 42}, {"foo": 10}]


def test_lists_are_permitted_as_root_node():
    # given
    schema: Schema = {"type": "list", "element_schema": {"type": "integer"}}

    cfg: ConfigurationList = [1, 2, 3]

    # when
    result = resolve(cfg, schema)

    # then
    assert result == [1, 2, 3]


def test_values_are_permitted_as_root_node():
    # given
    schema: Schema = {
        "type": "integer",
    }

    cfg = "2"

    # when
    result = resolve(cfg, schema)

    # then
    assert result == 2


def test_preserve_type():
    class UserDict(dict):
        something = 80

    # given
    schema: Schema = {
        "type": "dict",
        "required_keys": {
            "foo": {"type": "integer"},
            "bar": {
                "type": "dict",
                "required_keys": {"something": {"type": "integer"}},
            },
            "baz": {"type": "list", "element_schema": {"type": "integer"}},
        },
    }

    cfg = UserDict({"foo": 10, "bar": {"something": 20}, "baz": [1, 2, 3]})

    # when
    result = resolve(cfg, schema, preserve_type=True)

    # then
    assert result == cfg


def test_preserve_type_with_a_function_call_that_produces_a_container():
    class UserDict(dict):
        pass

    # given — x is a function call in the input but a dict in the output, so the
    # input's structure doesn't match the output's at x
    schema: Schema = {"type": "dict", "extra_keys_schema": {"type": "any"}}
    cfg = UserDict({"y": {"a": 1}, "x": {"__splice__": "y"}})

    # when
    result = resolve(cfg, schema, preserve_type=True)

    # then
    assert isinstance(result, UserDict)
    assert result == {"y": {"a": 1}, "x": {"a": 1}}


def test_preserve_type_keeps_keys_filled_in_by_defaults():
    class UserDict(dict):
        pass

    # given — b is missing from the input, so the output has a key the input
    # doesn't: the default for b
    schema: Schema = {
        "type": "dict",
        "required_keys": {"a": {"type": "integer"}},
        "optional_keys": {"b": {"type": "integer", "default": 2}},
    }
    cfg = UserDict({"a": 1})

    # when
    result = resolve(cfg, schema, preserve_type=True)

    # then
    assert isinstance(result, UserDict)
    assert result == {"a": 1, "b": 2}


# deeper than Python's default recursion limit allows, since each level of nesting
# takes several stack frames
TOO_DEEP = 1000


def test_a_dict_nested_too_deeply_is_a_resolution_error():
    # given
    cfg: ConfigurationDict = {"a": 1}
    for _ in range(TOO_DEEP):
        cfg = {"a": cfg}

    # when
    with raises(exceptions.ResolutionError) as exc:
        resolve(cfg, {"type": "any"})

    # then
    assert "nested too deeply" in str(exc.value)


def test_a_list_nested_too_deeply_is_a_resolution_error():
    # given
    cfg: ConfigurationList = [1]
    for _ in range(TOO_DEEP):
        cfg = [cfg]

    # when
    with raises(exceptions.ResolutionError) as exc:
        resolve(cfg, {"type": "any"})

    # then
    assert "nested too deeply" in str(exc.value)


def test_a_schema_nested_too_deeply_is_a_resolution_error():
    # given — the schema is checked before the configuration is looked at
    schema: Schema = {"type": "any"}
    for _ in range(TOO_DEEP):
        schema = {"type": "dict", "required_keys": {"a": schema}}

    # when
    with raises(exceptions.ResolutionError) as exc:
        resolve({"a": 1}, schema)

    # then
    assert "nested too deeply" in str(exc.value)


def test_options_after_spec_must_be_passed_by_keyword():
    # given
    schema: Schema = {"type": "string"}

    # when / then
    with raises(TypeError):
        resolve("x", schema, {"string": str})  # type: ignore[call-overload]
