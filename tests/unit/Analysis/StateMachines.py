# ==================================================================================================================== #
#             __     ___   _ ____  _     __  __           _      _                                                     #
#   _ __  _   \ \   / / | | |  _ \| |   |  \/  | ___   __| | ___| |                                                    #
#  | '_ \| | | \ \ / /| |_| | | | | |   | |\/| |/ _ \ / _` |/ _ \ |                                                    #
#  | |_) | |_| |\ V / |  _  | |_| | |___| |  | | (_) | (_| |  __/ |                                                    #
#  | .__/ \__, | \_/  |_| |_|____/|_____|_|  |_|\___/ \__,_|\___|_|                                                    #
#  |_|    |___/                                                                                                        #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
"""Tests for the extraction of state machines: states, transitions, reset and warnings."""
from pathlib                                import Path

from pyTooling.Testing                      import Testcase
from pyTooling.Warning                      import UnhandledCriticalWarningError, WarningCollector

from pyVHDLModel                            import Design, Document
from pyVHDLModel.Analysis.StateMachineModel import VHDLStateMachine, VHDLTransition
from pyVHDLModel.Analysis.StateMachines     import VHDLStateMachineExtractor
from pyVHDLModel.Base                       import Direction, Mode, SimpleRange, WaveformElement
from pyVHDLModel.Concurrent                 import ConcurrentBlockStatement, ProcessStatement
from pyVHDLModel.DesignUnit                 import Architecture, Entity, Package, UseClause
from pyVHDLModel.Expression                 import AdditionExpression, AndExpression, EnumerationLiteral, IntegerLiteral
from pyVHDLModel.Interface                  import PortSimpleSignalInterfaceItem
from pyVHDLModel.Name                       import AllName, SelectedName, SimpleName
from pyVHDLModel.Object                     import Signal
from pyVHDLModel.Sequential                 import ForLoopStatement, RangedChoice, SequentialSimpleSignalAssignment, \
                                                   SequentialVariableAssignment, WaitStatement
from pyVHDLModel.Symbol                     import AllPackageMembersReferenceSymbol
from pyVHDLModel.Type                       import EnumeratedType
from pyVHDLModel.Warning                    import NotAStateValueWarning, PathLimitWarning, \
                                                   UninterpretedStatementWarning, UnsupportedStateMachineWarning

from tests.unit                             import _entitySymbol, _signal, _signalSymbol, _subtypeSymbol, _variable, \
                                                   _variableSymbol
from tests.unit.Analysis                    import _assign, _case, _clocked, _equal, _if, _name


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _type(*literals: str) -> EnumeratedType:
	"""``type T is (<literals>);``"""
	return EnumeratedType("T", [EnumerationLiteral(literal) for literal in literals])


class ExtractionTestcase(Testcase):
	"""Base-class of the testcases extracting state machines from an architecture ``rtl`` of an entity ``e``."""

	_PORTS = ("clk", "rst", "a", "b", "c")  #: Input ports of the entity.

	def _document(self, declaredItems, *statements, entityItems=(), outputs=("y", "z")) -> Document:
		"""A document with the entity and the architecture. A list of sequential statements becomes a process."""
		entity =       Entity("e", portItems=[
			*(PortSimpleSignalInterfaceItem((name, ), Mode.In, _subtypeSymbol("bit")) for name in self._PORTS),
			*(PortSimpleSignalInterfaceItem((name, ), Mode.Out, _subtypeSymbol("bit")) for name in outputs)
		], declaredItems=entityItems)
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=declaredItems, statements=[
			ProcessStatement(f"p{index}", statements=statement) if isinstance(statement, list) else statement
			for index, statement in enumerate(statements)
		])
		document =     Document(Path("e.vhdl"))
		document.AddDesignUnit(entity)
		document.AddDesignUnit(architecture)

		return document

	def _extract(self, declaredItems, *statements, **kwargs) -> tuple[VHDLStateMachine, ...]:
		"""The state machines of a document (:meth:`_document`), extracted without a warning."""
		with WarningCollector() as collector:
			machines = VHDLStateMachineExtractor().ExtractDocument(self._document(declaredItems, *statements, **kwargs))

		self.assertListEqual([], collector.Warnings)
		return machines

	def _warnings(self, warningType, declaredItems, *statements, **kwargs) -> tuple:
		"""The state machines of a document (:meth:`_document`) and the only warning."""
		with WarningCollector() as collector:
			machines = VHDLStateMachineExtractor().ExtractDocument(self._document(declaredItems, *statements, **kwargs))

		self.assertListEqual([warningType], [warning.__class__ for warning in collector.Warnings])
		return machines, collector.Warnings[0]

	def _transitions(self, machine: VHDLStateMachine, implicit: bool = False) -> list[str]:
		"""The transitions as text: ``S0 -> S1: a = '1' / y <= '1'``."""
		return [
			f"{transition.Source.ID} -> {transition.Destination.ID}: {transition.Condition}"
			+ "".join(f" / {action.Target} <= {action.Value}" for action in transition.Actions)
			for transition in machine.Transitions if transition.IsImplicit is implicit
		]


