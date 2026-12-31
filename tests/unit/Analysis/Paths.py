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
"""Tests for the execution paths through a process: their conditions, and the values they assign."""
from itertools                  import product
from random                     import Random

from pyTooling.Testing          import Testcase
from pyTooling.Warning          import UnhandledCriticalWarningError, WarningCollector

from pyVHDLModel.Analysis.Names import NameResolver, StaticValue
from pyVHDLModel.Analysis.Paths import ChoiceCondition, Decision, ExecutionPath, ExecutionPaths, ExpressionCondition, \
                                       PathAssignment, ProcessScan, SimpleNameCollector, iterateSequentialStatements
from pyVHDLModel.Association    import ParameterAssociationItem
from pyVHDLModel.Base           import Direction, RangeFromName, SimpleRange, WaveformElement
from pyVHDLModel.Common         import ConditionalExpression, ConditionalWaveform, OthersSelectedExpression, \
                                       OthersSelectedWaveform, SelectedExpression, SelectedWaveform
from pyVHDLModel.Concurrent     import ProcessStatement
from pyVHDLModel.DesignUnit     import Architecture
from pyVHDLModel.Expression     import AndExpression, CharacterLiteral, EnumerationLiteral, EqualExpression, \
                                       IntegerLiteral, InverseExpression, OrExpression, PhysicalIntegerLiteral, \
                                       SimpleAggregateElement, StringLiteral, SubExpression, UnequalExpression
from pyVHDLModel.Name           import AttributeName, ParenthesisName, SelectedName, SimpleName
from pyVHDLModel.Object         import SharedVariable, Signal
from pyVHDLModel.Sequential     import ForLoopStatement, IfStatement, IndexedChoice, NullStatement, OthersCase, \
                                       RangedChoice, SequentialAssertStatement, SequentialConditionalSignalAssignment, \
                                       SequentialConditionalVariableAssignment, SequentialProcedureCall, \
                                       SequentialReportStatement, SequentialSelectedSignalAssignment, \
                                       SequentialSelectedVariableAssignment, SequentialSimpleSignalAssignment, \
                                       SequentialVariableAssignment, SignalReleaseAssignment, WaitStatement
from pyVHDLModel.Subprogram     import FunctionDeclaration
from pyVHDLModel.Symbol         import AggregateSymbol, SignalSymbol, SimpleObjectOrFunctionCallSymbol, \
                                       SubprogramReferenceSymbol
from pyVHDLModel.Type           import EnumeratedType
from pyVHDLModel.Warning        import PathLimitWarning, UninterpretedStatementWarning

