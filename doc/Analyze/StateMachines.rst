.. _ANALYZE/StateMachines:

State Machines
##############

:class:`~pyVHDLModel.Analysis.StateMachines.VHDLStateMachineExtractor` finds state machines in the processes of an
architecture. Each result is a :class:`~pyVHDLModel.Analysis.StateMachineModel.VHDLStateMachine`: a
:class:`pyTooling.StateMachine.StateMachine` with states, transitions and actions, and with the state register, the
clock and the reset. So all features of :mod:`pyTooling.StateMachine` can be used, e.g. finding unreachable states.

Names, conditions and values are kept as written in the VHDL source file. The extraction reads the language model. It
needs neither elaboration nor synthesis.


.. _ANALYZE/StateMachines/Example:

Example
*******

This state machine controls a DMA transfer. It's described in two processes: a state register with an asynchronous
reset, and the next-state logic with the outputs.

.. code-block:: VHDL

   entity dma_control is
     port (
       clk, rst_n         : in  bit;
       start, ack, last   : in  bit;
       req, busy, irq     : out bit
     );
   end entity;

   architecture rtl of dma_control is
     type t_state is (idle, transfer, wait_ack, done);
     signal state, next_state : t_state;
   begin
     reg: process(clk, rst_n)
     begin
       if rst_n = '0' then
         state <= idle;
       elsif rising_edge(clk) then
         state <= next_state;
       end if;
     end process;

     comb: process(all)
     begin
       next_state <= state;
       req        <= '0';
       busy       <= '1';
       irq        <= '0';
       case state is
         when idle =>
           busy <= '0';
           if start = '1' then
             next_state <= transfer;
           end if;
         when transfer =>
           req        <= '1';
           next_state <= wait_ack;
         when wait_ack =>
           if ack = '1' then
             if last = '1' then
               irq        <= '1';
               next_state <= done;
             else
               next_state <= transfer;
             end if;
           end if;
         when done =>
           next_state <= idle;
       end case;
     end process;
   end architecture;

The variable ``document`` contains this file, e.g. read by ``pyGHDL.dom`` (:ref:`GETTINGSTARTED/GHDLAsParser`):

.. code-block:: Python

   from pyVHDLModel.Analysis.StateMachines import VHDLStateMachineExtractor

   extractor = VHDLStateMachineExtractor()
   for machine in extractor.ExtractDocument(document):
     print(machine.StateSignal, machine.NextStateSignal)  # state next_state
     print(machine.Clock)                                 # rising_edge(clk)
     print(machine.Reset, machine.IsAsyncReset)           # rst_n = '0' True
     print(machine.InitialState.ID)                       # idle

     for transition in machine.Transitions:
       print(transition.Source.ID, transition.Destination.ID, transition.Condition, transition.IsImplicit)

The transitions of this state machine:

.. list-table::
   :header-rows: 1
   :widths: 15 15 35 20 15

   * - Source
     - Destination
     - Condition
     - Mealy actions
     - Implicit
   * - ``idle``
     - ``transfer``
     - ``start = '1'``
     -
     - no
   * - ``idle``
     - ``idle``
     - ``start /= '1'``
     -
     - yes
   * - ``transfer``
     - ``wait_ack``
     - always
     -
     - no
   * - ``wait_ack``
     - ``done``
     - ``ack = '1' and last = '1'``
     - ``irq <= '1'``
     - no
   * - ``wait_ack``
     - ``transfer``
     - ``ack = '1' and last /= '1'``
     -
     - no
   * - ``wait_ack``
     - ``wait_ack``
     - ``ack /= '1'``
     -
     - yes
   * - ``done``
     - ``idle``
     - always
     -
     - no

An implicit transition keeps the state, because no other state is assigned. The next diagram shows the state machine
without them, and with the Moore actions in the states:

.. mermaid::

   stateDiagram-v2
     direction LR
     idle:     idle<br/>busy <= '0'
     transfer: transfer<br/>req <= '1'
     wait_ack: wait_ack
     done:     done

     [*] --> idle:          rst_n = '0'
     idle --> transfer:     start = '1'
     transfer --> wait_ack
     wait_ack --> done:     ack = '1' and last = '1'<br/>/ irq <= '1'
     wait_ack --> transfer: ack = '1' and last /= '1'
     done --> idle