class States(ExtractionTestcase):
	"""One process with an enumerated type: states, transitions, clock and initial state."""

	def test_OneProcess(self) -> None:
		"""A receiver: a state is reached through ``others`` only."""
		change = _assign("s", "Idle")
		signal = _signal("s", "T")
		reset =  _if(
			_equal("rst"), [change],
			otherwise=[_case("s",
				(("Idle", ), [_if(_equal("a"), [_assign("s", "Data")])]),
				(("Data", ), [_if(_equal("b"), [
					_if(_equal("a"), [_assign("s", "Idle")], otherwise=[_assign("s", "Error")])
				])]),
				((None, [_if(_equal("a"), [_assign("s", "Idle")])]))
			)]
		)
		document =   self._document([_type("Idle", "Data", "Error"), signal], [_clocked(reset)])
		machine, =   VHDLStateMachineExtractor().ExtractDocument(document)
		transition = machine.Transitions[0]

		self.assertIsInstance(machine, VHDLStateMachine)
		self.assertEqual("s", machine.Name)
		self.assertEqual("s", machine.StateSignal)
		self.assertIsNone(machine.NextStateSignal)
		self.assertIs(signal, machine.Declaration)
		self.assertIs(document.Architectures["e"]["rtl"], machine.Architecture)
		self.assertEqual("rising_edge(clk)", machine.Clock)
		self.assertEqual("rst = '1'", machine.Reset)
		self.assertFalse(machine.IsAsyncReset)
		self.assertIsNone(machine.Marker)
		self.assertTupleEqual((), machine.Attributes)

		self.assertListEqual(["Idle", "Data", "Error"], [state.ID for state in machine.States])
		self.assertListEqual([None, None, None], [state.Value for state in machine.States])
		self.assertEqual("Idle", machine.InitialState.ID)
		self.assertListEqual([
			"Idle -> Data: a = '1'",
			"Data -> Idle: b = '1' and a = '1'",
			"Data -> Error: b = '1' and a /= '1'",
			"Error -> Idle: a = '1'"
		], self._transitions(machine))
		self.assertListEqual([
			"Idle -> Idle: a /= '1'",
			"Data -> Data: b /= '1'",
			"Error -> Error: a /= '1'"
		], self._transitions(machine, implicit=True))
		self.assertTupleEqual(("a", "b"), machine.Inputs)
		self.assertTupleEqual((), machine.Outputs)

		self.assertIsInstance(transition, VHDLTransition)
		self.assertTupleEqual(
			(reset.ElseBranch.Statements[0].Cases[0].Statements[0].IfBranch.Statements[0], ), transition.Statements
		)
		self.assertTupleEqual((), machine.Transitions[1].Statements)

	def test_TwoProcesses(self) -> None:
		"""A state register with an asynchronous reset, and the next-state logic. ``n <= s;`` keeps the state."""
		machine, = self._extract(
			[_type("S0", "S1", "S2"), Signal(("s", "Nxt"), _subtypeSymbol("T"))],
			[_if(_equal("rst", "0"), [_assign("s", "S1")], (_clocked().IfBranch.Condition, [_assign("s", "nxt")]))],
			[_assign("nxt", "s"), _case("s",
				(("S0", ), [_if(_equal("a"), [_assign("nxt", "S1")])]),
				(("S1", "S2"), [_assign("nxt", "S0")])
			)]
		)

		self.assertEqual("Nxt", machine.NextStateSignal)
		self.assertEqual("rst = '0'", machine.Reset)
		self.assertTrue(machine.IsAsyncReset)
		self.assertEqual("S1", machine.InitialState.ID)
		self.assertListEqual(["S0 -> S1: a = '1'", "S1 -> S0: None", "S2 -> S0: None"], self._transitions(machine))
		self.assertListEqual(["S0 -> S0: a /= '1'"], self._transitions(machine, implicit=True))

	def test_VariableNextState(self) -> None:
		"""The next state is a variable of the clocked process, assigned to the state register at the end."""
		def assign(value: str) -> SequentialVariableAssignment:
			"""``n := <value>;``"""
			return SequentialVariableAssignment(_variableSymbol("n"), _name(value))

		process =  ProcessStatement(declaredItems=[_variable("n", "T")], statements=[_clocked(
			assign("s"),
			_case("s", (("S0", ), [_if(_equal("a"), [assign("S1")])]), (("S1", ), [assign("S0")])),
			_assign("s", "n")
		)])
		machine, = self._extract([_type("S0", "S1"), _signal("s", "T")], process)

		self.assertEqual("n", machine.NextStateSignal)
		self.assertListEqual(["S0 -> S1: a = '1'", "S1 -> S0: None"], self._transitions(machine))

	def test_InitialValue(self) -> None:
		"""Without a reset, the default value is the initial state, else the first literal of the type."""
		process = lambda: [_clocked(_case("s", (("S0", ), [_assign("s", "S1")]), (("S1", ), [_assign("s", "S0")])))]

		machine, = self._extract([_type("S0", "S1"), Signal(("s", ), _subtypeSymbol("T"), _name("S1"))], process())
		self.assertEqual("S1", machine.InitialState.ID)

		machine, = self._extract([_type("S0", "S1"), _signal("s", "T")], process())
		self.assertEqual("S0", machine.InitialState.ID)

	def test_Wait(self) -> None:
		"""``wait until clk = '1';`` in a process of a block statement."""
		process =  ProcessStatement(statements=[
			WaitStatement(condition=_equal("clk")),
			_case("s", (("S0", ), [_assign("s", "S1")]), (("S1", ), [_assign("s", "S0")]))
		])
		machine, = self._extract([_type("S0", "S1")], ConcurrentBlockStatement("blk", declaredItems=[
			_signal("s", "T")
		], statements=[process]))

		self.assertEqual("clk = '1'", machine.Clock)
		self.assertListEqual(["S0 -> S1: None", "S1 -> S0: None"], self._transitions(machine))

	def test_Order(self) -> None:
		"""State machines are returned in the order of their case statements."""
		def process(state: str) -> list:
			"""A process toggling between two states."""
			return [_clocked(_case(state, (("S0", ), [_assign(state, "S1")]), (("S1", ), [_assign(state, "S0")])))]

		machines = self._extract([_type("S0", "S1"), Signal(("s", "u"), _subtypeSymbol("T"))], process("u"), process("s"))

		self.assertListEqual(["u", "s"], [machine.Name for machine in machines])


