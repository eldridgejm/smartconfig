Default Functions
=================

`smartconfig` allows for dynamic behavior in configurations via **functions**.
A set of default functions is provided which implement control flow,
list manipulation, dictionary merging, and date operations. Custom functions
can also be defined; see :doc:`custom_functions` for more information.

Functions are invoked in configurations using the syntax ``{"__function_name__": ...}``.
For example, ``{"__if__": {"condition": "...", "then": ..., "else": ...}}`` calls
the ``if`` function.

Default functions are organized into two groups:

- **Core functions** handle control flow, string interpolation modes, and
  structural operations like splicing and template reuse.
- **Standard library (stdlib) functions** are namespaced and provide list,
  dictionary, and datetime operations. Stdlib functions use dotted names, e.g.,
  ``__list.loop__``, ``__dict.update__``, ``__datetime.parse__``.

One stdlib function, ``python``, is not on by default, since it runs code written
in the configuration. See :doc:`inline_python`.

You don't need to do anything to use these functions: :func:`smartconfig.resolve`
uses :data:`smartconfig.DEFAULT_FUNCTIONS` as the default value for its
``functions`` parameter. Pass ``functions=None`` to make no functions available;
a function call is then an error. (To turn off function-call detection entirely,
see ``check_for_function_call`` in :doc:`custom_functions`.)

The default functions are summarized in the tables below:

**Core Functions**

.. list-table::
   :widths: 20 80
   :header-rows: 1

   * - Function
     - Description
   * - :ref:`__if__ <func-if>`
     - Conditional logic
   * - :ref:`__let__ <func-let>`
     - Define local variables and references
   * - :ref:`__raw__ <func-raw>`
     - Keep a value as written, with nothing evaluated
   * - :ref:`__resolve__ <func-resolve>`
     - Single-pass interpolation (e.g., inside ``__fully_resolve__``)
   * - :ref:`__fully_resolve__ <func-fully-resolve>`
     - Repeated interpolation until stable
   * - :ref:`__splice__ <func-splice>`
     - Copy another part of the configuration
   * - :ref:`__template__ <func-template>`
     - Mark a value to be evaluated later (a template)
   * - :ref:`__use__ <func-use>`
     - Copy a template with optional overrides

**Standard Library: List Functions**

.. list-table::
   :widths: 20 80
   :header-rows: 1

   * - Function
     - Description
   * - :ref:`__list.loop__ <func-loop>`
     - Generate a list by iteration
   * - :ref:`__list.range__ <func-range>`
     - Generate a list of numbers
   * - :ref:`__list.filter__ <func-filter>`
     - Filter a list by condition
   * - :ref:`__list.zip__ <func-zip>`
     - Zip lists together
   * - :ref:`__list.concatenate__ <func-concatenate>`
     - Concatenate lists

**Standard Library: Dictionary Functions**

.. list-table::
   :widths: 20 80
   :header-rows: 1

   * - Function
     - Description
   * - :ref:`__dict.update__ <func-update>`
     - Deep merge dictionaries
   * - :ref:`__dict.update_shallow__ <func-update-shallow>`
     - Shallow merge dictionaries
   * - :ref:`__dict.from_items__ <func-dict-from-items>`
     - Create a dictionary from key-value pairs

**Standard Library: Datetime Functions**

.. list-table::
   :widths: 20 80
   :header-rows: 1

   * - Function
     - Description
   * - :ref:`__datetime.parse__ <func-datetime-parse>`
     - Parse a natural language date/datetime string
   * - :ref:`__datetime.offset__ <func-datetime-offset>`
     - Offset a date by a given amount
   * - :ref:`__datetime.first__ <func-datetime-first>`
     - Find the first weekday before/after a date
   * - :ref:`__datetime.at__ <func-datetime-at>`
     - Combine a date with a time

.. testsetup:: python

    import smartconfig
    from smartconfig import types
    from pprint import pprint as print


Core Functions
--------------

.. _func-if:

if
~~

Selects between two configurations based on a condition.

