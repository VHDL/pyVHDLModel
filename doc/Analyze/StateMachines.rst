.. _ANALYZE/StateMachines:

State Machines
##############

:class:`~pyVHDLModel.Analysis.StateMachines.VHDLStateMachineExtractor` finds state machines in the processes of an
architecture. Each result is a :class:`~pyVHDLModel.Analysis.StateMachineModel.VHDLStateMachine`: a
:class:`pyTooling.StateMachine.StateMachine` with states and transitions, and with the state register, the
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
   :widths: 20 20 45 15

   * - Source
     - Destination
     - Condition
     - Implicit
   * - ``idle``
     - ``transfer``
     - ``start = '1'``
     - no
   * - ``idle``
     - ``idle``
     - ``start /= '1'``
     - yes
   * - ``transfer``
     - ``wait_ack``
     - always
     - no
   * - ``wait_ack``
     - ``done``
     - ``ack = '1' and last = '1'``
     - no
   * - ``wait_ack``
     - ``transfer``
     - ``ack = '1' and last /= '1'``
     - no
   * - ``wait_ack``
     - ``wait_ack``
     - ``ack /= '1'``
     - yes
   * - ``done``
     - ``idle``
     - always
     - no

An implicit transition keeps the state, because no other state is assigned. The next diagram shows the state machine
without them:

.. mermaid::

   stateDiagram-v2
     direction LR
     [*] --> idle:          rst_n = '0'
     idle --> transfer:     start = '1'
     transfer --> wait_ack
     wait_ack --> done:     ack = '1' and last = '1'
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

States are the literals of an enumerated type. Any other value rejects the signal. A port is no state register either.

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
transition, without the clock edge. Paths with the same source and destination are merged into one transition.
In the merged condition, a condition without influence is left out.

* The condition is ``None``, if the transition is always taken.
* Assigning no state, or the state register itself, keeps the state. This is an implicit transition
  (:attr:`Transition.IsImplicit <pyTooling.StateMachine.Transition.IsImplicit>`).
* A state assigned outside of the case statement, e.g. for an error, is a transition from every state.
* :attr:`VHDLTransition.Statements <pyVHDLModel.Analysis.StateMachineModel.VHDLTransition.Statements>` are the
  assignments of the destination. If the parser stores positions, they have the positions in the source file.

.. rubric:: Reset and Initial State

The first state assigned outside of the case statement under a condition, which isn't the clock edge, is the reset. It's
asynchronous, if it doesn't depend on the clock edge. The reset condition is false in all transitions, so it isn't
written in their conditions.

The initial state is the state assigned by the reset. Without a reset, it's the default value of the state register, or
the first literal of its enumerated type.


.. _ANALYZE/StateMachines/Warnings:

Warnings
********

What is missing in a found state machine is reported as a critical warning. Collect the warnings with a
:class:`~pyTooling.Warning.WarningCollector`, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is
raised.

:exc:`~pyVHDLModel.Warning.NotAStateValueWarning`
   A value assigned to the state register or the next-state signal isn't a state, e.g. a signal storing a return state.
   The transition is missing.
:exc:`~pyVHDLModel.Warning.UnsupportedStateMachineWarning`
   A part of the state machine isn't supported. The message says what is missing.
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

* with constants or literals as states,
* selected by if statements, e.g. ``if state = idle then``,
* selected by a matching case statement ``case? state is``,
* with the state in an element of a record or an array, and
* described by concurrent signal assignments.

The outputs assigned by the processes are not part of the state machine.

The conditions are simplified only, if a condition has no influence. Other Boolean simplifications aren't made.
