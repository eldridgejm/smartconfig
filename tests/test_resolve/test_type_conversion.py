"""Tests for type conversion."""

from smartconfig import resolve, exceptions
from smartconfig.types import (
    ConfigurationDict,
    ConfigurationList,
    Schema,
)

from pytest import raises


def test_leafs_are_converted_into_expected_types():
    # given
    schema: Schema = {
        "type": "dict",
        "required_keys": {"foo": {"type": "integer"}},
    }

    cfg: ConfigurationDict = {"foo": "42"}

    # when
    result = resolve(cfg, schema)

    # then
    assert result["foo"] == 42


def test_converting_occurs_after_interpolation():
    # given
    schema: Schema = {
        "type": "dict",
        "required_keys": {
            "foo": {"type": "integer"},
            "bar": {"type": "integer"},
        },
    }

    cfg: ConfigurationDict = {"foo": "42", "bar": "${foo}"}

    # when
    result = resolve(cfg, schema)

    # then
    assert result["foo"] == 42
    assert result["bar"] == 42


def test_converting_of_extra_dictionary_keys():
    # given
    schema: Schema = {"type": "dict", "extra_keys_schema": {"type": "integer"}}

    cfg: ConfigurationDict = {"foo": "42", "bar": "10"}

    # when
    result = resolve(cfg, schema)

    # then
    assert result["foo"] == 42
    assert result["bar"] == 10


def test_converting_of_list_elements():
    # given
    schema: Schema = {"type": "list", "element_schema": {"type": "integer"}}

    cfg: ConfigurationList = ["10", "25"]

    # when
    result = resolve(cfg, schema)

    # then
    assert result == [10, 25]


def test_raises_if_no_converter_provided_for_type():
    # given
    schema: Schema = {
        "type": "dict",
        "required_keys": {"foo": {"type": "integer"}},
    }

    cfg: ConfigurationDict = {"foo": "42"}

    # when — with no converters, "integer" isn't a valid type, so the schema is
    # rejected before anything is resolved
    with raises(exceptions.InvalidSchemaError) as exc:
        resolve(cfg, schema, converters={})

    assert exc.value.keypath == ("required_keys", "foo", "type")
    assert "must be the name of a converter" in str(exc.value)


def test_other_exception_from_a_converter_is_a_resolution_error_at_the_value():
    # given
    def hex_(value):
        # int() raises a ValueError, not a ConversionError, for a bad string
        return int(value, 16)

    schema: Schema = {
        "type": "dict",
        "required_keys": {"color": {"type": "hex"}},
    }

    cfg: ConfigurationDict = {"color": "zz"}

    # when
    with raises(exceptions.ResolutionError) as exc:
        resolve(cfg, schema, converters={"hex": hex_})

    # then
    assert exc.value.keypath == ("color",)
    assert "ValueError" in str(exc.value)
    assert isinstance(exc.value.__cause__, ValueError)


def test_assertion_error_from_a_converter_is_not_wrapped():
    # given: an AssertionError is a bug in the converter, not a mistake in the
    # configuration, so it is passed on as it is (as from a function)
    def broken(value):
        assert False, "bug"

    schema: Schema = {
        "type": "dict",
        "required_keys": {"x": {"type": "broken"}},
    }

    # when / then
    with raises(AssertionError):
        resolve({"x": "1"}, schema, converters={"broken": broken})