**Input**: A dictionary with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``condition``
     - Yes
     - A boolean expression (typically an interpolated string like ``"${x > 5}"``).
   * - ``then``
     - Yes
     - The configuration to use if the condition is true.
   * - ``else``
     - Yes
     - The configuration to use if the condition is false.

Only the chosen branch is evaluated, so the other one may contain references
that would fail, such as ``"${10 // n}"`` when ``n`` is zero.

**Example**:

.. testcode:: python

    config = {
        "x": 10,
        "y": {"__if__": {"condition": "${x > 5}", "then": 1, "else": 0}}
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {"type": "integer"},
            "y": {"type": "integer"}
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'x': 10, 'y': 1}

.. _func-let:

let
~~~

Introduces local variables and/or references for use within a subtree.

**Input**: A dictionary with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``variables``
     - No
     - A dictionary of variable bindings. Each key-value pair is resolved and made available as a local variable within the body. At least one of ``variables`` or ``references`` must be provided.
   * - ``references``
     - No
     - A dictionary mapping names to special targets: ``"__this__"`` (the body itself) or ``"__previous__"`` (the previous sibling in a list). ``__this__`` gives access to the other parts of the body, and ``__previous__`` to the list element before this one; either is read like a local variable, as in ``${this.number}``. See the restrictions below. At least one of ``variables`` or ``references`` must be provided.
   * - ``in``
     - Yes
     - The configuration to evaluate with the defined variables and references.

**Example**:

.. testcode:: python

    config = {
        "x": 10,
        "y": {"__let__": {"variables": {"z": 12}, "in": "${z + 2}"}}
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {"type": "integer"},
            "y": {"type": "integer"}
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'x': 10, 'y': 14}

**Example with references**: below, each lecture's ``title`` refers to its own
``number`` through ``__this__``, and the second lecture computes its ``number``
from the previous lecture's through ``__previous__``.

.. testcode:: python

    config = {
        "lectures": [
            {
                "__let__": {
                    "references": {"this": "__this__"},
                    "in": {"number": 1, "title": "Lecture ${this.number}"},
                }
            },
            {
                "__let__": {
                    "references": {"this": "__this__", "prev": "__previous__"},
                    "in": {
                        "number": "${prev.number + 1}",
                        "title": "Lecture ${this.number}",
                    },
                }
            },
        ]
    }

    lecture_schema = {
        "type": "dict",
        "required_keys": {
            "number": {"type": "integer"},
            "title": {"type": "string"},
        },
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "lectures": {"type": "list", "element_schema": lecture_schema}
        },
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'lectures': [{'number': 1, 'title': 'Lecture 1'},
                  {'number': 2, 'title': 'Lecture 2'}]}

References have some restrictions:

- ``__this__`` can't be used when ``in`` is a single value or a template, since
  there are no other parts to refer to.
- ``__previous__`` can only be used on an element of a list, and not on the
  first one. It also can't be used inside a function call's input, such as the
  body of ``list.loop``, since that input isn't a list.


.. _func-raw:

raw
~~~

Keeps its input as written: everything in it is data. ``${...}`` references are
not interpolated, and function calls (including ``__template__`` and ``__use__``)
are not evaluated, but kept as the dicts they are written as. The value is still
converted to the field's schema. Use it for values that must be taken
literally, such as a string containing ``${...}`` meant for another tool. The
result is the plain value, without the ``__raw__`` wrapper. For a value that
should be evaluated later, with its references filled in then, use
:ref:`__template__ <func-template>` instead.

**Input**: Any configuration. The input is returned as written, with nothing in it
interpolated or evaluated.

**Example**:

.. testcode:: python

    config = {
        "x": {"__raw__": "${y}"},
        "y": 4,
        "z": {"__raw__": {"__splice__": "y"}},
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {"type": "string"},
            "y": {"type": "integer"},
            "z": {"type": "any"},
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'x': '${y}', 'y': 4, 'z': {'__splice__': 'y'}}