from tests.unit                 import _entitySymbol, _signalSymbol, _subtypeSymbol, _variableSymbol
from tests.unit.Analysis        import _assign, _case, _equal, _if, _name, _value


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class DataModel(Testcase):
	"""Conditions, assignments and paths constructed by hand."""

	def _negation(self, condition) -> str:
		"""The negated condition as text. The model isn't changed."""
		parent = condition.Parent
		text =   str(ExpressionCondition(NullStatement(), condition, True, (), ()))
		self.assertIs(parent, condition.Parent)

		return text

	def test_Negation(self) -> None:
		self.assertEqual("a /= '1'", self._negation(_equal("a")))
		self.assertEqual("a /= '1'", self._negation(SubExpression(_equal("a"))))
		self.assertEqual("a = '1'", self._negation(UnequalExpression(_name("a"), _value("1"))))
		self.assertEqual("a", self._negation(InverseExpression(_name("a"))))
		self.assertEqual("a = b", self._negation(InverseExpression(SubExpression(EqualExpression(_name("a"), _name("b"))))))
		self.assertEqual("not (a and b)", self._negation(AndExpression(_name("a"), _name("b"))))
		self.assertEqual("not a", self._negation(_name("a")))

	def test_ExpressionCondition(self) -> None:
		statement =  NullStatement()
		expression = SubExpression(_equal("a"))
		outer =      ExpressionCondition(statement, _equal("b"), False, (), ())
		condition =  ExpressionCondition(statement, expression, False, (), (outer, ))

		self.assertIs(statement, condition.Statement)
		self.assertIs(expression, condition.Expression)
		self.assertFalse(condition.IsNegated)
		self.assertTupleEqual((), condition.Decisions)
		self.assertTupleEqual((outer, ), condition.Enclosing)
		self.assertEqual("a = '1'", str(condition))

	def _choices(self, *choices, isNegated: bool = False, isMatching: bool = False) -> str:
		"""The condition of these choices for ``(m)`` as text."""
		return str(ChoiceCondition(NullStatement(), SubExpression(_name("m")), choices, isNegated, isMatching, (), ()))

	def test_ChoiceCondition(self) -> None:
		single = IndexedChoice(_name("A"))
		both =   (single, IndexedChoice(_name("B")))

		self.assertEqual("m = A", self._choices(single))
		self.assertEqual("m = A or m = B", self._choices(*both))
		self.assertEqual("m /= A and m /= B", self._choices(*both, isNegated=True))
		self.assertEqual("m ?= A", self._choices(single, isMatching=True))
		self.assertEqual("m ?/= A", self._choices(single, isNegated=True, isMatching=True))

	def test_ChoiceCondition_Range(self) -> None:
		"""``when A to C``, ``when F downto D``, ``when v'range``, ``when T_SUB``"""
		ascending =  RangedChoice(SimpleRange(_name("A"), _name("C"), Direction.To))
		descending = RangedChoice(SimpleRange(_name("F"), _name("D"), Direction.DownTo))
		attribute =  RangedChoice(RangeFromName(
			SimpleObjectOrFunctionCallSymbol(AttributeName("range", SimpleName("v")))
		))
		subtype = RangedChoice(RangeFromName(_subtypeSymbol("T_SUB")))

		self.assertEqual("m >= A and m <= C", self._choices(ascending))
		self.assertEqual("m >= D and m <= F", self._choices(descending))
		self.assertEqual("(m < A or m > C) and (m < D or m > F)", self._choices(ascending, descending, isNegated=True))
		self.assertEqual("m >= v'low and m <= v'high", self._choices(attribute))
		self.assertEqual("m >= T_SUB'low and m <= T_SUB'high", self._choices(subtype))

	def test_PathAssignment(self) -> None:
		statement = _assign("s", "1")
		condition = ExpressionCondition(statement, _equal("a"), False, (), ())
		value =     statement.Waveform[0].Expression
		signal =    PathAssignment(statement, statement.Target, value, (condition, ))
		variable =  PathAssignment(statement, _variableSymbol("v"), None, ())

		self.assertIs(statement, signal.Statement)
		self.assertIs(statement.Target, signal.Target)
		self.assertIs(value, signal.Value)
		self.assertTupleEqual((condition, ), signal.Conditions)
		self.assertEqual("s <= '1'", str(signal))
		self.assertIsNone(variable.Value)
		self.assertEqual("v := ?", str(variable))

	def test_ExecutionPath(self) -> None:
		statement =  _assign("s", "1")
		condition =  ExpressionCondition(statement, _equal("a"), True, (), ())
		assignment = PathAssignment(statement, statement.Target, statement.Waveform[0].Expression, ())
		path =       ExecutionPath((condition, ), {"s": assignment}, ())

		self.assertTupleEqual((condition, ), path.Conditions)
		self.assertDictEqual({"s": assignment}, path.Assignments)
		self.assertEqual("a /= '1' => s <= '1'", str(path))

	def test_Decision(self) -> None:
		"""Two decisions about ``m`` with known values, and one with a value, which isn't known."""
		def decision(isNegated: bool, *values: str, isKnown: bool = True) -> Decision:
			"""``m`` has one of the values, or none of them."""
			return Decision("m", tuple(StaticValue(value, isKnown) for value in values), isNegated, ("m", ))

		self.assertTrue(decision(False, "a").Contradicts(decision(False, "b", "c")))
		self.assertTrue(decision(False, "a").Contradicts(decision(True, "a", "b")))
		self.assertTrue(decision(True, "a", "b").Contradicts(decision(False, "a")))
		self.assertFalse(decision(False, "a", "b").Contradicts(decision(False, "b")))
		self.assertFalse(decision(False, "a", "c").Contradicts(decision(True, "a", "b")))
		self.assertFalse(decision(True, "a").Contradicts(decision(True, "b")))
		self.assertFalse(decision(False, "a").Contradicts(decision(False, "x", isKnown=False)))
		self.assertFalse(decision(False, "a").Contradicts(Decision("n", (StaticValue("b", True), ), False, ("n", ))))


class Statements(Testcase):
	"""Walks through statements and expressions."""

	def test_NestedStatements(self) -> None:
		"""Statements in branches, alternatives and loops are iterated depth-first."""
		first, second, third, fourth, fifth, last = (NullStatement() for _ in range(6))
		loop =      ForLoopStatement("i", SimpleRange(IntegerLiteral(0), IntegerLiteral(3), Direction.To), [fifth])
		case =      _case("m", (("A", ), [fourth]), (None, [loop]))
		statement = _if(_equal("a"), [first], (_equal("b"), [second]), otherwise=[third, case])

		self.assertListEqual(
			[statement, first, second, third, case, fourth, loop, fifth, last],
			list(iterateSequentialStatements([statement, last]))
		)

	def test_SimpleNames(self) -> None:
		"""``(r.e = v(I)) and R = '1'``"""
		element = SimpleObjectOrFunctionCallSymbol(SelectedName("e", SimpleName("r")))
		indexed = SimpleObjectOrFunctionCallSymbol(
			ParenthesisName(SimpleName("v"), [ParameterAssociationItem(None, _name("I"))])
		)

		collector = SimpleNameCollector()
		AndExpression(SubExpression(EqualExpression(element, indexed)), _equal("R")).Visit(collector)

		self.assertTupleEqual(("r", "v", "i"), collector.Identifiers)