.. _ANALYZE/StateMachines/Usage:

Usage
*****

:meth:`~pyVHDLModel.Analysis.StateMachines.VHDLStateMachineExtractor.ExtractDocument`
   Extract the state machines of all architectures in a document.
:meth:`~pyVHDLModel.Analysis.StateMachines.VHDLStateMachineExtractor.ExtractDesign`
   Extract the state machines of all documents in a design.
:meth:`~pyVHDLModel.Analysis.StateMachines.VHDLStateMachineExtractor.Extract`
   Extract the state machines of a single architecture.

A document can be used without :meth:`Design.Analyze <pyVHDLModel.Design.Analyze>`, if its architectures declare the
states themselves. If a type or a constant is declared in a package, analyze the design first: then the names imported
by use clauses are found.

The constructor has these options:

.. list-table::
   :header-rows: 1
   :widths: 20 20 60

   * - Option
     - Default
     - Description
   * - ``pathLimit``
     - ``20000``
     - Maximum number of execution paths of a process (:ref:`ANALYZE/Paths/Limit`).
   * - ``markers``
     - ``MARKERS``
     - Attributes marking state registers (:ref:`ANALYZE/StateMachines/Markers`).
   * - ``heuristics``
     - ``True``
     - ``False``: only marked signals are examined.


.. _ANALYZE/StateMachines/Detection:

Detection
*********

A signal or variable is a state register, if:

1. a case statement selects its alternatives by it, |br|
   e.g. ``case state is``,
2. it's assigned under a clock edge: ``rising_edge(clk)``, ``falling_edge(clk)``, ``clk'event and clk = '1'``, or a wait
   statement ``wait until ...`` with one of them or with ``clk = '1'``, and
3. every value assigned to it is a state, the signal itself, or a next-state signal. |br|
   A next-state signal is assigned states in a process with a case statement on the state register.

States are:

* the literals of an enumerated type, or
* the constants, bit patterns and integers, which the processes compare with or assign to the state register. The value
  of a constant is the encoding of the state (:attr:`State.Value <pyTooling.StateMachine.State.Value>`).

Any other value rejects the signal: a counter ``count <= count + 1`` or a registered input isn't a state register. A
port is no state register either, unless it's marked.

These coding styles are supported:

* one, two or three processes,
* the next state as a signal or as a variable,
* a synchronous or an asynchronous reset, before or after the case statement,
* a default value for the next state before the case statement,
* a clock enable, and
* processes in block and generate statements.


.. _ANALYZE/StateMachines/Transitions:

Transitions
***********

Each execution path (:ref:`ANALYZE/Paths`) selecting a state is a transition from this state. The value assigned to the
state register or to the next-state signal is the destination. The other conditions of the path are the condition of the
transition, without the clock edge. Paths with the same source, destination and actions are merged into one transition.
In the merged condition, a condition without influence is left out.

* The condition is ``None``, if the transition is always taken.
* Assigning no state, or the state register itself, keeps the state. This is an implicit transition
  (:attr:`Transition.IsImplicit <pyTooling.StateMachine.Transition.IsImplicit>`), unless it has actions.
* A state assigned outside of the case statement, e.g. for an error, is a transition from every state.
* :attr:`VHDLTransition.Statements <pyVHDLModel.Analysis.StateMachineModel.VHDLTransition.Statements>` are the
  assignments of the destination. If the parser stores positions, they have the positions in the source file.

.. rubric:: Reset and Initial State

The first state assigned outside of the case statement under a condition, which isn't the clock edge, is the reset. It's
asynchronous, if it doesn't depend on the clock edge. The reset condition is false in all transitions, so it isn't
written in their conditions.

The initial state is the state assigned by the reset. Without a reset, it's the default value of the state register, or
the first literal of its enumerated type.


.. _ANALYZE/StateMachines/Actions:

Actions
*******