Since nothing under ``__raw__`` is evaluated, it can't give a template field its
value: ``{"__raw__": {"__template__": ...}}`` there is a dict, not a template, and
is an error.

.. _func-resolve:

resolve
~~~~~~~

Resolves the input with a single pass of interpolation. A single pass is already
the default, so ``__resolve__`` only makes a difference inside
:ref:`__fully_resolve__ <func-fully-resolve>`, where it switches part of the
input back to a single pass. Inside ``__raw__`` it has no effect, since nothing
there is evaluated.

**Input**: Any configuration. The input is resolved with a single interpolation pass.

**Example**: below, ``template`` holds the string ``"hello ${name}"``. Inside
``__fully_resolve__``, ``filled_in`` is interpolated until it stops changing, so
``${name}`` is filled in too. ``as_written`` uses ``__resolve__``, so
``${template}`` is expanded once and the ``${name}`` it contains is kept.

.. testcode:: python

    config = {
        "name": "world",
        "template": {"__raw__": "hello ${name}"},
        "result": {
            "__fully_resolve__": {
                "filled_in": "${template}",
                "as_written": {"__resolve__": "${template}"},
            }
        },
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "name": {"type": "string"},
            "template": {"type": "string"},
            "result": {"type": "dict", "extra_keys_schema": {"type": "string"}},
        },
    }

    print(smartconfig.resolve(config, schema)["result"])

This produces:

.. testoutput:: python

    {'as_written': 'hello ${name}', 'filled_in': 'hello world'}

.. _func-fully-resolve:

fully_resolve
~~~~~~~~~~~~~

Resolves the input with repeated interpolation until the result stabilizes.
This is useful when referencing raw strings that themselves contain
interpolation syntax.

Compare with ``__resolve__``, which only performs a single pass. In the
example below, ``__fully_resolve__`` expands ``${template}`` to
``"hello ${name}"``, then expands ``${name}`` to ``"world"``, producing
``"hello world"``.

**Input**: Any configuration. The input is interpolated repeatedly until the string stops changing.

**Example**:

.. testcode:: python

    config = {
        "name": "world",
        "template": {"__raw__": "hello ${name}"},
        "result": {"__fully_resolve__": "${template}"}
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "name": {"type": "string"},
            "template": {"type": "string"},
            "result": {"type": "string"}
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'name': 'world', 'result': 'hello world', 'template': 'hello ${name}'}


.. _func-splice:

splice
~~~~~~

Copies a value from elsewhere in the configuration, or from a variable.

**Input**: A string keypath (e.g., ``"x.b"``). The value at that keypath is resolved and inserted at the splice location.

The keypath's first part is looked up as a name in ``${...}`` is: in the
local variables (from ``__let__``, ``__list.loop__`` and ``__list.filter__``),
then the configuration from its root, then the template parameters and global
variables. So ``__splice__`` can copy a dict or list held in a variable, which
``${...}`` can't insert, as in ``{"__splice__": "item"}`` in the body of a
``__list.loop__`` over a list of dicts.

**Example**:

.. testcode:: python

    config = {
        "x": {"a": 1, "b": [1, 2, 3]},
        "y": {"__splice__": "x.b"}
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {
                "type": "dict",
                "required_keys": {
                    "a": {"type": "integer"},
                    "b": {"type": "list", "element_schema": {"type": "integer"}}
                }
            },
            "y": {"type": "list", "element_schema": {"type": "integer"}}
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'x': {'a': 1, 'b': [1, 2, 3]}, 'y': [1, 2, 3]}

.. _func-template:

template
~~~~~~~~

Marks a value as a template: it is kept as written (``${...}`` references are
not interpolated and function calls are not evaluated) and resolves to a
:class:`smartconfig.types.Template`, which can be evaluated later with
:meth:`Template.evaluate <smartconfig.types.Template.evaluate>`, or copied elsewhere in
the configuration with :ref:`__use__ <func-use>`.

- On a field whose schema is a template schema, the ``Template`` gets that
  schema's inner schema and parameters. The field's value must be a
  ``__template__`` wrapper, or a function call that produces a template (such
  as ``__use__``, or an ``__if__`` that chooses between two ``__template__``
  values). See :ref:`template_fields_example`.
