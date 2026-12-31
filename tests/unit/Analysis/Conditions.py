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
"""Tests for splitting conditions into a clock edge and literals, and for joining and simplifying literals."""
from pyTooling.Testing               import Testcase

from pyVHDLModel.Analysis.Conditions import ConditionLiteral, ConditionSplitter
from pyVHDLModel.Analysis.Names      import NameResolver
from pyVHDLModel.Analysis.Paths      import ExecutionPaths
from pyVHDLModel.Concurrent          import ProcessStatement
from pyVHDLModel.Expression          import AndExpression, InverseExpression, SubExpression, UnequalExpression
from pyVHDLModel.Name                import AttributeName, SimpleName
from pyVHDLModel.Sequential          import WaitStatement
from pyVHDLModel.Symbol              import SimpleObjectOrFunctionCallSymbol

from tests.unit.Analysis             import _case, _clocked, _equal, _if, _name, _value


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _splitter() -> ConditionSplitter:
	"""A new splitter."""
	return ConditionSplitter(NameResolver())


def _event(identifier: str) -> SimpleObjectOrFunctionCallSymbol:
	"""``<identifier>'event``"""
	return SimpleObjectOrFunctionCallSymbol(AttributeName("event", SimpleName(identifier)))


class Split(Testcase):
	"""Split the condition of the first execution path."""

	def _split(self, *statements, path: int = 0) -> tuple:
		"""The clock edge and the literals of the first condition of a path, each as key, negation and text."""
		condition =       ExecutionPaths(ProcessStatement(statements=statements)).Paths[path].Conditions[0]
		clock, literals = _splitter().Split(condition)

		return clock, [
			(literal.Key, literal.IsNegated, NameResolver().Format(literal.Expression)) for literal in literals
		]

	def test_NoClock(self) -> None:
		"""A condition and its negation have the same key."""
		statement = _if(_equal("a"), [])

		self.assertTupleEqual((None, [("a = '1'", False, "a = '1'")]), self._split(statement))
		self.assertTupleEqual((None, [("a = '1'", True, "a /= '1'")]), self._split(statement, path=1))
		self.assertTupleEqual((None, [("a = '1'", True, "a /= '1'")]), self._split(
			_if(UnequalExpression(_name("a"), _value("1")), [])
		))
		self.assertTupleEqual((None, [("a", True, "not a")]), self._split(_if(InverseExpression(_name("a")), [])))

	def test_Choices(self) -> None:
		"""The alternative ``others`` is the negation of all other choices."""
		statement = _case("m", (("A", "B"), []), (None, []))

		self.assertTupleEqual((None, [("m = A or m = B", False, "m = A or m = B")]), self._split(statement))
		self.assertTupleEqual((None, [("m = A or m = B", True, "m /= A and m /= B")]), self._split(statement, path=1))

	def test_ClockFunction(self) -> None:
		"""``rising_edge(clk)``, and its negation, which isn't a clock edge."""
		self.assertTupleEqual(("rising_edge(clk)", []), self._split(_clocked()))
		self.assertTupleEqual(
			(None, [("rising_edge(clk)", True, "not rising_edge(clk)")]), self._split(_clocked(), path=1)
		)

	def test_ClockEnable(self) -> None:
		"""``rising_edge(clk) and (a = '1' and b = '1')``"""
		edge =      _clocked().IfBranch.Condition
		condition = AndExpression(edge, SubExpression(AndExpression(_equal("a"), _equal("b"))))

		self.assertTupleEqual(("rising_edge(clk)", [
			("a = '1'", False, "a = '1'"),
			("b = '1'", False, "b = '1'")
		]), self._split(_if(condition, [])))

	def test_ClockEvent(self) -> None:
		"""``clk'event and clk = '1' and a = '1'``"""
		condition = AndExpression(AndExpression(_event("clk"), _equal("clk")), _equal("a"))

		self.assertTupleEqual(
			("clk'event and clk = '1'", [("a = '1'", False, "a = '1'")]), self._split(_if(condition, []))
		)

	def test_Wait(self) -> None:
		"""``wait until clk = '1';`` waits for an edge, ``wait until a = '1' and b = '1';`` for a condition."""
		self.assertTupleEqual(("clk = '1'", []), self._split(WaitStatement(condition=_equal("clk"))))
		self.assertIsNone(self._split(WaitStatement(condition=AndExpression(_equal("a"), _equal("b"))))[0])


class Terms(Testcase):
	"""Join and simplify conjunctions."""

	def _simplify(self, *terms) -> str:
		"""The simplified terms as text; each term is a string of names, an upper case letter is a negated name."""
		splitter = _splitter()
		literals = [[
			ConditionLiteral(
				name.lower(), name.isupper(), InverseExpression(_name(name.lower())) if name.isupper() else _name(name)
			) for name in term
		] for term in terms]

		return "|".join(
			"".join(literal.Key.upper() if literal.IsNegated else literal.Key for literal in term)
			for term in splitter.Simplify(literals)
		)

	def test_Simplify(self) -> None:
		"""``a and b or a and not b`` is ``a``."""
		self.assertEqual("ab", self._simplify("ab"))
		self.assertEqual("ab", self._simplify("ab", "ba"))
		self.assertEqual("a", self._simplify("ab", "aB"))
		self.assertEqual("a", self._simplify("abc", "abC", "aBc", "aBC"))
		self.assertEqual("ab|AB", self._simplify("ab", "AB"))
		self.assertEqual("", self._simplify("a", "A"))

	def test_Simplify_Alternatives(self) -> None:
		"""All alternatives of a case statement cover every value, two of three don't."""
		statement = _case("m", (("A", ), []), (("B", ), []), (None, []))
		paths =     ExecutionPaths(ProcessStatement(statements=[statement])).Paths
		splitter =  _splitter()
		terms =     [splitter.Split(path.Conditions[0])[1] for path in paths]

		self.assertListEqual([3, 3, 3], [term[0].AlternativeCount for term in terms])
		self.assertListEqual([()], splitter.Simplify(terms))
		self.assertEqual(2, len(splitter.Simplify(terms[:2])))

	def test_Join(self) -> None:
		"""Operators are written with the parentheses VHDL requires. The expressions aren't changed."""
		conjunction = AndExpression(_equal("a"), _equal("b"))
		literals =    [
			ConditionLiteral("", False, conjunction), ConditionLiteral("", False, _equal("c")),
			ConditionLiteral("", False, _equal("d"))
		]
		format =      NameResolver().Format

		self.assertEqual("a = '1' and b = '1' and c = '1'", format(_splitter().JoinTerms([literals[:2]])))
		self.assertEqual(
			"(a = '1' and b = '1' and c = '1') or d = '1'", format(_splitter().JoinTerms([literals[:2], literals[2:]]))
		)
		self.assertIsNone(conjunction.Parent)