Actions are the assignments to other signals in the alternative of a state. Default values assigned before the case
statement are no actions.

Moore actions
   If a combinational process assigns an output the same value on all paths of a state, it's an action of the state.
Mealy actions
   Otherwise, it's an action of the transitions assigning it.

The outputs of a clocked process are registered. They change with the next clock edge, so they are actions of the
transitions.


.. _ANALYZE/StateMachines/Markers:

Markers
*******

An attribute can mark a state register. Then no guess is needed:

.. code-block:: VHDL

   attribute fsm_state : boolean;
   attribute fsm_state of phase : signal is true;     -- a state register
   attribute fsm_encoding : string;
   attribute fsm_encoding of mode : signal is "none"; -- not a state register

The default markers are in :data:`~pyVHDLModel.Analysis.StateMachines.MARKERS`:

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * - Attribute
     - Used by
     - Not a state register
   * - ``fsm_state``
     - your own attribute of type ``boolean``
     - ``false``
   * - ``fsm_encoding``
     - Vivado, Yosys
     - ``"none"``
   * - ``syn_encoding``
     - Synplify
     - ``"none"``

The rules for a marked signal are more relaxed:

* It can be a port.
* It can be selected by if statements, e.g. ``if state = idle then``.
* A value, which isn't a state, is reported as a warning. It doesn't reject the state register.

``others`` and ``all`` in an attribute specification are supported, too (:ref:`ANALYZE/Attributes/Rules`).

The attribute is available as :attr:`VHDLStateMachine.Marker
<pyVHDLModel.Analysis.StateMachineModel.VHDLStateMachine.Marker>`, and all attributes specified for the state register
as :attr:`VHDLStateMachine.Attributes <pyVHDLModel.Analysis.StateMachineModel.VHDLStateMachine.Attributes>`.

Other markers are passed as a dictionary. Each function gets the value as VHDL text. It returns ``True`` for a state
register, ``False`` for another signal, and ``None`` for no decision:

.. code-block:: Python

   from pyVHDLModel.Analysis.StateMachines import MARKERS

   markers = MARKERS.copy()
   markers["is_fsm"] = lambda value: value == "true"
   extractor = VHDLStateMachineExtractor(markers=markers, heuristics=False)


.. _ANALYZE/StateMachines/Warnings:

Warnings
********

What is missing in a found state machine is reported as a critical warning. Collect the warnings with a
:class:`~pyTooling.Warning.WarningCollector`, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is
raised.

:exc:`~pyVHDLModel.Warning.StateMachineNotFoundWarning`
   A signal is marked as a state register, but no state machine is found.
:exc:`~pyVHDLModel.Warning.NotAStateValueWarning`
   A value assigned to the state register or the next-state signal isn't a state, e.g. a signal storing a return state.
   The transition is missing.
:exc:`~pyVHDLModel.Warning.UnsupportedStateMachineWarning`
   A part of the state machine isn't supported. The message says what is missing, e.g. an output of a separate process,
   which also depends on an input.
:exc:`~pyVHDLModel.Warning.PathLimitWarning`
   A process has too many execution paths (:ref:`ANALYZE/Paths/Limit`).
:exc:`~pyVHDLModel.Warning.UninterpretedStatementWarning`
   A statement in a process of the state machine can't be interpreted, e.g. a loop (:ref:`ANALYZE/Paths/Uninterpreted`).

.. code-block:: Python

   from pyTooling.Warning import WarningCollector

   with WarningCollector() as collector:
     machines = VHDLStateMachineExtractor().ExtractDocument(document)

   for warning in collector:
     print(warning)


.. _ANALYZE/StateMachines/Limits:

Limits
******

These state machines aren't found:

* selected by if statements, e.g. ``if state = idle then``, unless the state register is marked,
* with the state in an element of a record or an array; for a record element, a warning is reported,
* selected by a matching case statement ``case? state is``; a warning is reported,
* one-hot encoded with a test per bit, e.g. ``if state(0) = '1' then``, and
* described by concurrent signal assignments.

The conditions are simplified only, if a condition has no influence. Other Boolean simplifications aren't made.