- On a field of type ``"any"``, it is a template that can be copied elsewhere
  with ``__use__``: the ``Template`` has schema ``{"type": "any"}`` and no
  parameters.
- On a field of any other type it is an error
  (:class:`exceptions.UnexpectedTemplateError <smartconfig.exceptions.UnexpectedTemplateError>`),
  since that field is evaluated now, inside a template or not. Inside a
  template, a wrapper on a template field makes a template inside the template
  (see :ref:`templates inside templates <nested_templates>`).

**Input**: Any configuration, kept as written.

**Example**:

.. testcode:: python

    config = {
        "service_template": {"__template__": {"host": "localhost", "port": "${port}"}},
        "port": 8080,
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "service_template": {"type": "any"},
            "port": {"type": "integer"},
        }
    }

    result = smartconfig.resolve(config, schema)
    print(result)
    print(result["service_template"].source)

This produces:

.. testoutput:: python

    {'port': 8080,
     'service_template': Template(at "service_template", parameters: none)}
    {'host': 'localhost', 'port': '${port}'}

The ``${port}`` reference is kept as written. Resolving the output a second time
produces the same result, since a ``Template`` passes through unchanged:

.. testcode:: python

    result2 = smartconfig.resolve(result, schema)
    assert result == result2

.. _func-use:

use
~~~

Copies a template from elsewhere, with optional overrides. The target must be a
template: a value written with :ref:`__template__ <func-template>` (on a field
of type ``"any"`` or on a template field), or a :class:`smartconfig.types.Template`
passed in from outside.

The target keypath is looked up exactly as a ``${...}`` reference would be:
first in the local variables (from ``__let__``), then in the configuration,
then in the global variables. So ``{"__use__": "a.b"}`` finds whatever
``${ a.b }`` would, including a template in a global variable.

**A copy is a paste.** ``__use__`` never evaluates the template. It copies the
template's value as written, merges in the overrides (also as written), and puts
the result where the ``__use__`` was, exactly as if you had typed it there.
Only the value is copied: the template's own schema and parameters are not, so
the copy can be pasted into a field of another type, or into a template field
with other parameters.

**Names in the copy refer to where it is pasted.** Since the copy behaves as if
it had been written at the destination, its ``${...}`` references are resolved
there. This is what lets one template be shared by many places, each filling it
in with its own values.

**The destination decides what happens next**, as it would for a value written
there by hand:

.. list-table::
   :widths: 30 70
   :header-rows: 1

   * - Destination
     - What happens to the copy
   * - An ordinary field (a string, a dict, ...)
     - It is resolved now, under that field's schema: ``${...}`` is
       interpolated and values are converted.
   * - A template field
     - It is kept as written, and becomes a :class:`smartconfig.types.Template` with
       that field's inner schema and parameters, evaluated later. A ``__use__``
       here takes the place of the ``__template__`` wrapper.
   * - Inside a template's value
     - It is kept as written, as part of the enclosing template's ``source``,
       and resolved when that template is evaluated. As the whole value of a
       template field inside a template, it would leave the field without its
       wrapper: write ``{"__template__": {"__use__": ...}}`` there (see
       :ref:`templates inside templates <nested_templates>`).

On a template field, or inside a template, the copy is made when the
configuration is resolved, so a template's ``source`` never depends on the rest
of the configuration. The copied value is checked like any template value.

**Input**: Either a string keypath (simple form) or a dictionary with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``template``
     - Yes
     - A string keypath pointing to the template to copy.
   * - ``overrides``
     - No
     - A dictionary that is deep-merged on top of the template contents before resolution.

**Example (simple)**:

A common pattern is to define a template containing ``${...}`` references.
When ``__use__`` copies the template, the references are resolved in the context
of the destination:

