.. _ANALYZE/Paths:

Execution Paths
###############

A process with if and case statements can be executed in different ways. Each way is an *execution path*: some
conditions hold, and then the process assigns some values. :class:`~pyVHDLModel.Analysis.Paths.ExecutionPaths`
enumerates all execution paths of a process. No input values are needed: the process is executed symbolically.

The paths answer questions like these:

* Under which conditions does a process assign this signal, and which value?
* Which outputs have no value on some path, so they become a latch?
* Which transitions has a state machine? |br|
  |rarr| :ref:`ANALYZE/StateMachines`


.. _ANALYZE/Paths/Example:

Example
*******

.. code-block:: VHDL

   control: process(all)
   begin
     ready <= '0';
     if reset = '1' then
       next_mode <= stop;
     elsif start = '1' then
       next_mode <= run;
     end if;
     case mode is
       when stop | pause => ready <= '1';
       when others       => null;
     end case;
   end process;

The variable ``process`` is this process, a :class:`~pyVHDLModel.Concurrent.ProcessStatement`:

.. code-block:: Python

   from pyVHDLModel.Analysis.Paths import ExecutionPaths

   for path in ExecutionPaths(process).Paths:
     print(path)
   # reset = '1', mode = stop or mode = pause => ready <= '1', next_mode <= stop
   # reset /= '1', start = '1', mode = stop or mode = pause => ready <= '1', next_mode <= run
   # reset /= '1', start /= '1', mode = stop or mode = pause => ready <= '1'
   # reset = '1', mode /= stop and mode /= pause => ready <= '0', next_mode <= stop
   # reset /= '1', start = '1', mode /= stop and mode /= pause => ready <= '0', next_mode <= run
   # reset /= '1', start /= '1', mode /= stop and mode /= pause => ready <= '0'

Two paths don't assign ``next_mode``. In a combinational process, this is a latch.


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


.. _ANALYZE/Paths/Rules:

Rules
*****

* The last assignment to a target counts. An assignment to a whole object replaces the assignments to its parts.
* A conditional assignment ``s <= x when a else y;`` and a selected assignment ``with m select s <= ...`` have paths
  like an if statement and a case statement.
* A wait statement with a condition, e.g. ``wait until rising_edge(clk);``, adds its condition to the path.
* A delay is ignored: ``s <= '1' after 1 ns;`` assigns ``'1'``.
* Report and assertion statements are ignored.

.. rubric:: Contradictions

A path with conditions, which can't hold together, is dropped. Two case statements on the same signal select the same
alternative, because a signal keeps its value during one execution of the process:

.. code-block:: VHDL

   case mode is
     when stop   => a <= '0';
     when others => a <= '1';
   end case;
   case mode is
     when stop   => b <= '0';
     when others => b <= '1';
   end case;

These statements have two paths, not four. Conditions are not compared, if a variable in the condition is assigned
between them, or if the condition calls an impure function or reads a shared variable.


.. _ANALYZE/Paths/Limit:

Path Limit
**********

The number of paths grows fast: ten independent if statements have 1024 paths. The parameter ``pathLimit`` is the
maximum number of paths (default: 20000). If a process has more, :exc:`~pyVHDLModel.Warning.PathLimitWarning` is
reported. Then :attr:`~pyVHDLModel.Analysis.Paths.ExecutionPaths.Paths` is empty, and
:attr:`~pyVHDLModel.Analysis.Paths.ExecutionPaths.IsComplete` is ``False``.


.. _ANALYZE/Paths/Uninterpreted:

Uninterpreted Statements
************************

Some statements can't be interpreted. They are skipped, and each is reported once as
:exc:`~pyVHDLModel.Warning.UninterpretedStatementWarning`:

* Loops. The values assigned in a loop aren't known.
* Procedure calls. The signals and variables a procedure assigns are missing.
* Force and release assignments, waveforms with several elements, and aggregates as targets. The assigned values aren't
  known.
* Wait statements with a timeout, without a condition before the end of the process, or after another wait statement.

Both warnings are critical: collect them with a :class:`~pyTooling.Warning.WarningCollector`, otherwise
:exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.

.. code-block:: Python

   from pyTooling.Warning import WarningCollector

   with WarningCollector() as collector:
     paths = ExecutionPaths(process, pathLimit=4)

   print(paths.IsComplete)       # False
   for warning in collector:
     print(warning)              # Process 'control' has more than 4 execution paths.
