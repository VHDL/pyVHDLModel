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
"""
This module splits the conditions of execution paths into literals, joins them again, and simplifies the result.

A literal is a condition or its negation. A transition of a state machine has a disjunction of conjunctions of literals.
"""
from __future__                 import annotations

from typing                     import Iterable, Optional as Nullable

from pyTooling.Decorators       import export, readonly
from pyTooling.MetaClasses      import ExtendedType

from pyVHDLModel.Analysis.Names import NameResolver
from pyVHDLModel.Analysis.Paths import ChoiceCondition, ExpressionCondition, PathCondition
from pyVHDLModel.Base           import ExpressionUnion
from pyVHDLModel.Expression     import AndExpression, CharacterLiteral, EqualExpression, InverseExpression, \
                                       OrExpression, SubExpression, UnequalExpression
from pyVHDLModel.Name           import AttributeName, ParenthesisName, PredefinedAttribute
from pyVHDLModel.Sequential     import CaseStatement, SequentialSelectedSignalAssignment, SequentialStatement, \
                                       WaitStatement
from pyVHDLModel.Symbol         import Symbol


@export
class ConditionLiteral(metaclass=ExtendedType, slots=True):
	"""
	Represents a condition of a transition, or its negation, as an operand of a conjunction.
	"""

	_key:        str                            #: The condition without negation as VHDL text.
	_isNegated:  bool                           #: ``True``, if the condition is negated.
	_expression: ExpressionUnion                #: The condition including its negation.
	_statement:  Nullable[SequentialStatement]  #: The statement, whose alternative the condition selects.

	def __init__(
		self,
		key:        str,
		isNegated:  bool,
		expression: ExpressionUnion,
		statement:  Nullable[SequentialStatement] = None
	) -> None:
		"""
		Initializes a literal.

		:param key:        The condition without negation as VHDL text.
		:param isNegated:  ``True``, if the condition is negated.
		:param expression: The condition including its negation.
		:param statement:  Optional, the case statement or selected assignment, whose alternative the condition selects.
		                   Default: ``None``, another condition.
		"""
		super().__init__()

		self._key =        key
		self._isNegated =  isNegated
		self._expression = expression
		self._statement =  statement

	@readonly
	def Key(self) -> str:
		"""
		Read-only property to access the condition without negation as VHDL text (:attr:`_key`).

		:returns: The condition without negation.
		"""
		return self._key

	@readonly
	def IsNegated(self) -> bool:
		"""
		Check if the condition is negated (:attr:`_isNegated`).

		:returns: ``True``, if the condition is negated.
		"""
		return self._isNegated

	@readonly
	def Expression(self) -> ExpressionUnion:
		"""
		Read-only property to access the condition including its negation (:attr:`_expression`).

		:returns: The expression.
		"""
		return self._expression

	@readonly
	def AlternativeCount(self) -> int:
		"""
		Read-only property to return the number of alternatives of the statement (:attr:`_statement`).

		:returns: The number of alternatives; 2 for another condition, which is true or false.
		"""
		if self._statement is None:
			return 2
		elif isinstance(self._statement, CaseStatement):
			return len(self._statement._cases)
		elif isinstance(self._statement, SequentialSelectedSignalAssignment):
			return len(self._statement._selectedWaveforms)

		return len(self._statement._selectedExpressions)