class Conditions(ExtractionTestcase):
	"""Conditions of transitions and of the reset."""

	def _machine(self, *statements) -> VHDLStateMachine:
		"""The state machine of a clocked process with these statements, and the states ``S0`` to ``S2``."""
		machine, = self._extract([_type("S0", "S1", "S2"), _signal("s", "T")], [_clocked(*statements)])
		return machine

	def _toggle(self):
		"""A case statement, which toggles between two states, if ``a`` is set."""
		return _case("s",
			(("S0", ), [_if(_equal("a"), [_assign("s", "S1")])]),
			(("S1", ), [_if(_equal("a"), [_assign("s", "S0")])]),
			(None, [])
		)

	def test_ResetAtEnd(self) -> None:
		"""``if rst = '1' then s <= S2; end if;`` after the case statement."""
		machine = self._machine(self._toggle(), _if(_equal("rst"), [_assign("s", "S2")]))

		self.assertEqual("rst = '1'", machine.Reset)
		self.assertEqual("S2", machine.InitialState.ID)
		self.assertListEqual(["S0 -> S1: a = '1'", "S1 -> S0: a = '1'"], self._transitions(machine))

	def test_AllStates(self) -> None:
		"""A further assignment outside of the case statement is a transition of every state."""
		machine = self._machine(_if(
			_equal("rst"), [_assign("s", "S0")], (_equal("b"), [_assign("s", "S2")]), otherwise=[self._toggle()]
		))

		self.assertEqual("rst = '1'", machine.Reset)
		self.assertListEqual([
			"S0 -> S2: b = '1'",
			"S0 -> S1: b /= '1' and a = '1'",
			"S1 -> S2: b = '1'",
			"S1 -> S0: b /= '1' and a = '1'",
			"S2 -> S2: b = '1'"
		], self._transitions(machine))

	def test_DefaultNextState(self) -> None:
		"""``s <= S2;`` before the case statement is no reset."""
		machine = self._machine(_assign("s", "S2"), self._toggle())

		self.assertIsNone(machine.Reset)
		self.assertListEqual([
			"S0 -> S1: a = '1'",
			"S0 -> S2: a /= '1'",
			"S1 -> S0: a = '1'",
			"S1 -> S2: a /= '1'",
			"S2 -> S2: None"
		], self._transitions(machine))

	def test_ClockEnable(self) -> None:
		"""``if rising_edge(clk) and b = '1' then``: the clock enable is a condition of each transition."""
		enable =   AndExpression(_clocked().IfBranch.Condition, _equal("b"))
		machine, = self._extract([_type("S0", "S1"), _signal("s", "T")], [_if(enable, [self._toggle()])])

		self.assertEqual("rising_edge(clk)", machine.Clock)
		self.assertListEqual(["S0 -> S1: b = '1' and a = '1'", "S1 -> S0: b = '1' and a = '1'"], self._transitions(machine))

	def test_EnableOfRegister(self) -> None:
		"""``if b = '1' then s <= n; end if;`` in the process of the state register."""
		machine, = self._extract(
			[_type("S0", "S1"), Signal(("s", "n"), _subtypeSymbol("T"))],
			[_clocked(_if(_equal("rst"), [_assign("s", "S0")], (_equal("b"), [_assign("s", "n")])))],
			[_assign("n", "s"), _case("s",
				(("S0", ), [_if(_equal("a"), [_assign("n", "S1")])]), (("S1", ), [_assign("n", "S0")])
			)]
		)

		self.assertListEqual(["S0 -> S1: b = '1' and a = '1'", "S1 -> S0: b = '1'"], self._transitions(machine))
		self.assertTupleEqual(("b", "a"), machine.Inputs)

	def test_Merge(self) -> None:
		"""Paths with the same source and destination are merged. An independent if statement has no influence."""
		machine = self._machine(_case("s",
			(("S0", ), [_if(
				_equal("a"), [_assign("s", "S1")], (_equal("b"), [_assign("s", "S2")]), otherwise=[_assign("s", "S1")]
			)]),
			(None, [_assign("s", "S0")])
		), _if(_equal("c"), []))

		self.assertListEqual([
			"S0 -> S1: a = '1' or (a /= '1' and b /= '1')",
			"S0 -> S2: a /= '1' and b = '1'",
			"S1 -> S0: None",
			"S2 -> S0: None"
		], self._transitions(machine))

	def test_StateInCondition(self) -> None:
		"""``when S0 | S1 => if s = S0 then``: the condition selects the source state."""
		machine = self._machine(_case("s",
			(("S0", "S1"), [_if(_equal("s", "S0"), [_assign("s", "S1")], otherwise=[_assign("s", "S2")])]),
			(None, [_assign("s", "S0")])
		))

		self.assertListEqual(["S0 -> S1: None", "S1 -> S2: None", "S2 -> S0: None"], self._transitions(machine))