.. testcode:: python

    config = {
        "greeting_template": {"__template__": "Hello, ${name}!"},
        "name": "Alice",
        "message": {"__use__": "greeting_template"},
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "greeting_template": {"type": "any"},
            "name": {"type": "string"},
            "message": {"type": "string"},
        }
    }

    print(smartconfig.resolve(config, schema))

.. testoutput:: python

    {'greeting_template': Template(at "greeting_template", parameters: none),
     'message': 'Hello, Alice!',
     'name': 'Alice'}

Notice that the template itself remains wrapped (the ``${name}`` reference is
kept as written in the :class:`smartconfig.types.Template`), but the copy produced by
``__use__`` has ``${name}`` resolved to ``"Alice"``.

**Example (a template from a global variable)**:

A template can come from outside the configuration. Here, an application has
resolved a shared configuration earlier and passes its templates in as the
global variable ``vars``. The template refers to ``this.metadata.title``, which
is resolved in the configuration where it is pasted:

.. testcode:: python

    shared = smartconfig.resolve(
        {"heading": {"__template__": "Lecture: ${ this.metadata.title }"}},
        {"type": "dict", "required_keys": {"heading": {"type": "any"}}},
    )

    lecture = {
        "this": {
            "metadata": {
                "title": "Introduction",
                "heading": {"__use__": "vars.heading"},
            }
        }
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "this": {
                "type": "dict",
                "required_keys": {
                    "metadata": {
                        "type": "dict",
                        "required_keys": {
                            "title": {"type": "string"},
                            "heading": {"type": "string"},
                        },
                    }
                },
            }
        },
    }

    print(smartconfig.resolve(lecture, schema, global_variables={"vars": shared}))

.. testoutput:: python

    {'this': {'metadata': {'heading': 'Lecture: Introduction',
                           'title': 'Introduction'}}}

The copy is resolved with the destination's options (functions, converters,
and so on), not the ones the template was created with.

**Example (with overrides)**:

When the template is written as a dictionary (not as a function call that makes
one), ``__use__`` accepts an ``overrides`` key that is deep-merged on top of the
template as written, before anything in it is evaluated. This
lets you define shared defaults in one place and selectively override individual
fields at each use site:

.. testcode:: python

    config = {
        "defaults": {"__template__": {"host": "localhost", "port": 8080}},
        "server": {
            "__use__": {
                "template": "defaults",
                "overrides": {"port": 9090}
            }
        },
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "defaults": {"type": "any"},
            "server": {
                "type": "dict",
                "required_keys": {
                    "host": {"type": "string"},
                    "port": {"type": "integer"},
                }
            },
        }
    }

    print(smartconfig.resolve(config, schema))

.. testoutput:: python

    {'defaults': Template(at "defaults", parameters: none),
     'server': {'host': 'localhost', 'port': 9090}}

**Example (on a template field)**:

On a template field the copy is kept as written, overrides included, and
evaluated later with :meth:`Template.evaluate <smartconfig.types.Template.evaluate>`:

.. testcode:: python

    config = {
        "templates": {
            "page": {"__template__": {"title": "${ publication }", "points": "10"}}
        },
        "homework_page": {
            "__use__": {
                "template": "templates.page",
                "overrides": {"points": "${ publication.points }"},
            }
        },
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "templates": {"type": "any"},
            "homework_page": {
                "type": "template",
                "schema": {
                    "type": "dict",
                    "required_keys": {
                        "title": {"type": "string"},
                        "points": {"type": "integer"},
                    },
                },
                "parameters": ["publication"],
            },
        },
    }

    page = smartconfig.resolve(config, schema)["homework_page"]
    print(page.source)

.. testoutput:: python

    {'points': '${ publication.points }', 'title': '${ publication }'}


List Operations
---------------

.. _func-loop:

list.loop
~~~~~~~~~

Generates a list by iterating over a sequence and evaluating a body for each element.

**Input**: A dictionary with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``variable``
     - Yes
     - The name of the loop variable.
   * - ``over``
     - Yes
     - The list to iterate over.
   * - ``in``
     - Yes
     - The configuration to evaluate for each element. The loop variable is available for interpolation.

**Example**:

