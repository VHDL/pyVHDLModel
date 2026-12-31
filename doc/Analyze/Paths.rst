.. _ANALYZE/Paths:

Execution Paths
###############

A process with if and case statements can be executed in different ways. Each way is an *execution path*: some
conditions hold, and then the process assigns some values. The module :mod:`pyVHDLModel.Analysis.Paths` contains the
data model of execution paths.


.. _ANALYZE/Paths/DataModel:

Data Model
**********

An :class:`~pyVHDLModel.Analysis.Paths.ExecutionPath` has:

:attr:`~pyVHDLModel.Analysis.Paths.ExecutionPath.Conditions`
   The conditions selecting the path, in source order.
:attr:`~pyVHDLModel.Analysis.Paths.ExecutionPath.Assignments`
   The last assignment to each target. The key is the target's VHDL text in lower case, e.g. ``ready`` or ``data(0)``.

There are two classes of conditions:

:class:`~pyVHDLModel.Analysis.Paths.ExpressionCondition`
   The condition of an if statement, of a wait statement, or of a conditional assignment.
:class:`~pyVHDLModel.Analysis.Paths.ChoiceCondition`
   The choices of a case statement or of a selected assignment.

A condition is *negated* (:attr:`~pyVHDLModel.Analysis.Paths.PathCondition.IsNegated`), if the path is taken, because
the written condition doesn't hold: e.g. in the else branch of an if statement, or for the choice ``others``. The method
:meth:`~pyVHDLModel.Analysis.Paths.PathCondition.ToExpression` converts a condition to an expression, which is true on
the path:

.. list-table::
   :header-rows: 1
   :widths: 40 30 30

   * - VHDL
     - Condition
     - Negated condition
   * - ``if a = '1' then``
     - ``a = '1'``
     - ``a /= '1'``
   * - ``if a = '1' and b = '1' then``
     - ``a = '1' and b = '1'``
     - ``not (a = '1' and b = '1')``
   * - ``case mode is when stop | pause =>``
     - ``mode = stop or mode = pause``
     - ``mode /= stop and mode /= pause``
   * - ``case mode is when stop to pause =>``
     - ``mode >= stop and mode <= pause``
     - ``mode < stop or mode > pause``
   * - ``case? mode is when "1-" =>``
     - ``mode ?= "1-"``
     - ``mode ?/= "1-"``

A :class:`~pyVHDLModel.Analysis.Paths.PathAssignment` has the assignment statement, the target, the assigned value, and
the conditions enclosing the statement. The value is an expression of the language model, or ``None``, if it isn't
known.