class PathsTestcase(Testcase):
	"""Base-class of the testcases comparing execution paths as text."""

	def _paths(self, *statements, declaredItems=()) -> list[str]:
		"""The paths through a process with these statements, without a warning."""
		with WarningCollector() as collector:
			paths = ExecutionPaths(ProcessStatement("proc", declaredItems, statements))

		self.assertListEqual([], collector.Warnings)
		self.assertTrue(paths.IsComplete)
		self.assertEqual(len(paths.Paths), paths.PathCount)

		return [str(path) for path in paths.Paths]


class Branches(PathsTestcase):
	"""If statements."""

	def test_NoBranches(self) -> None:
		"""``s <= '0'; s <= '1'; null;``: the last value counts."""
		self.assertListEqual([" => s <= '1'"], self._paths(_assign("s", "0"), _assign("s", "1"), NullStatement()))

	def test_If(self) -> None:
		"""``if a = '1' then s <= '1'; end if;``: the second path takes no branch."""
		self.assertListEqual([
			"a = '1' => s <= '1'",
			"a /= '1' => "
		], self._paths(_if(_equal("a"), [_assign("s", "1")])))

	def test_ElsifElse(self) -> None:
		"""A branch has the negated conditions of the branches before."""
		self.assertListEqual([
			"a = '1' => s <= x",
			"a /= '1', b = '1' => s <= y",
			"a /= '1', b /= '1' => s <= z"
		], self._paths(_if(
			_equal("a"), [_assign("s", "x")], (_equal("b"), [_assign("s", "y")]), otherwise=[_assign("s", "z")]
		)))

	def test_Nested(self) -> None:
		self.assertListEqual([
			"a = '1', b = '1' => s <= '1'",
			"a = '1', b /= '1' => s <= '0'",
			"a /= '1' => "
		], self._paths(_if(_equal("a"), [_assign("s", "0"), _if(_equal("b"), [_assign("s", "1")])])))

	def test_Sequence(self) -> None:
		"""Two independent if statements have four paths."""
		self.assertListEqual([
			"a = '1', b = '1' => s <= '1', t <= '1'",
			"a /= '1', b = '1' => t <= '1'",
			"a = '1', b /= '1' => s <= '1'",
			"a /= '1', b /= '1' => "
		], self._paths(_if(_equal("a"), [_assign("s", "1")]), _if(_equal("b"), [_assign("t", "1")])))


class Alternatives(PathsTestcase):
	"""Case statements."""

	def test_Case(self) -> None:
		self.assertListEqual([
			"m = A => s <= '0'",
			"m = B or m = C => s <= '1'",
			"m /= A and m /= B and m /= C => "
		], self._paths(_case("m", (("A", ), [_assign("s", "0")]), (("B", "C"), [_assign("s", "1")]), (None, []))))

	def test_OthersOnly(self) -> None:
		"""``case m is when others => s <= '0'; end case;``: no condition."""
		self.assertListEqual([" => s <= '0'"], self._paths(_case("m", (None, [_assign("s", "0")]))))

	def test_Matching(self) -> None:
		"""``case? m is``"""
		self.assertListEqual([
			"m ?= A => ",
			"m ?/= A => "
		], self._paths(_case("m", (("A", ), []), (None, []), isMatching=True)))

	def test_Range(self) -> None:
		"""``when A to C``, ``when F downto D``"""
		ascending =  RangedChoice(SimpleRange(_name("A"), _name("C"), Direction.To))
		descending = RangedChoice(SimpleRange(_name("F"), _name("D"), Direction.DownTo))

		self.assertListEqual([
			"m >= A and m <= C => ",
			"m >= D and m <= F => ",
			"(m < A or m > C) and (m < D or m > F) => "
		], self._paths(_case("m", ((ascending, ), []), ((descending, ), []), (None, []))))


class Conditions(PathsTestcase):
	"""The conditions of a path and their negation."""

	def test_Expression(self) -> None:
		statement = _if(_equal("a"), [_assign("s", "1")])
		paths =     ExecutionPaths(ProcessStatement(statements=[statement]))
		taken =     paths.Paths[0].Conditions[0]
		notTaken =  paths.Paths[1].Conditions[0]

		self.assertIsInstance(taken, ExpressionCondition)
		self.assertIs(statement, taken.Statement)
		self.assertIs(statement.IfBranch.Condition, taken.Expression)
		self.assertFalse(taken.IsNegated)
		self.assertTrue(notTaken.IsNegated)
		self.assertIs(statement.IfBranch.Condition, notTaken.Expression)

	def test_Choices(self) -> None:
		statement = _case("m", (("A", ), []), (("B", "C"), []), (None, []))
		paths =     ExecutionPaths(ProcessStatement(statements=[statement]))
		second =    paths.Paths[1].Conditions[0]
		others =    paths.Paths[2].Conditions[0]

		self.assertIsInstance(second, ChoiceCondition)
		self.assertIs(statement, second.Statement)
		self.assertIs(statement.SelectExpression, second.Expression)
		self.assertTupleEqual(tuple(statement.Cases[1].Choices), second.Choices)
		self.assertFalse(second.IsNegated)
		self.assertFalse(second.IsMatching)
		self.assertTrue(others.IsNegated)
		self.assertTupleEqual((*statement.Cases[0].Choices, *statement.Cases[1].Choices), others.Choices)

	def test_Enclosing(self) -> None:
		"""A completed if statement doesn't enclose the following statements."""
		paths =   ExecutionPaths(ProcessStatement(statements=[
			_if(_equal("a"), [_if(_equal("b"), []), _case("m", (("A", ), [])), _assign("s", "1")], (_equal("c"), []))
		])).Paths
		a, b, m = paths[0].Conditions
		notA, c = paths[2].Conditions

		self.assertTupleEqual((), a.Enclosing)
		self.assertTupleEqual((a, ), b.Enclosing)
		self.assertTupleEqual((a, ), m.Enclosing)
		self.assertTupleEqual((notA, ), c.Enclosing)