.. testcode:: python

    config = {
        "x": 3,
        "y": {"__list.loop__": {"variable": "i", "over": [1, 2, 3], "in": "${i * x}"}}
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {"type": "integer"},
            "y": {"type": "list", "element_schema": {"type": "integer"}}
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'x': 3, 'y': [3, 6, 9]}

.. _func-range:

list.range
~~~~~~~~~~

Generates a list of integers, similar to Python's ``range()``.

**Input**: A dictionary with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``start``
     - No
     - The start of the range (inclusive). Defaults to 0.
   * - ``stop``
     - Yes
     - The end of the range (exclusive).
   * - ``step``
     - No
     - The step between elements. Defaults to 1.

**Example**:

.. testcode:: python

    config = {
        "y": {"__list.range__": {"start": 0, "stop": 10, "step": 2}}
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "y": {"type": "list", "element_schema": {"type": "integer"}}
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'y': [0, 2, 4, 6, 8]}

.. _func-filter:

list.filter
~~~~~~~~~~~

Filters a list by evaluating a condition for each element.

**Input**: A dictionary with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``iterable``
     - Yes
     - The list to filter.
   * - ``variable``
     - Yes
     - The name of the variable assigned to each element.
   * - ``condition``
     - Yes
     - A boolean expression evaluated for each element. Elements for which the condition is true are kept.

**Example**:

.. testcode:: python

    config = {
        "__list.filter__": {
            "iterable": [1, 2, 3, 4, 5],
            "variable": "item",
            "condition": "${item % 2 == 0}"
        }
    }

    schema = {"type": "list", "element_schema": {"type": "integer"}}

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    [2, 4]

.. _func-zip:

list.zip
~~~~~~~~

Zips lists together, producing a list of lists. Like Python's ``zip``, the result
is as long as the shortest list.

**Input**: A non-empty list of lists. An empty list (``[]``) is an error.

**Example**:

.. testcode:: python

    config = {"__list.zip__": [[1, 2, 3], [4, 5, 6]]}

    schema = {
        "type": "list",
        "element_schema": {"type": "list", "element_schema": {"type": "integer"}}
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    [[1, 4], [2, 5], [3, 6]]

.. _func-concatenate:

list.concatenate
~~~~~~~~~~~~~~~~

Concatenates multiple lists into one.

**Input**: A non-empty list of lists. An empty list (``[]``) is an error.

**Example**:

.. testcode:: python

    config = {"x": {"__list.concatenate__": [[1, 2], [3, 4]]}}

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {"type": "list", "element_schema": {"type": "integer"}}
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'x': [1, 2, 3, 4]}


Dictionary Operations
---------------------

.. _func-update:

dict.update
~~~~~~~~~~~

Deep merges dictionaries, with later dictionaries taking precedence. Nested
dictionaries are merged recursively.

**Input**: A non-empty list of dictionaries. An empty list (``[]``) is an error.

**Example**:

.. testcode:: python

    config = {
        "x": {"__dict.update__": [{"a": {"foo": 1}}, {"a": {"bar": 2}}]}
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {
                "type": "dict",
                "required_keys": {
                    "a": {
                        "type": "dict",
                        "required_keys": {
                            "foo": {"type": "integer"},
                            "bar": {"type": "integer"}
                        }
                    }
                }
            }
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'x': {'a': {'bar': 2, 'foo': 1}}}

.. _func-update-shallow:

dict.update_shallow
~~~~~~~~~~~~~~~~~~~

Shallow merges dictionaries, with later dictionaries taking precedence. Unlike
``dict.update``, nested dictionaries are not merged recursively.

**Input**: A non-empty list of dictionaries. An empty list (``[]``) is an error.

**Example**:

.. testcode:: python

    config = {
        "x": {"__dict.update_shallow__": [{"a": 3, "b": 4}, {"b": 5}]}
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {
                "type": "dict",
                "required_keys": {
                    "a": {"type": "integer"},
                    "b": {"type": "integer"}
                }
            }
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'x': {'a': 3, 'b': 5}}

