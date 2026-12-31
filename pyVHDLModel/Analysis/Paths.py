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
This module contains the data model of the execution paths through a process.

Each combination of branches of the if and case statements in a process is an execution path. An :class:`ExecutionPath`
has the conditions, which select the path, and the last value the path assigns to each target.

.. hint::

   See :ref:`high-level help <ANALYZE/Paths>` for explanations and usage examples.
"""
from __future__                  import annotations

from typing                      import Generator, Iterable, Mapping, Optional as Nullable

from pyTooling.Decorators        import export, readonly
from pyTooling.MetaClasses       import ExtendedType, abstractclass, abstractmethod

from pyVHDLModel.Analysis.Names  import StaticValue
from pyVHDLModel.Base            import BaseChoice, Direction, ExpressionUnion, SimpleRange
from pyVHDLModel.Expression      import AndExpression, EqualExpression, GreaterEqualExpression, GreaterThanExpression, \
                                        InverseExpression, LessEqualExpression, LessThanExpression, \
                                        MatchingEqualExpression, MatchingUnequalExpression, OrExpression, \
                                        SubExpression, UnequalExpression
from pyVHDLModel.Formatting.VHDL import VHDLWriter
from pyVHDLModel.Name            import AttributeName, PredefinedAttribute, SimpleName
from pyVHDLModel.Sequential      import CaseStatement, IfStatement, IndexedChoice, LoopStatement, SequentialStatement
from pyVHDLModel.Symbol          import AggregateSymbol, SimpleObjectOrFunctionCallSymbol, Symbol, VariableSymbol
from pyVHDLModel.Visitor         import Visitor


@export
def iterateSequentialStatements(
	statements: Iterable[SequentialStatement]
) -> Generator[SequentialStatement, None, None]:
	"""
	Iterate sequential statements and the statements nested in them: in branches, case alternatives and loops.

	:param statements: The sequential statements.
	:returns:          A generator to iterate the statements depth-first, in source order.
	"""
	for statement in statements:
		yield statement

		if isinstance(statement, IfStatement):
			for branch in (statement._ifBranch, *statement._elsifBranches):
				yield from iterateSequentialStatements(branch._statements)

			if statement._elseBranch is not None:
				yield from iterateSequentialStatements(statement._elseBranch._statements)
		elif isinstance(statement, CaseStatement):
			for case in statement._cases:
				yield from iterateSequentialStatements(case._statements)
		elif isinstance(statement, LoopStatement):
			yield from iterateSequentialStatements(statement._statements)


@export
def iterateAssignedTargets(target: Symbol) -> Generator[Symbol, None, None]:
	"""
	Iterate the signals or variables, which the target of an assignment names: the target itself, or the ones in an
	aggregate, also in nested aggregates.

	:param target: The target of the assignment.
	:returns:      A generator to iterate the symbols of the assigned signals or variables, in source order.
	"""
	if isinstance(target, AggregateSymbol):
		for part in target.Targets:
			yield from iterateAssignedTargets(part)
	else:
		yield target


@export
class SimpleNameCollector(Visitor):
	"""
	Collects the normalized identifiers of all simple names in an expression, including the prefixes of other names.
	"""

	_identifiers: dict[str, None]  #: The normalized identifiers as keys, in source order.

	def __init__(self) -> None:
		"""
		Initializes a collector without identifiers.
		"""
		super().__init__()

		self._identifiers = {}

	def VisitSimpleName(self, name: SimpleName) -> None:
		"""
		Collect the identifier of a simple name.

		:param name: The simple name.
		"""
		self._identifiers[name._normalizedIdentifier] = None

	@readonly
	def Identifiers(self) -> tuple[str, ...]:
		"""
		Read-only property to return the collected identifiers (:attr:`_identifiers`).

		:returns: A tuple containing the normalized identifiers, each once, in source order.
		"""
		return tuple(self._identifiers)


@export
class Decision(metaclass=ExtendedType, slots=True):
	"""
	Represents what a condition says about the value of an expression.

	For example, the choices ``when fast | slow`` say about ``mode``, that its value is ``fast`` or ``slow``. Decisions
	are compared to find execution paths, which can't be executed.
	"""

	_subject:   str                      #: The normalized expression.
	_values:    tuple[StaticValue, ...]  #: The values of the expression, or the excluded values.
	_isNegated: bool                     #: ``True``, if the expression has none of the values.
	_names:     frozenset[str]           #: Normalized simple names the decision depends on.

	def __init__(self, subject: str, values: tuple[StaticValue, ...], isNegated: bool, names: Iterable[str]) -> None:
		"""
		Initializes a decision.

		:param subject:   The normalized expression.
		:param values:    The values of the expression, or the excluded values.
		:param isNegated: ``True``, if the expression has none of the values.
		:param names:     Normalized simple names the decision depends on.
		"""
		super().__init__()

		self._subject =   subject
		self._values =    values
		self._isNegated = isNegated
		self._names =     frozenset(names)

	def Allows(self, value: StaticValue) -> bool:
		"""
		Check if the expression may have a value.

		:param value: The value.
		:returns:     ``False``, if the decision excludes the value, otherwise ``True``.
		"""
		if self._isNegated:
			return all(excluded._key != value._key for excluded in self._values)

		return any(
			allowed._key == value._key or not (allowed._isKnown and value._isKnown)
			for allowed in self._values
		)

	def Contradicts(self, other: Decision) -> bool:
		"""
		Check if two decisions about the same expression exclude each other.

		:param other: The other decision.
		:returns:     ``True``, if both decisions can't hold together.
		"""
		if self._subject != other._subject or (self._isNegated and other._isNegated):
			return False
		elif self._isNegated:
			return not any(self.Allows(value) for value in other._values)

		return not any(other.Allows(value) for value in self._values)


@export
@abstractclass
class PathCondition(metaclass=ExtendedType, slots=True):
	"""
	Represents a condition selecting an execution path. A path takes a branch, because the condition holds.

	.. seealso::

	   * :class:`Expression condition <pyVHDLModel.Analysis.Paths.ExpressionCondition>`
	   * :class:`Choice condition <pyVHDLModel.Analysis.Paths.ChoiceCondition>`
	"""

	_statement: SequentialStatement        #: The statement containing the condition.
	_isNegated: bool                       #: ``True``, if the path is taken, because the written condition doesn't hold.
	_decisions: tuple[Decision, ...]       #: What the condition says about the values of expressions.
	_enclosing: tuple[PathCondition, ...]  #: The conditions enclosing the statement or the branch.

	def __init__(
		self,
		statement: SequentialStatement,
		isNegated: bool,
		decisions: Iterable[Decision],
		enclosing: Iterable[PathCondition]
	) -> None:
		"""
		Initializes a condition of an execution path.

		:param statement: The statement containing the condition.
		:param isNegated: ``True``, if the path is taken, because the written condition doesn't hold.
		:param decisions: What the condition says about the values of expressions.
		:param enclosing: The conditions enclosing the statement, and the negated conditions of the branches before.
		"""
		super().__init__()

		self._statement = statement
		self._isNegated = isNegated
		self._decisions = tuple(decisions)
		self._enclosing = tuple(enclosing)

	@readonly
	def Statement(self) -> SequentialStatement:
		"""
		Read-only property to access the statement containing the condition (:attr:`_statement`).

		:returns: The statement.
		"""
		return self._statement

	@readonly
	def IsNegated(self) -> bool:
		"""
		Check if the path is taken, because the written condition doesn't hold (:attr:`_isNegated`).

		:returns: ``True``, if the written condition doesn't hold.
		"""
		return self._isNegated

	@readonly
	def Decisions(self) -> tuple[Decision, ...]:
		"""
		Read-only property to access what the condition says about the values of expressions (:attr:`_decisions`).

		:returns: A tuple containing the decisions.
		"""
		return self._decisions

	@readonly
	def Enclosing(self) -> tuple[PathCondition, ...]:
		"""
		Read-only property to access the conditions, under which this condition is evaluated (:attr:`_enclosing`).

		These are the conditions enclosing the statement. For a further branch of an if statement, the negated conditions of
		the branches before are among them.

		:returns: A tuple containing the conditions, in source order.
		"""
		return self._enclosing

	@abstractmethod
	def ToExpression(self) -> ExpressionUnion:
		"""
		Convert the condition to a VHDL expression, which is true on the path.

		:returns: A new expression.
		"""

	def __str__(self) -> str:
		"""
		Formats the condition as VHDL text.

		**Format:** ``count /= 7``

		:returns: Formatted condition.
		"""
		return VHDLWriter().Format(self.ToExpression())


@export
class ExpressionCondition(PathCondition):
	"""
	Represents a Boolean expression, which is true on the path, or false (:attr:`IsNegated`).

	It's the condition of an if statement, of a wait statement, or of a conditional assignment.
	"""

	_expression: ExpressionUnion  #: The expression as written.

	def __init__(
		self,
		statement:  SequentialStatement,
		expression: ExpressionUnion,
		isNegated:  bool,
		decisions:  Iterable[Decision],
		enclosing:  Iterable[PathCondition]
	) -> None:
		"""
		Initializes a condition from an expression.

		:param statement:  The statement containing the expression.
		:param expression: The expression as written.
		:param isNegated:  ``True``, if the expression is false on the path.
		:param decisions:  What the condition says about the values of expressions.
		:param enclosing:  The conditions enclosing the statement, and the negated conditions of the branches before.
		"""
		super().__init__(statement, isNegated, decisions, enclosing)

		self._expression = expression

	@readonly
	def Expression(self) -> ExpressionUnion:
		"""
		Read-only property to access the expression as written (:attr:`_expression`).

		:returns: The expression.
		"""
		return self._expression

	def ToExpression(self) -> ExpressionUnion:
		"""
		Convert the condition to a VHDL expression, which is true on the path.

		The negation of ``a = b`` is ``a /= b``, the one of ``not a`` is ``a``. Every other expression is written after
		``not``.

		:returns: A new expression.
		"""
		expression = self._expression
		while isinstance(expression, SubExpression):
			expression = expression._operand

		if not self._isNegated:
			return expression.Copy()
		elif isinstance(expression, EqualExpression):
			return UnequalExpression(expression._leftOperand.Copy(), expression._rightOperand.Copy())
		elif isinstance(expression, UnequalExpression):
			return EqualExpression(expression._leftOperand.Copy(), expression._rightOperand.Copy())
		elif isinstance(expression, InverseExpression):
			expression = expression._operand
			while isinstance(expression, SubExpression):
				expression = expression._operand

			return expression.Copy()

		return InverseExpression(expression.Copy())


@export
class ChoiceCondition(PathCondition):
	"""
	Represents the choices of the alternative selected on the path.

	It's an alternative of a case statement or of a selected assignment. The alternative ``others`` is a negated condition
	(:attr:`IsNegated`), whose choices are those of all other alternatives.
	"""

	_expression: ExpressionUnion         #: The selecting expression, e.g. of a case statement.
	_choices:    tuple[BaseChoice, ...]  #: The choices of the alternative, or for ``others`` those of all others.
	_isMatching: bool                    #: ``True`` for a matching case statement or a matching selected assignment.

	def __init__(
		self,
		statement:  SequentialStatement,
		expression: ExpressionUnion,
		choices:    Iterable[BaseChoice],
		isNegated:  bool,
		isMatching: bool,
		decisions:  Iterable[Decision],
		enclosing:  Iterable[PathCondition]
	) -> None:
		"""
		Initializes a condition from the choices of an alternative.

		:param statement:  The case statement or selected assignment.
		:param expression: The selecting expression.
		:param choices:    The choices of the alternative, or for ``others`` the choices of all other alternatives.
		:param isNegated:  ``True`` for the alternative ``others``.
		:param isMatching: ``True`` for a matching case statement or a matching selected assignment.
		:param decisions:  What the condition says about the values of expressions.
		:param enclosing:  The conditions enclosing the statement.
		"""
		super().__init__(statement, isNegated, decisions, enclosing)

		self._expression = expression
		self._choices =    tuple(choices)
		self._isMatching = isMatching

	@readonly
	def Expression(self) -> ExpressionUnion:
		"""
		Read-only property to access the selecting expression (:attr:`_expression`).

		:returns: The expression.
		"""
		return self._expression

	@readonly
	def Choices(self) -> tuple[BaseChoice, ...]:
		"""
		Read-only property to access the choices (:attr:`_choices`).

		:returns: A tuple containing the choices of the alternative, or for ``others`` those of all other alternatives.
		"""
		return self._choices

	@readonly
	def IsMatching(self) -> bool:
		"""
		Check if the condition belongs to a matching case statement or a matching selected assignment (:attr:`_isMatching`).

		:returns: ``True`` for ``case?`` and ``select?``.
		"""
		return self._isMatching

	def ToExpression(self) -> ExpressionUnion:
		"""
		Convert the condition to a VHDL expression, which is true on the path.

		The choices ``when A | B`` of ``case s is`` are ``s = A or s = B``, the alternative ``others`` is
		``s /= A and s /= B``. A range ``A to C`` is ``s >= A and s <= C``.

		:returns: A new expression.
		"""
		selector = self._expression
		while isinstance(selector, SubExpression):
			selector = selector._operand

		result = None
		for choice in self._choices:
			if isinstance(choice, IndexedChoice):
				if self._isMatching:
					relation = MatchingUnequalExpression if self._isNegated else MatchingEqualExpression
				else:
					relation = UnequalExpression if self._isNegated else EqualExpression

				expression = relation(selector.Copy(), choice._expression.Copy())
			else:
				lower, upper = self._BoundsOf(choice)
				if self._isNegated:
					expression = OrExpression(
						LessThanExpression(selector.Copy(), lower),
						GreaterThanExpression(selector.Copy(), upper)
					)
				else:
					expression = AndExpression(
						GreaterEqualExpression(selector.Copy(), lower),
						LessEqualExpression(selector.Copy(), upper)
					)

			if result is None:
				result = expression
			elif self._isNegated:
				result = AndExpression(result, expression)
			else:
				result = OrExpression(result, expression)

		return result

	@staticmethod
	def _BoundsOf(choice: BaseChoice) -> tuple[ExpressionUnion, ExpressionUnion]:
		"""
		Return the bounds of a choice given by a range.

		The bounds of a range attribute ``v'range`` are ``v'low`` and ``v'high``, the ones of a subtype ``T`` are ``T'low``
		and ``T'high``.

		:param choice: The choice.
		:returns:      A 2-tuple consisting of:

		               * The lower bound, a new expression.
		               * The upper bound, a new expression.
		"""
		if isinstance(rng := choice._range, SimpleRange):
			if rng._direction is Direction.To:
				return rng._leftBound.Copy(), rng._rightBound.Copy()

			return rng._rightBound.Copy(), rng._leftBound.Copy()

		name = rng._symbol._name
		if isinstance(name, AttributeName) and name._predefinedAttribute in (
			PredefinedAttribute.Range, PredefinedAttribute.ReverseRange
		):
			name = name._prefix

		return (
			SimpleObjectOrFunctionCallSymbol(AttributeName("low", name.Copy())),
			SimpleObjectOrFunctionCallSymbol(AttributeName("high", name.Copy()))
		)


@export
class PathAssignment(metaclass=ExtendedType, slots=True):
	"""
	Represents the assignment of a value to a target on an execution path.
	"""

	_statement:  SequentialStatement        #: The statement assigning the target.
	_target:     Symbol                     #: The assigned signal or variable, or a part of it.
	_value:      Nullable[ExpressionUnion]  #: The assigned value, or ``None`` if it isn't known.
	_conditions: tuple[PathCondition, ...]  #: The conditions enclosing the statement.

	def __init__(
		self,
		statement:  SequentialStatement,
		target:     Symbol,
		value:      Nullable[ExpressionUnion],
		conditions: Iterable[PathCondition]
	) -> None:
		"""
		Initializes an assignment on an execution path.

		:param statement:  The statement assigning the target.
		:param target:     The assigned signal or variable, or a part of it.
		:param value:      The assigned value, or ``None`` if it isn't known.
		:param conditions: The conditions enclosing the statement.
		"""
		super().__init__()

		self._statement =  statement
		self._target =     target
		self._value =      value
		self._conditions = tuple(conditions)

	@readonly
	def Statement(self) -> SequentialStatement:
		"""
		Read-only property to access the statement assigning the target (:attr:`_statement`).

		:returns: The assignment statement, or the loop statement containing it.
		"""
		return self._statement

	@readonly
	def Target(self) -> Symbol:
		"""
		Read-only property to access the assigned signal or variable, or a part of it (:attr:`_target`).

		:returns: The target.
		"""
		return self._target

	@readonly
	def Value(self) -> Nullable[ExpressionUnion]:
		"""
		Read-only property to access the assigned value (:attr:`_value`).

		:returns: The value, or ``None`` if it isn't known, e.g. for an assignment in a loop.
		"""
		return self._value

	@readonly
	def Conditions(self) -> tuple[PathCondition, ...]:
		"""
		Read-only property to access the conditions enclosing the statement (:attr:`_conditions`).

		These are the conditions of the if and case statements around the statement, and of the wait statements before it.
		The conditions of an if statement, which ends before the statement, aren't among them.

		:returns: A tuple containing the conditions, in source order.
		"""
		return self._conditions

	def __str__(self) -> str:
		"""
		Formats the assignment as VHDL text.

		**Format:** ``state <= ST_IDLE``, ``count := 0``, or ``data <= ?`` if the value isn't known

		:returns: Formatted assignment.
		"""
		writer =    VHDLWriter()
		delimiter = ":=" if isinstance(self._target, VariableSymbol) else "<="
		value =     "?" if self._value is None else writer.Format(self._value)

		return f"{writer.Format(self._target)} {delimiter} {value}"


@export
class ExecutionPath(metaclass=ExtendedType, slots=True):
	"""
	Represents an execution path through a process: the conditions selecting it, and the last assignment to each target.
	"""

	_conditions:  tuple[PathCondition, ...]  #: The conditions selecting this path, in source order.
	_assignments: dict[str, PathAssignment]  #: The last assignment to each target, by the target's normalized VHDL text.
	_decisions:   tuple[Decision, ...]       #: Decisions of the conditions, which are still valid at the end of the path.

	def __init__(
		self,
		conditions:  Iterable[PathCondition],
		assignments: Mapping[str, PathAssignment],
		decisions:   Iterable[Decision]
	) -> None:
		"""
		Initializes an execution path.

		:param conditions:  The conditions selecting this path, in source order.
		:param assignments: The last assignment to each target, by the target's normalized VHDL text.
		:param decisions:   Decisions of the conditions, which are still valid at the end of the path.
		"""
		super().__init__()

		self._conditions =  tuple(conditions)
		self._assignments = dict(assignments)
		self._decisions =   tuple(decisions)

	@readonly
	def Conditions(self) -> tuple[PathCondition, ...]:
		"""
		Read-only property to access the conditions selecting this path (:attr:`_conditions`).

		:returns: A tuple containing the conditions, in source order; empty, if the path is always taken.
		"""
		return self._conditions

	@readonly
	def Assignments(self) -> dict[str, PathAssignment]:
		"""
		Read-only property to access the last assignment to each target (:attr:`_assignments`).

		:returns: Dictionary of the assignments, indexed by the target's VHDL text in lower case.
		"""
		return self._assignments

	def __str__(self) -> str:
		"""
		Formats the execution path as its conditions and its assignments.

		**Format:** ``rising_edge(clk), rst /= '1' => count <= count + 1``

		:returns: Formatted execution path.
		"""
		conditions =  ", ".join(str(condition) for condition in self._conditions)
		assignments = ", ".join(str(assignment) for assignment in self._assignments.values())

		return f"{conditions} => {assignments}"