class Rejected(ExtractionTestcase):
	"""Signals, which aren't state registers."""

	def test_Multiplexer(self) -> None:
		"""The selector is an input port."""
		self.assertTupleEqual((), self._extract(
			[], [_case("a", (("0", ), [_assign("y", "b")]), (None, [_assign("y", "c")]))]
		))

	def test_Counter(self) -> None:
		"""The next value is computed."""
		increment = SequentialSimpleSignalAssignment(_signalSymbol("s"), [
			WaveformElement(AdditionExpression(_name("s"), IntegerLiteral(1)))
		])

		self.assertTupleEqual((), self._extract(
			[_signal("s", "natural")], [_clocked(increment, _case("s", (("S0", ), [_assign("y", "1")]), (None, [])))]
		))

	def test_NoRegister(self) -> None:
		"""The selector isn't assigned under a clock edge."""
		self.assertTupleEqual((), self._extract(
			[_type("S0", "S1"), _signal("s", "T")],
			[_case("s", (("S0", ), [_assign("s", "S1")]), (None, [_assign("s", "S0")]))]
		))

	def test_Data(self) -> None:
		"""An operation code is registered: its next value is data."""
		self.assertTupleEqual((), self._extract(
			[_signal("op", "bit_vector"), _signal("data", "bit_vector")],
			[_clocked(_assign("op", "data"), _case("op", (("A", ), [_assign("y", "1")]), (None, [])))]
		))

	def test_NoTransition(self) -> None:
		"""Nothing but the reset assigns the signal."""
		self.assertTupleEqual((), self._extract([_type("S0", "S1"), _signal("s", "T")], [_clocked(
			_if(_equal("rst"), [_assign("s", "S0")], otherwise=[_case("s", (("S0", ), [_assign("y", "1")]), (None, []))])
		)]))