.. _func-dict-from-items:

dict.from_items
~~~~~~~~~~~~~~~

Creates a dictionary from a list of key-value pairs.

**Input**: A list of dictionaries, each with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``key``
     - Yes
     - The key for the dictionary entry.
   * - ``value``
     - Yes
     - The value for the dictionary entry.

**Example**:

.. testcode:: python

    config = {
        "__dict.from_items__": [
            {"key": "x", "value": 10},
            {"key": "y", "value": 20}
        ]
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {"type": "integer"},
            "y": {"type": "integer"}
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'x': 10, 'y': 20}


Datetime Operations
-------------------

A reference date may be a string in ISO format (``"2021-10-05"`` or
``"2021-10-05 23:59"``), a ``datetime.date`` or a ``datetime.datetime``. The
result is a date when nothing gives it a time: a date offset by whole days or
weeks, or the first weekday after a date, is a date, so ``"Due ${ due }"``
reads ``"Due 2021-10-08"``. A datetime reference, an offset in hours, minutes or
seconds, ``" at HH:MM"`` and ``datetime.at`` give a datetime. Like the
``datetime`` converter, the functions never assume a time of midnight: to put a
date-only result in a ``datetime`` field, give it a time, as in ``"3 days after
2021-10-05 at 23:59"`` or with ``datetime.at``.

.. _func-datetime-parse:

datetime.parse
~~~~~~~~~~~~~~

Parses a natural language date/datetime string.

**Input**: A string in one of the following forms:

- An ISO date or datetime: ``"2021-10-05"`` or ``"2021-10-05 23:59:10"``
- An offset: ``"3 days after 2021-10-05"`` or ``"3 days before 2021-10-05"``
  (multiple units can be comma-separated, e.g., ``"1 week, 2 days after
  2021-10-05"``; each unit may appear only once)
- A first-weekday: ``"first monday after 2021-09-14"`` or ``"first monday before
  2021-09-14"`` (multiple day names can be separated by commas, spaces or "or",
  e.g., ``"first monday, wednesday after 2021-09-14"`` or ``"first monday or
  wednesday after 2021-09-14"``). As with ``datetime.first``, the search is
  strict: the reference date itself is never the result, even if it falls on
  one of the given days.

Any form may end with ``" at HH:MM"`` or ``" at HH:MM:SS"`` to override the time
component; the hour may have one digit, as in ``" at 9:00"``. Matching is
case-insensitive, so ``"First Monday Before 2021-09-14"`` works too.

**Example**:

.. testcode:: python

    import datetime

    config = {
        "start": "2025-09-01",
        "first_tuesday": {"__datetime.parse__": "first tuesday after ${start}"},
        "later": {"__datetime.parse__": "1 week, 2 days after ${start}"},
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "start": {"type": "date"},
            "first_tuesday": {"type": "date"},
            "later": {"type": "date"},
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'first_tuesday': datetime.date(2025, 9, 2),
     'later': datetime.date(2025, 9, 10),
     'start': datetime.date(2025, 9, 1)}

.. _func-datetime-offset:

datetime.offset
~~~~~~~~~~~~~~~

Offsets a date or datetime by a given amount.

**Input**: A dictionary with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``before``
     - No
     - The reference date to offset backward from. Mutually exclusive with ``after``; exactly one must be provided.
   * - ``after``
     - No
     - The reference date to offset forward from. Mutually exclusive with ``before``; exactly one must be provided.
   * - ``by``
     - Yes
     - The offset amount. Either a string like ``"7 days"`` or ``"1 week, 2 days"`` (each unit may appear only once, so ``"1 day, 2 days"`` is an error), or a dictionary like ``{"weeks": 1, "days": 2}``. Valid units are ``weeks``, ``days``, ``hours``, ``minutes``, and ``seconds``.
   * - ``skip``
     - No
     - A list of dates to skip over. If the result lands on a skipped date, it advances in the same direction until a non-skipped date is found.

**Example**:

.. testcode:: python

    import datetime

    config = {
        "start": "2025-01-10",
        "one_week_later": {
            "__datetime.offset__": {
                "after": "${start}",
                "by": "1 week",
            }
        }
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "start": {"type": "date"},
            "one_week_later": {"type": "date"},
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'one_week_later': datetime.date(2025, 1, 17),
     'start': datetime.date(2025, 1, 10)}

.. _func-datetime-first:

datetime.first
~~~~~~~~~~~~~~

Finds the first occurrence of a given weekday before or after a reference date.
The search is strict: the reference date itself is never the result, so the
first Monday after a Monday is a week later.

**Input**: A dictionary with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``weekday``
     - Yes
     - A day name (e.g., ``"monday"``), or several: either a list of names (e.g., ``["monday", "friday"]``) or a string with the names separated by commas, spaces or "or" (e.g., ``"monday, friday"`` or ``"monday or friday"``). Names are case-insensitive.
   * - ``before``
     - No
     - The reference date to search backward from. Mutually exclusive with ``after``; exactly one must be provided.
   * - ``after``
     - No
     - The reference date to search forward from. Mutually exclusive with ``before``; exactly one must be provided.
   * - ``skip``
     - No
     - A list of dates to skip over. If the result lands on a skipped date, the search continues in the same direction.

**Example**:

.. testcode:: python

    import datetime

    config = {
        "start": "2025-09-01",
        "first_friday": {
            "__datetime.first__": {
                "weekday": "friday",
                "after": "${start}",
            }
        }
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "start": {"type": "date"},
            "first_friday": {"type": "date"},
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'first_friday': datetime.date(2025, 9, 5), 'start': datetime.date(2025, 9, 1)}

.. _func-datetime-at:

datetime.at
~~~~~~~~~~~

Combines a date (or datetime) with a time, producing a datetime.

**Input**: A dictionary with the following keys:

.. list-table::
   :widths: 15 10 75
   :header-rows: 1

   * - Key
     - Required
     - Description
   * - ``date``
     - Yes
     - The reference date or datetime.
   * - ``time``
     - Yes
     - A time string in ISO format (e.g., ``"23:59:00"``).

**Example**:

.. testcode:: python

    import datetime

    config = {
        "start": "2025-01-10",
        "deadline": {
            "__datetime.at__": {
                "date": "${start}",
                "time": "23:59:00",
            }
        }
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "start": {"type": "date"},
            "deadline": {"type": "datetime"},
        }
    }

    print(smartconfig.resolve(config, schema))