class Contradictions(PathsTestcase):
	"""Paths, which can't be executed, are dropped."""

	def test_SameCondition(self) -> None:
		"""Two if statements with the same condition take the same branch."""
		self.assertListEqual([
			"a = '1', a = '1' => s <= '1', t <= '1'",
			"a /= '1', a /= '1' => "
		], self._paths(_if(_equal("a"), [_assign("s", "1")]), _if(_equal("a"), [_assign("t", "1")])))

	def test_DifferentValues(self) -> None:
		"""``a = '1'`` and ``a = '0'`` exclude each other, but both can be false."""
		self.assertListEqual([
			"a /= '1', a = '0' => ",
			"a = '1', a /= '0' => ",
			"a /= '1', a /= '0' => "
		], self._paths(_if(_equal("a"), []), _if(_equal("a", "0"), [])))

	def test_Conjunction(self) -> None:
		"""``a = '1' and b = '1'`` decides ``b``. Its negation doesn't."""
		self.assertListEqual([
			"a = '1' and b = '1', b = '1' => ",
			"not (a = '1' and b = '1'), b = '1' => ",
			"not (a = '1' and b = '1'), b /= '1' => "
		], self._paths(_if(AndExpression(_equal("a"), _equal("b")), []), _if(_equal("b"), [])))

	def test_ConditionOperator(self) -> None:
		"""``a`` and ``a = '1'`` aren't compared: ``a`` is also true for ``'H'``."""
		self.assertEqual(4, len(self._paths(_if(_equal("a"), []), _if(_name("a"), []))))

	def test_Case(self) -> None:
		"""Two case statements on the same signal select the same enumeration literal."""
		literals = EnumeratedType("t", [EnumerationLiteral(name) for name in ("A", "B", "C", "D")])
		process =  ProcessStatement("proc", statements=[
			_case("m", (("A", ), [_assign("s", "0")]), (("B", "C"), [_assign("s", "1")]), (None, [])),
			_case("m", (("b", ), [_assign("t", "0")]), (None, [_assign("t", "1")]))
		])
		Architecture("rtl", _entitySymbol("e"), declaredItems=[literals], statements=[process])

		self.assertListEqual([
			"m = B or m = C, m = b => s <= '1', t <= '0'",
			"m = A, m /= b => s <= '0', t <= '1'",
			"m = B or m = C, m /= b => s <= '1', t <= '1'",
			"m /= A and m /= B and m /= C, m /= b => t <= '1'"
		], [str(path) for path in ExecutionPaths(process).Paths])

	def test_UnknownNames(self) -> None:
		"""The names ``A`` and ``B`` aren't declared, so they may have the same value."""
		self.assertListEqual([
			"m = A, m = B => ",
			"m = A, m /= B => "
		], self._paths(_case("m", (("A", ), [])), _case("m", (("B", ), []), (None, []))))
		self.assertListEqual([
			"m = A, m = a => "
		], self._paths(_case("m", (("A", ), [])), _case("m", (("a", ), []), (None, []))))

	def test_VariableAssignment(self) -> None:
		"""A variable assignment between two if statements makes the first condition obsolete."""
		assignment = SequentialVariableAssignment(_variableSymbol("v"), _value("0"))

		self.assertListEqual([
			"v = '1', v = '1' => v := '0'",
			"v /= '1', v = '1' => v := '0'",
			"v = '1', v /= '1' => v := '0'",
			"v /= '1', v /= '1' => v := '0'"
		], self._paths(_if(_equal("v"), []), assignment, _if(_equal("v"), [])))

	def test_SignalAssignment(self) -> None:
		"""A signal keeps its value until the process waits."""
		self.assertListEqual([
			"s = '1', s = '1' => s <= '0'",
			"s /= '1', s /= '1' => s <= '0'"
		], self._paths(_if(_equal("s"), []), _assign("s", "0"), _if(_equal("s"), [])))

	def test_Volatile(self) -> None:
		"""An impure function and a shared variable may have another value in the second condition."""
		self.assertEqual(4, len(self._paths(_if(_name("f"), []), _if(_name("f"), []), declaredItems=[
			FunctionDeclaration("f", _subtypeSymbol("boolean"), isPure=False)
		])))

		process = ProcessStatement(statements=[_if(_name("v"), []), _if(_name("v"), [])])
		Architecture("rtl", _entitySymbol("e"), declaredItems=[
			SharedVariable(("v", ), _subtypeSymbol("boolean"))
		], statements=[process])
		self.assertEqual(4, ExecutionPaths(process).PathCount)


