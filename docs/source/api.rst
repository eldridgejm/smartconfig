Core API
========

.. module:: smartconfig

The core functionality of `smartconfig` is exposed through two main functions:
:func:`resolve` for resolving configurations and :func:`validate_schema` for
checking the validity of schemas. :class:`Prototype` and the functions in
:mod:`smartconfig.prototypes` describe a configuration as a class instead of a
schema (see :ref:`prototypes`).

.. function:: resolve[P: Prototype](cfg, spec: type[P], **options) -> P
              resolve(cfg, spec: types.Schema | types.DynamicSchema, **options) -> typing.Any

    Resolve a configuration by interpolating and parsing its entries. The
    structure of the configuration is described by a schema dictionary, or by a
    :class:`Prototype` subclass ``P``, in which case the result is an instance of
    ``P``. The ``options`` are the keyword arguments described below, from
    ``converters`` on; they must be passed by keyword.

    Parameters
    ----------
    cfg : :class:`types.Configuration`
        The "raw" configuration to resolve.
    spec : :class:`types.Schema` or :class:`types.DynamicSchema` or type[:class:`Prototype`]
        Either a schema dictionary describing the structure of the resolved
        configuration, a :class:`types.DynamicSchema` (a callable that
        returns a schema based on the configuration and keypath), or a
        :class:`Prototype` subclass. A prototype is resolved against its schema
        (:func:`smartconfig.prototypes.schema_of`), so errors are those of the
        schema dictionary, and the result is built with
        :func:`smartconfig.prototypes.instantiate`.
        See: :ref:`schemas` and :ref:`prototypes`.
    converters : Mapping[str, Callable]
        A dictionary mapping value types (as strings) to converter functions.
        The converter functions should take the raw value (after interpolation)
        and convert it to the specified type.

        If this argument is not provided, the default converters in
        :data:`DEFAULT_CONVERTERS` are used. See :doc:`default_converters` for more information
        on the built-in converters. See :doc:`custom_converters` for how to define custom converters.
    functions : :class:`types.FunctionMapping` | None
        A mapping of function names to functions. The functions should either be basic
        Python functions accepting an instance of :class:`types.FunctionArgs` as input
        and returning a :class:`types.Configuration`, or they should be
        :class:`smartconfig.types.Function` instances. Function mappings can be
        nested to provide namespaced functions (e.g., ``{"list": {"loop": loop_fn}}``
        becomes callable as ``__list.loop__``).

        Defaults to :data:`DEFAULT_FUNCTIONS`. Pass ``None`` to make no functions
        available, so that any function call is an error. To turn off function calls
        entirely, use ``check_for_function_call=None``.
        See :doc:`default_functions` for more information on the default functions.
        See :doc:`custom_functions` for how to define custom functions.
    global_variables : Mapping[str, Any] | None
        A dictionary of global variables to make available during string interpolation.
        If this is not provided, no global variables are available.

        Global variables are not interpolated or parsed. For this reason, they are
        mostly used to provide extra functions to the string interpolation
        engine. If you wish to provide external variables, it is suggested to
        include them in the configuration itself as shown in
        :ref:`recipes_external_variables`.
    inject_root_as : str | None
        If this is not None, the root of the configuration tree is made
        available during string interpolation as a variable with this name.
        The root is passed as an :class:`types.UnresolvedDict`,
        :class:`types.UnresolvedList`, or
        :class:`types.UnresolvedFunctionCall`. Defaults to ``None``.

        It is suggested to avoid this and instead use the convention in
        :ref:`recipes_external_variables`.
    filters : Mapping[str, Callable] | None
        A dictionary of Jinja2 filters to make available to templates. These will be
        added to Jinja2's set of default filters. If ``None``, no custom filters are
        provided. Defaults to ``None``.
    preserve_type : bool (default: False)
        If False, the return value of this function is a plain Python
        dictionary or list. If this is True, however, `smartconfig` will
        attempt to return an object of the same type as the input ``cfg``.
        This is most useful in cases where the input is of a custom mapping type
        (such as an ordered dictionary) that should be preserved in the output.
        See :ref:`type-preservation` for more information.
    check_for_function_call : :class:`types.FunctionCallChecker` | None
        A function that checks if a :class:`types.ConfigurationDict` represents a
        function call. It is given the configuration and the available functions, as
        a flat mapping from dotted names (such as ``"list.loop"``) to
        :class:`types.Function` instances. If it is determined to be a function call, it returns a 2-tuple of the
        :class:`types.Function` and the input to the function. If not, it
        returns None. If it is determined to be a malformed function call, it
        should raise a ``ValueError``.

        If this argument is not provided, a default implementation is used that
        assumes function calls are dictionaries with a single key of the form
        ``__<function_name>__``. If set to None, function calls are effectively
        disabled.

        See: :ref:`customizing-function-call-syntax` for more information.

    Raises
    ------
    :class:`exceptions.InvalidSchemaError`
        If the schema is not valid.
    :class:`exceptions.ResolutionError`
        If the configuration does not match the schema, if there is a circular
        reference, or there is some other issue with the configuration itself.
    ValueError
        If the name of a global variable, or ``inject_root_as``, is one that
        ``${ ... }`` could never refer to: ``true``, ``True``, ``false``,
        ``False``, ``none``, ``None``, ``not`` or ``self``.
    TypeError
        If ``spec`` is :class:`Prototype` itself rather than a subclass of it.