class Warnings(ExtractionTestcase):
	"""What isn't supported is reported."""

	def _toggle(self, *statements, **kwargs) -> tuple:
		"""Declarations and a clocked process toggling between two states. The statements are added to state ``S0``."""
		return [_type("S0", "S1"), _signal("s", "T"), *kwargs.values()], [
			_clocked(_case("s", (("S0", ), [_assign("s", "S1"), *statements]), (("S1", ), [_assign("s", "S0")])))
		]

	def test_Loop(self) -> None:
		"""The enumeration of the execution paths reports the loop."""
		loop = ForLoopStatement("i", SimpleRange(IntegerLiteral(0), IntegerLiteral(3), Direction.To), [_assign("y", "1")])

		machines, warning = self._warnings(UninterpretedStatementWarning, *self._toggle(loop))

		self.assertIs(loop, warning.Statement)
		self.assertListEqual(["S0 -> S1: None", "S1 -> S0: None"], self._transitions(machines[0]))

	def test_Loop_Rejected(self) -> None:
		"""A process without a state machine isn't reported."""
		loop = ForLoopStatement("i", SimpleRange(IntegerLiteral(0), IntegerLiteral(3), Direction.To), [_assign("y", "1")])

		self.assertTupleEqual((), self._extract(
			[_type("S0"), _signal("s", "T")], [_case("s", (("S0", ), [loop, _assign("s", "S0")]))]
		))

	def test_PathLimit(self) -> None:
		with WarningCollector() as collector:
			machines = VHDLStateMachineExtractor(pathLimit=2).ExtractDocument(self._document(*self._toggle()))

		self.assertTupleEqual((), machines)
		self.assertListEqual([PathLimitWarning], [warning.__class__ for warning in collector.Warnings])

	def test_ReturnState(self) -> None:
		"""``s <= ret;`` in a state: the next state isn't known."""
		machines, warning = self._warnings(
			NotAStateValueWarning, [_type("S0", "S1", "S2"), Signal(("s", "ret"), _subtypeSymbol("T"))], [_clocked(_case("s",
				(("S0", ), [_assign("s", "S1")]), (("S1", ), [_assign("s", "ret")]), (("S2", ), [_assign("s", "S0")])
			))]
		)

		self.assertEqual("State register 's': value 'ret' assigned to 's' in process 'p0' isn't a state.", str(warning))
		self.assertListEqual(["S0 -> S1: None", "S2 -> S0: None"], self._transitions(machines[0]))

	def test_RegisterAssignsState(self) -> None:
		"""With a next-state signal, a second state assigned to the state register is no transition."""
		value = _assign("s", "S1")

		machines, warning = self._warnings(
			UnsupportedStateMachineWarning, [_type("S0", "S1"), Signal(("s", "n"), _subtypeSymbol("T"))],
			[_clocked(_if(_equal("rst"), [_assign("s", "S0")], (_equal("b"), [value]), otherwise=[_assign("s", "n")]))],
			[_case("s", (("S0", ), [_assign("n", "S1")]), (("S1", ), [_assign("n", "S0")]))]
		)

		self.assertEqual(
			"State register 's' is assigned 'S1', which is neither the reset nor the next-state signal.", str(warning)
		)
		self.assertIs(value.Waveform[0].Expression, warning.Element)
		self.assertListEqual(["S0 -> S1: b /= '1'", "S1 -> S0: b /= '1'"], self._transitions(machines[0]))

	def test_UnknownRange(self) -> None:
		"""The bounds of the range aren't known, so the paths of this alternative aren't transitions."""
		choice =    RangedChoice(SimpleRange(_name("LOW"), _name("HIGH"), Direction.To))
		statement = _case("s", (("S0", ), [_assign("s", "S1")]), ((choice, ), [_assign("s", "S0")]))

		machines, warning = self._warnings(
			UnsupportedStateMachineWarning, [_type("S0", "S1"), _signal("s", "T")], [_clocked(statement)]
		)

		self.assertEqual(
			"A choice for 's' in process 'p0' is a range or a subtype, whose values aren't known.", str(warning)
		)
		self.assertIs(statement, warning.Element)
		self.assertListEqual(["S0 -> S1: None"], self._transitions(machines[0]))

	def test_NoCollector(self) -> None:
		"""The warnings are critical."""
		with self.assertRaises(UnhandledCriticalWarningError):
			VHDLStateMachineExtractor(pathLimit=1).ExtractDocument(self._document(*self._toggle()))