class Assignments(PathsTestcase):
	"""The last value assigned to each target."""

	def test_Assignment(self) -> None:
		"""An assignment has its statement and the conditions enclosing it."""
		assignment = _assign("S", "x")
		statement =  _if(_equal("a"), [_if(_equal("b"), []), assignment])
		path =       ExecutionPaths(ProcessStatement(statements=[statement, _if(_equal("c"), [])])).Paths[0]

		self.assertEqual("a = '1', b = '1', c = '1' => S <= x", str(path))
		self.assertListEqual(["s"], list(path.Assignments))

		result = path.Assignments["s"]
		self.assertIs(assignment, result.Statement)
		self.assertIs(assignment.Target, result.Target)
		self.assertIs(assignment.Waveform[0].Expression, result.Value)
		self.assertTupleEqual(path.Conditions[:1], result.Conditions)

	def test_Parts(self) -> None:
		"""An assignment to the whole object replaces the ones to its parts."""
		def part(value: str) -> SequentialSimpleSignalAssignment:
			"""``v(0) <= <value>``"""
			name = ParenthesisName(SimpleName("v"), [ParameterAssociationItem(None, IntegerLiteral(0))])
			return SequentialSimpleSignalAssignment(SignalSymbol(name), [WaveformElement(_value(value))])

		element = SequentialSimpleSignalAssignment(SignalSymbol(SelectedName("e", SimpleName("r"))), [
			WaveformElement(_value("1"))
		])

		self.assertListEqual([
			" => r.e <= '1', v <= x, v(0) <= '1'"
		], self._paths(element, part("0"), _assign("v", "x"), part("1")))

	def test_Conditional(self) -> None:
		"""``s <= '1' when a = '1' else x when b = '1';`` keeps the value on the last path."""
		signalAssignment =   SequentialConditionalSignalAssignment(_signalSymbol("s"), [
			ConditionalWaveform([WaveformElement(_value("1"))], _equal("a")),
			ConditionalWaveform([WaveformElement(_value("x"))], _equal("b"))
		])
		variableAssignment = SequentialConditionalVariableAssignment(_variableSymbol("v"), [
			ConditionalExpression(_value("1"), _equal("a")), ConditionalExpression(_value("x"))
		])

		self.assertListEqual([
			"a = '1' => s <= '1'",
			"a /= '1', b = '1' => s <= x",
			"a /= '1', b /= '1' => "
		], self._paths(signalAssignment))
		self.assertListEqual([
			"a = '1' => v := '1'",
			"a /= '1' => v := x"
		], self._paths(variableAssignment))

	def test_Selected(self) -> None:
		"""``with m select s <= '1' when A | B, '0' when others;``"""
		signalAssignment =   SequentialSelectedSignalAssignment(_signalSymbol("s"), _name("m"), [
			SelectedWaveform([IndexedChoice(_name("A")), IndexedChoice(_name("B"))], [WaveformElement(_value("1"))]),
			OthersSelectedWaveform([WaveformElement(_value("0"))])
		])
		variableAssignment = SequentialSelectedVariableAssignment(_variableSymbol("v"), _name("m"), [
			SelectedExpression([IndexedChoice(_name("A"))], _value("1")), OthersSelectedExpression(_value("0"))
		])

		self.assertListEqual([
			"m = A or m = B => s <= '1'",
			"m /= A and m /= B => s <= '0'"
		], self._paths(signalAssignment))
		self.assertListEqual([
			"m = A => v := '1'",
			"m /= A => v := '0'"
		], self._paths(variableAssignment))


class Waits(PathsTestcase):
	"""Wait statements."""

	def test_Condition(self) -> None:
		"""``wait until clk = '1'; s <= '1';``: the condition encloses the statements after it."""
		wait =  WaitStatement(condition=_equal("clk"))
		paths = ExecutionPaths(ProcessStatement(statements=[wait, _assign("s", "1")]))

		self.assertListEqual(["clk = '1' => s <= '1'"], [str(path) for path in paths.Paths])
		self.assertTupleEqual(paths.Paths[0].Conditions, paths.Paths[0].Assignments["s"].Conditions)
		self.assertIs(wait, paths.Paths[0].Conditions[0].Statement)

	def test_Last(self) -> None:
		"""``wait on a;`` and ``wait;`` at the end have no effect."""
		self.assertListEqual([" => s <= '1'"], self._paths(_assign("s", "1"), WaitStatement([_name("a")])))
		self.assertListEqual([" => s <= '1'"], self._paths(_assign("s", "1"), WaitStatement()))