@export
class ConditionSplitter(metaclass=ExtendedType, slots=True):
	"""
	Splits conditions of execution paths into a clock edge and literals.

	A splitter remembers the results, because many execution paths share a condition.
	"""

	_resolver: NameResolver                                                       #: Formats expressions.
	_results:  dict[PathCondition, tuple[Nullable[str], tuple[ConditionLiteral, ...]]]  #: Results of :meth:`Split`.

	def __init__(self, resolver: NameResolver) -> None:
		"""
		Initializes a splitter.

		:param resolver: The resolver formatting expressions.
		"""
		super().__init__()

		self._resolver = resolver
		self._results =  {}

	def Split(self, condition: PathCondition) -> tuple[Nullable[str], tuple[ConditionLiteral, ...]]:
		"""
		Split a condition into its clock edge and the other operands.

		The condition ``rising_edge(clk) and enable = '1'`` has both. A clock edge is ``rising_edge(clk)``,
		``falling_edge(clk)`` or ``clk'event and clk = '1'``; in a wait statement also ``clk = '1'``.

		:param condition: The condition.
		:returns:         A 2-tuple consisting of:

		                  * The clock edge as VHDL text, or ``None`` if there is none.
		                  * The other operands. Without a clock edge, it's the whole condition.
		"""
		try:
			return self._results[condition]
		except KeyError:
			pass

		clocks = []
		others = []
		if isinstance(condition, ExpressionCondition) and not condition._isNegated:
			operands = self.OperandsOf(condition._expression)
			events =   []
			for operand in operands:
				name = operand._name if isinstance(operand, Symbol) else None
				if isinstance(name, ParenthesisName):
					if name._prefix._normalizedIdentifier in ("rising_edge", "falling_edge"):
						clocks.append(operand)
						continue
				elif isinstance(name, AttributeName) and name._predefinedAttribute is PredefinedAttribute.Event:
					events.append(self._resolver.Format(name._prefix).lower())
					clocks.append(operand)
					continue

				others.append(operand)

			levels = [
				operand for operand in others
				if isinstance(operand, EqualExpression) and isinstance(operand._rightOperand, CharacterLiteral) and (
					self._resolver.Format(operand._leftOperand).lower() in events
					or (isinstance(condition._statement, WaitStatement) and len(operands) == 1)
				)
			]
			clocks.extend(levels)
			others = [operand for operand in others if operand not in levels]

		if len(clocks) > 0:
			text =     self._resolver.Format(self.JoinTerms([[ConditionLiteral("", False, operand) for operand in clocks]]))
			literals = tuple(ConditionLiteral(self._resolver.Format(operand), False, operand) for operand in others)
		else:
			text =     None
			literals = (self._LiteralOf(condition), )

		self._results[condition] = result = (text, literals)
		return result

	def _LiteralOf(self, condition: PathCondition) -> ConditionLiteral:
		"""
		Convert a condition to a literal, so a condition and its negation have the same key.

		:param condition: The condition.
		:returns:         The literal.
		"""
		expression = condition.ToExpression()
		isNegated =  False
		statement =  None
		if isinstance(condition, ChoiceCondition):
			statement = condition._statement
			isNegated = condition._isNegated
			positive =  expression if not isNegated else ChoiceCondition(
				condition._statement, condition._expression, condition._choices, False, condition._isMatching, (), ()
			).ToExpression()
		else:
			positive = expression
			while isinstance(positive, (SubExpression, InverseExpression)):
				if isinstance(positive, InverseExpression):
					isNegated = not isNegated

				positive = positive._operand

			if isinstance(positive, UnequalExpression):
				isNegated = not isNegated
				positive =  EqualExpression(positive._leftOperand.Copy(), positive._rightOperand.Copy())

		return ConditionLiteral(self._resolver.Format(positive), isNegated, expression, statement)

	@classmethod
	def OperandsOf(cls, expression: ExpressionUnion) -> list[ExpressionUnion]:
		"""
		Return the operands of a conjunction without parentheses, including nested conjunctions.

		:param expression: The expression.
		:returns:          List of the operands; the expression itself, if it isn't a conjunction.
		"""
		while isinstance(expression, SubExpression):
			expression = expression._operand

		if isinstance(expression, AndExpression):
			return [*cls.OperandsOf(expression._leftOperand), *cls.OperandsOf(expression._rightOperand)]

		return [expression]

	@classmethod
	def JoinTerms(cls, terms: Iterable[Iterable[ConditionLiteral]]) -> ExpressionUnion:
		"""
		Join literals to a disjunction of conjunctions like ``(a and b) or c``.

		:param terms: The conjunctions, each with at least one literal.
		:returns:     A new expression.
		"""
		disjunction = None
		for term in terms:
			conjunction = None
			for literal in term:
				for operand in cls.OperandsOf(literal._expression):
					operand =     operand.Copy()
					conjunction = operand if conjunction is None else AndExpression(conjunction, operand)

			disjunction = conjunction if disjunction is None else OrExpression(disjunction, conjunction)

		return disjunction

	@staticmethod
	def Simplify(terms: Iterable[tuple[ConditionLiteral, ...]]) -> list[tuple[ConditionLiteral, ...]]:
		"""
		Simplify a disjunction of conjunctions: ``a and b or a and not b`` is ``a``.

		Terms, which differ in one condition only, are merged, if they cover both values of the condition, or all
		alternatives of a case statement. This removes the conditions, which have no influence on the transition.

		:param terms: The conjunctions.
		:returns:     List of the merged conjunctions, each once.
		"""
		remaining = {}
		for term in terms:
			remaining.setdefault(frozenset((literal._key, literal._isNegated) for literal in term), term)

		isChanged = True
		while isChanged:
			isChanged = False
			similar =   {}
			for key, term in remaining.items():
				for literal in term:
					rest =    key - {(literal._key, literal._isNegated)}
					subject = literal._key if literal._statement is None else literal._statement
					similar.setdefault((rest, subject), {})[key] = literal

			for (rest, _), literals in similar.items():
				literal = next(iter(literals.values()))
				if len(literals) == literal.AlternativeCount and all(key in remaining for key in literals):
					term = remaining[next(iter(literals))]
					for key in literals:
						del remaining[key]

					remaining.setdefault(rest, tuple(other for other in term if other is not literal))
					isChanged = True

		return list(remaining.values())