This produces:

.. testoutput:: python

    {'deadline': datetime.datetime(2025, 1, 10, 23, 59),
     'start': datetime.date(2025, 1, 10)}


Jinja2 Features
---------------

:func:`smartconfig.resolve` uses the Jinja2 template engine for interpolation.
This means that many Jinja2 features can be used within ``${...}`` expressions.

Ternary Operator
~~~~~~~~~~~~~~~~

Jinja2 supports inline conditionals:

.. testcode:: python

    config = {
        "x": 10,
        "y": 3,
        "z": "${ x if x > y else y }"
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {"type": "integer"},
            "y": {"type": "integer"},
            "z": {"type": "integer"}
        }
    }

    print(smartconfig.resolve(config, schema))

.. testoutput:: python

    {'x': 10, 'y': 3, 'z': 10}

Filters
~~~~~~~

Jinja2 filters transform values during interpolation. Built-in filters like
``capitalize``, ``lower``, and ``upper`` work as expected:

.. testcode:: python

    config = {
        "x": "hello",
        "y": "world",
        "z": "${ x | capitalize } ${ y | upper }"
    }

    schema = {
        "type": "dict",
        "required_keys": {
            "x": {"type": "string"},
            "y": {"type": "string"},
            "z": {"type": "string"}
        }
    }

    print(smartconfig.resolve(config, schema))

.. testoutput:: python

    {'x': 'hello', 'y': 'world', 'z': 'Hello WORLD'}

Custom filters can be provided via the ``filters`` keyword argument to
:func:`smartconfig.resolve`.
