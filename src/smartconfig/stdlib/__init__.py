"""Standard library of functions for smartconfig.

Each module is a namespace of functions, with a dictionary of them: ``list``
(``LIST_FUNCTIONS``), ``dict`` (``DICT_FUNCTIONS``) and ``datetime``
(``DATETIME_FUNCTIONS``). These three are in :data:`smartconfig.DEFAULT_FUNCTIONS`.
``python`` is not: it runs code from the configuration, so it must be passed to
:func:`smartconfig.resolve` explicitly to be used.

"""