class Warnings(Testcase):
	"""Statements, which can't be interpreted, and too many paths are reported."""

	def _paths(self, *statements) -> tuple[list[str], list]:
		"""The paths as text and the warnings."""
		with WarningCollector() as collector:
			paths = ExecutionPaths(ProcessStatement("proc", statements=statements))

		return [str(path) for path in paths.Paths], collector.Warnings

	def _assertUninterpreted(self, message: str, statement, paths: list[str], *statements) -> None:
		"""One statement isn't interpreted. The warning is raised once, not once per path."""
		result, warnings = self._paths(*statements)

		self.assertListEqual(paths, result)
		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], UninterpretedStatementWarning)
		self.assertEqual(message, str(warnings[0]))
		self.assertIs(statement, warnings[0].Statement)

	def test_Loop(self) -> None:
		"""The values assigned in a loop aren't known, also of nested statements."""
		loop = ForLoopStatement("i", SimpleRange(IntegerLiteral(0), IntegerLiteral(3), Direction.To), [
			_if(_equal("b"), [_assign("s", "1")], (_equal("c"), [_assign("t", "1")]), otherwise=[_assign("u", "1")]),
			_case("m", (("A", ), [_assign("x", "1")]))
		])

		self._assertUninterpreted("ForLoopStatement in process 'proc' isn't interpreted.", loop, [
			"a = '1' => s <= ?, t <= ?, u <= ?, x <= ?",
			"a /= '1' => s <= ?, t <= ?, u <= ?, x <= ?"
		], _if(_equal("a"), []), _assign("s", "0"), loop)

	def test_ProcedureCall(self) -> None:
		"""A procedure may change variables, so conditions before and after it aren't compared."""
		call = SequentialProcedureCall(SubprogramReferenceSymbol(SimpleName("p")))

		self._assertUninterpreted("SequentialProcedureCall in process 'proc' isn't interpreted.", call, [
			"a = '1', a = '1' => ",
			"a /= '1', a = '1' => ",
			"a = '1', a /= '1' => ",
			"a /= '1', a /= '1' => "
		], _if(_equal("a"), []), call, _if(_equal("a"), []))

	def test_Release(self) -> None:
		release = SignalReleaseAssignment(_signalSymbol("s"))

		self._assertUninterpreted(
			"SignalReleaseAssignment in process 'proc' isn't interpreted.", release, [" => s <= ?"], release
		)

	def test_Waveform(self) -> None:
		"""``s <= '0', '1' after 5 ns;``"""
		assignment = SequentialSimpleSignalAssignment(_signalSymbol("s"), [
			WaveformElement(_value("0")), WaveformElement(_value("1"), PhysicalIntegerLiteral(5, "ns"))
		])

		self._assertUninterpreted(
			"Waveform of 2 elements in process 'proc' isn't interpreted.", assignment, [" => s <= ?"], assignment
		)

	def test_Wait(self) -> None:
		"""A wait statement with timeout, without condition, and a second one aren't interpreted."""
		message =   "WaitStatement in process 'proc' isn't interpreted."
		timeout =   WaitStatement(condition=_equal("clk"), timeout=PhysicalIntegerLiteral(5, "ns"))
		sensitive = WaitStatement([_name("a")])
		second =    WaitStatement(condition=_equal("clk", "0"))

		self._assertUninterpreted(message, timeout, [" => s <= '1'"], timeout, _assign("s", "1"))
		self._assertUninterpreted(message, sensitive, [" => s <= '1'"], sensitive, _assign("s", "1"))
		self._assertUninterpreted(
			message, second, ["clk = '1' => s <= '1'"], WaitStatement(condition=_equal("clk")), second, _assign("s", "1")
		)

	def test_Aggregate(self) -> None:
		"""``((s, t), u) <= x;``: the targets are assigned, their values aren't known."""
		inner =      AggregateSymbol([SimpleAggregateElement(_signalSymbol(name)) for name in ("s", "t")])
		target =     AggregateSymbol([SimpleAggregateElement(inner), SimpleAggregateElement(_signalSymbol("u"))])
		assignment = SequentialSimpleSignalAssignment(target, [WaveformElement(_name("x"))])

		self._assertUninterpreted(
			"Aggregate target in process 'proc' isn't interpreted.", assignment, [" => s <= ?, t <= ?, u <= ?"], assignment
		)

	def test_Ignored(self) -> None:
		"""Report and assertion statements assign nothing."""
		result, warnings = self._paths(
			SequentialReportStatement(StringLiteral("message")),
			SequentialAssertStatement(_equal("a"), StringLiteral("message"))
		)

		self.assertListEqual([" => "], result)
		self.assertListEqual([], warnings)

	def test_PathLimit(self) -> None:
		"""Three if statements have eight paths."""
		statements = [_if(_equal(name), [_assign("s", "1")]) for name in ("a", "b", "c")]
		process =    ProcessStatement("proc", statements=statements)

		self.assertEqual(8, ExecutionPaths(process, 8).PathCount)

		with WarningCollector() as collector:
			paths = ExecutionPaths(process, 7)

		self.assertTupleEqual((), paths.Paths)
		self.assertFalse(paths.IsComplete)
		self.assertEqual(7, paths.PathLimit)
		self.assertIs(process, paths.Process)
		self.assertEqual(1, len(collector.Warnings))

		warning = collector.Warnings[0]
		self.assertIsInstance(warning, PathLimitWarning)
		self.assertEqual("Process 'proc' has more than 7 execution paths.", str(warning))
		self.assertListEqual(["Raise the path limit, or split the process."], warning.__notes__)
		self.assertIs(process, warning.Process)
		self.assertEqual(7, warning.PathLimit)

	def test_NoCollector(self) -> None:
		"""Both warnings are critical."""
		with self.assertRaises(UnhandledCriticalWarningError):
			ExecutionPaths(ProcessStatement(statements=[_if(_equal("a"), [])]), 1)

		with self.assertRaises(UnhandledCriticalWarningError):
			ExecutionPaths(ProcessStatement(statements=[SignalReleaseAssignment(_signalSymbol("s"))]))