class Analyzed(Testcase):
	"""States declared in a package are found, if the design is analyzed."""

	def test_Package(self) -> None:
		package =   Package("p", declaredItems=[_type("S0", "S1")])
		useClause = UseClause([AllPackageMembersReferenceSymbol(AllName(SelectedName("p", SimpleName("work"))))])
		choice =    RangedChoice(SimpleRange(_name("S1"), _name("S1"), Direction.To))
		statement = _case("s", (("S0", ), [_assign("s", "S1")]), ((choice, ), [_assign("s", "S0")]))

		process =      ProcessStatement(statements=[_clocked(statement)])
		architecture = Architecture("rtl", _entitySymbol("e"), [useClause], [_signal("s", "T")], [process])
		document =     Document(Path("e.vhdl"))
		for designUnit in (package, Entity("e", portItems=[
			PortSimpleSignalInterfaceItem(("clk", ), Mode.In, _subtypeSymbol("bit"))
		]), architecture):
			document.AddDesignUnit(designUnit)

		design = Design("design")
		design.LoadStdLibrary()
		design.AddDocument(document, design.GetLibrary("lib"))
		design.Analyze()
		machine, = VHDLStateMachineExtractor().ExtractDesign(design)

		self.assertListEqual(["S0", "S1"], [state.ID for state in machine.States])
		self.assertListEqual(
			[("S0", "S1"), ("S1", "S0")],
			[(transition.Source.ID, transition.Destination.ID) for transition in machine.Transitions]
		)
		self.assertEqual("S0", machine.InitialState.ID)


class Parameters(Testcase):
	"""Wrong parameters are rejected."""

	def _assertRaises(self, exceptionType, message: str, note, function, *args, **kwargs) -> None:
		"""The function raises an exception with that message and that note, or no note."""
		with self.assertRaises(exceptionType) as context:
			function(*args, **kwargs)

		self.assertEqual(message, str(context.exception))
		self.assertListEqual([] if note is None else [note], getattr(context.exception, "__notes__", []))

	def test_Extractor(self) -> None:
		extractor = VHDLStateMachineExtractor

		self._assertRaises(ValueError, "Parameter 'pathLimit' is None.", None, extractor, pathLimit=None)
		self._assertRaises(
			TypeError, "Parameter 'pathLimit' is not of type 'int'.", "Got type 'str'.", extractor, pathLimit="1"
		)
		self._assertRaises(ValueError, "Parameter 'pathLimit' is less than 1.", "Got value '0'.", extractor, pathLimit=0)

	def test_Methods(self) -> None:
		extractor = VHDLStateMachineExtractor()

		self._assertRaises(ValueError, "Parameter 'design' is None.", None, extractor.ExtractDesign, None)
		self._assertRaises(
			TypeError, "Parameter 'design' is not of type 'Design'.", "Got type 'str'.", extractor.ExtractDesign, "e"
		)
		self._assertRaises(ValueError, "Parameter 'document' is None.", None, extractor.ExtractDocument, None)
		self._assertRaises(
			TypeError, "Parameter 'document' is not of type 'Document'.", "Got type 'str'.", extractor.ExtractDocument, "e"
		)
		self._assertRaises(ValueError, "Parameter 'architecture' is None.", None, extractor.Extract, None)
		self._assertRaises(
			TypeError, "Parameter 'architecture' is not of type 'Architecture'.", "Got type 'str'.", extractor.Extract, "rtl"
		)