.. autofunction:: validate_schema

Prototypes
----------

:class:`Prototype` is available at the top level, as ``smartconfig.Prototype``.
The functions that go with it are in the :mod:`smartconfig.prototypes` module.

.. autoclass:: Prototype

.. module:: smartconfig.prototypes

.. autofunction:: schema

.. autofunction:: template

.. autofunction:: schema_of

.. autofunction:: instantiate

.. currentmodule:: smartconfig

Constants
---------

.. data:: DEFAULT_CONVERTERS

    A dictionary mapping schema type strings to the default converters:
    ``"string"`` to :class:`str`, and ``"integer"``, ``"float"``, ``"boolean"``,
    ``"date"`` and ``"datetime"`` to the functions in the
    :mod:`smartconfig.converters` module. The ``any`` type needs no converter: its
    values are never converted. See :doc:`default_converters`.

.. data:: DEFAULT_FUNCTIONS

    The default value of the ``functions`` argument of :func:`resolve`: the
    core functions, plus the standard library functions under their namespaces
    (``{"list": {"loop": ...}, ...}``).

    To add top-level functions while keeping the defaults, pass
    ``{**DEFAULT_FUNCTIONS, "name": fn}``. To add, override or remove functions
    in general, including namespaced ones, see :doc:`custom_functions`.

.. data:: CORE_FUNCTIONS

    A dictionary containing only the core functions (``if``, ``let``,
    ``raw``, ``resolve``, ``fully_resolve``, ``splice``, ``template``, ``use``).

.. currentmodule:: smartconfig.stdlib

Standard Library
----------------

The standard library's functions live in the modules of
:mod:`smartconfig.stdlib`, one per namespace. Each module has a dictionary of
its functions, keyed by the name they are called by in a configuration. The
functions themselves are public too: each takes a
:class:`~smartconfig.types.FunctionArgs` and is described, as it is called from
a configuration, in :doc:`default_functions`.

.. module:: smartconfig.stdlib.datetime

.. data:: DATETIME_FUNCTIONS

    The ``datetime`` namespace: ``at``, ``first``, ``offset`` and ``parse``.

.. data:: at
          first
          offset
          parse

    See :ref:`func-datetime-at`, :ref:`func-datetime-first`,
    :ref:`func-datetime-offset` and :ref:`func-datetime-parse`.

.. module:: smartconfig.stdlib.dict

.. data:: DICT_FUNCTIONS

    The ``dict`` namespace: ``from_items``, ``update`` and ``update_shallow``.

.. data:: from_items
          update
          update_shallow

    See :ref:`func-dict-from-items`, :ref:`func-update` and
    :ref:`func-update-shallow`.

.. module:: smartconfig.stdlib.list

.. data:: LIST_FUNCTIONS

    The ``list`` namespace: ``concatenate``, ``filter``, ``loop``, ``range`` and
    ``zip``.

.. data:: concatenate
          filter_
          loop
          range_
          zip_

    See :ref:`func-concatenate`, :ref:`func-filter`, :ref:`func-loop`,
    :ref:`func-range` and :ref:`func-zip`. ``filter_``, ``range_`` and ``zip_``
    have a trailing underscore so as not to shadow Python's builtins.

.. module:: smartconfig.stdlib.python

.. data:: python

    The function that runs Python code written in the configuration. It is not
    on by default; add it to the ``functions`` passed to
    :func:`~smartconfig.resolve` to use it. See :doc:`inline_python`.