class Exhaustive(Testcase):
	"""
	Random processes are executed for all values of their inputs by a small interpreter.

	For each combination of values, the conditions of exactly one path hold, and this path assigns the values the
	interpreter assigned.
	"""

	_INPUTS =  ("a", "b", "c")  #: Signals read by conditions.
	_TARGETS = ("s", "t")       #: Assigned signals.

	def _statements(self, random: Random, depth: int) -> list:
		"""Random statements."""
		statements = []
		for _ in range(random.randint(1, 3)):
			kind = random.randint(0, 2) if depth > 0 else 0
			if kind == 0:
				statements.append(_assign(random.choice(self._TARGETS), random.choice(("0", "1", "x", "y"))))
			elif kind == 1:
				statements.append(_if(
					self._condition(random, 2), self._statements(random, depth - 1),
					*((self._condition(random, 1), self._statements(random, depth - 1)) for _ in range(random.randint(0, 1))),
					otherwise=random.choice((None, self._statements(random, depth - 1)))
				))
			else:
				statements.append(_case(
					random.choice(self._INPUTS), (("0", ), self._statements(random, depth - 1)),
					(random.choice((("1", ), None)), self._statements(random, depth - 1))
				))

		return statements

	def _condition(self, random: Random, depth: int):
		"""A random condition."""
		kind = random.randint(0, 4) if depth > 0 else 0
		if kind <= 1:
			return random.choice((EqualExpression, UnequalExpression))(
				_name(random.choice(self._INPUTS)), _value(random.choice(("0", "1")))
			)
		elif kind == 2:
			return InverseExpression(SubExpression(self._condition(random, depth - 1)))

		return (AndExpression if kind == 3 else OrExpression)(
			SubExpression(self._condition(random, depth - 1)), SubExpression(self._condition(random, depth - 1))
		)

	def _evaluate(self, expression, values: dict[str, str]):
		"""Evaluate an expression."""
		if isinstance(expression, SubExpression):
			return self._evaluate(expression.Operand, values)
		elif isinstance(expression, InverseExpression):
			return not self._evaluate(expression.Operand, values)
		elif isinstance(expression, CharacterLiteral):
			return expression.Value
		elif isinstance(expression, SimpleObjectOrFunctionCallSymbol):
			return values[expression.Name.Identifier]

		left =  self._evaluate(expression.LeftOperand, values)
		right = self._evaluate(expression.RightOperand, values)
		if isinstance(expression, AndExpression):
			return left and right
		elif isinstance(expression, OrExpression):
			return left or right

		return (left == right) is isinstance(expression, EqualExpression)

	def _execute(self, statements, values: dict[str, str], assigned: dict) -> None:
		"""Execute statements, and store the assigned expressions."""
		for statement in statements:
			if isinstance(statement, SequentialSimpleSignalAssignment):
				assigned[statement.Target.Name.Identifier] = statement.Waveform[0].Expression
			elif isinstance(statement, IfStatement):
				for branch in (statement.IfBranch, *statement.ElsIfBranches):
					if self._evaluate(branch.Condition, values):
						self._execute(branch.Statements, values, assigned)
						break
				else:
					if statement.ElseBranch is not None:
						self._execute(statement.ElseBranch.Statements, values, assigned)
			else:
				selected = self._evaluate(statement.SelectExpression, values)
				for case in statement.Cases:
					if isinstance(case, OthersCase) or case.Choices[0].Expression.Value == selected:
						self._execute(case.Statements, values, assigned)
						break

	def test_Random(self) -> None:
		random = Random(42)
		for _ in range(50):
			statements = self._statements(random, 3)
			paths =      ExecutionPaths(ProcessStatement(statements=statements)).Paths
			for combination in product("01", repeat=len(self._INPUTS)):
				values =   dict(zip(self._INPUTS, combination))
				assigned = {}
				self._execute(statements, values, assigned)
				taken =    [
					path for path in paths
					if all(self._evaluate(condition.ToExpression(), values) for condition in path.Conditions)
				]

				self.assertEqual(1, len(taken))
				self.assertDictEqual(assigned, {
					target: assignment.Value for target, assignment in taken[0].Assignments.items()
				})


