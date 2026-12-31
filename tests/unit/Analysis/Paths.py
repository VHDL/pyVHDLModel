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
"""Tests for the data model of execution paths: conditions, assignments and paths."""
from pyTooling.Testing          import Testcase

from pyVHDLModel.Analysis.Names import StaticValue
from pyVHDLModel.Analysis.Paths import ChoiceCondition, Decision, ExecutionPath, ExpressionCondition, PathAssignment, \
                                       SimpleNameCollector, iterateSequentialStatements
from pyVHDLModel.Association    import ParameterAssociationItem
from pyVHDLModel.Base           import Direction, RangeFromName, SimpleRange
from pyVHDLModel.Expression     import AndExpression, EqualExpression, IntegerLiteral, InverseExpression, \
                                       SubExpression, UnequalExpression
from pyVHDLModel.Name           import AttributeName, ParenthesisName, SelectedName, SimpleName
from pyVHDLModel.Sequential     import ForLoopStatement, IndexedChoice, NullStatement, RangedChoice
from pyVHDLModel.Symbol         import SimpleObjectOrFunctionCallSymbol

from tests.unit                 import _subtypeSymbol, _variableSymbol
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