class Scans(Testcase):
	"""What a process selects by and assigns, without enumerating its execution paths."""

	def test_Scan(self) -> None:
		signals = Signal(("s", "t"), _subtypeSymbol("bit"))
		zero =    _assign("T", "0")

		conditional = SequentialConditionalSignalAssignment(_signalSymbol("s"), [
			ConditionalWaveform([WaveformElement(_value("1"))], _equal("a")),
			ConditionalWaveform([WaveformElement(_value("0"))])
		])

		selected = SequentialSelectedSignalAssignment(_signalSymbol("t"), _name("s"), [
			SelectedWaveform([IndexedChoice(_value("0"))], [WaveformElement(_value("1"))]),
			OthersSelectedWaveform([WaveformElement(_name("x")), WaveformElement(_name("y"))])
		])

		first =    _case("S", (("0", ), [conditional]), (None, [_if(_equal("a"), [zero], otherwise=[selected])]))
		matching = _case("t", (("0", ), []), isMatching=True)
		unknown =  _case("u", (("0", ), []))
		process =  ProcessStatement("proc", statements=[first, matching, _case("s", (("1", ), [])), unknown])
		Architecture("rtl", _entitySymbol("e"), declaredItems=[signals], statements=[process])

		scan = ProcessScan(process, NameResolver())

		self.assertDictEqual({(signals, "s"): first}, scan.Selectors)
		self.assertListEqual([matching, unknown], scan.OtherCaseStatements)
		self.assertDictEqual({
			(signals, "s"): [("'1'", conditional), ("'0'", conditional)],
			(signals, "t"): [("'0'", zero), ("'1'", selected), (None, selected)]
		}, {
			key: [(None if value is None else str(value), statement) for value, statement in values]
			for key, values in scan.Values.items()
		})
		self.assertTupleEqual((), scan.Paths)

	def test_Aggregate(self) -> None:
		"""``(s, t) <= x;``: the assigned values aren't known."""
		signals =    Signal(("s", "t"), _subtypeSymbol("bit"))
		target =     AggregateSymbol([SimpleAggregateElement(_signalSymbol(name)) for name in ("s", "t")])
		assignment = SequentialSimpleSignalAssignment(target, [WaveformElement(_name("x"))])
		process =    ProcessStatement(statements=[assignment])
		Architecture("rtl", _entitySymbol("e"), declaredItems=[signals], statements=[process])

		self.assertDictEqual({
			(signals, "s"): [(None, assignment)],
			(signals, "t"): [(None, assignment)]
		}, ProcessScan(process, NameResolver()).Values)

	def test_Paths(self) -> None:
		"""The paths are enumerated once. The warnings are kept, until they are requested."""
		loop =     ForLoopStatement("i", SimpleRange(IntegerLiteral(0), IntegerLiteral(3), Direction.To), [])
		process =  ProcessStatement("proc", statements=[_if(_equal("a"), [loop])])
		resolver = NameResolver()
		scan =     ProcessScan(process, resolver)

		with WarningCollector() as collector:
			paths = scan.EnumeratePaths(100, resolver)
			self.assertIs(paths, scan.EnumeratePaths(100, resolver))
			self.assertListEqual([], collector.Warnings)
			scan.RaiseWarnings()
			scan.RaiseWarnings()

		self.assertEqual(2, len(paths))
		self.assertIs(paths, scan.Paths)
		self.assertListEqual([loop], [warning.Statement for warning in collector.Warnings])

	def test_PathLimit(self) -> None:
		"""Too many paths are reported at once."""
		resolver = NameResolver()

		with WarningCollector() as collector:
			scan = ProcessScan(ProcessStatement(statements=[_if(_equal("a"), [])]), resolver)
			self.assertTupleEqual((), scan.EnumeratePaths(1, resolver))

		self.assertListEqual([PathLimitWarning], [warning.__class__ for warning in collector.Warnings])


class Parameters(Testcase):
	"""Wrong parameters are rejected."""

	def _assertRaises(self, exceptionType, message: str, note, *args) -> None:
		"""``ExecutionPaths(*args)`` raises an exception with that message and that note, or no note."""
		with self.assertRaises(exceptionType) as context:
			ExecutionPaths(*args)

		self.assertEqual(message, str(context.exception))
		self.assertListEqual([] if note is None else [note], getattr(context.exception, "__notes__", []))

	def test_Parameters(self) -> None:
		process = ProcessStatement()

		self._assertRaises(ValueError, "Parameter 'process' is None.", None, None)
		self._assertRaises(TypeError, "Parameter 'process' is not of type 'ProcessStatement'.", "Got type 'str'.", "proc")
		self._assertRaises(ValueError, "Parameter 'pathLimit' is None.", None, process, None)
		self._assertRaises(TypeError, "Parameter 'pathLimit' is not of type 'int'.", "Got type 'str'.", process, "1")
		self._assertRaises(ValueError, "Parameter 'pathLimit' is less than 1.", "Got value '0'.", process, 0)
		self._assertRaises(
			TypeError, "Parameter 'resolver' is not of type 'NameResolver'.", "Got type 'str'.", process, 1, "r"
		)
