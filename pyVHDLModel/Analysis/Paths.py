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
This module contains the enumeration of the execution paths through a process.

A process is executed symbolically: each combination of branches of its if and case statements is an execution path. An
:class:`ExecutionPath` has the conditions, which select the path, and the last value the path assigns to each target.

.. hint::

   See :ref:`high-level help <ANALYZE/Paths>` for explanations and usage examples.
"""
from __future__                  import annotations

from typing                      import Generator, Iterable, Mapping, Optional as Nullable, Union

from pyTooling.Common            import getFullyQualifiedName
from pyTooling.Decorators        import export, readonly
from pyTooling.MetaClasses       import ExtendedType, abstractclass, abstractmethod
from pyTooling.Warning           import WarningCollector

from pyVHDLModel.Analysis.Names  import NameResolver, StaticValue
from pyVHDLModel.Base            import BaseChoice, Direction, ExpressionUnion, SimpleRange, WaveformElement
from pyVHDLModel.Common          import AssignmentMixin, OthersSelectedExpression, OthersSelectedWaveform
from pyVHDLModel.Concurrent      import ProcessStatement
from pyVHDLModel.Exception       import VHDLModelException
from pyVHDLModel.Expression      import AndExpression, EqualExpression, GreaterEqualExpression, GreaterThanExpression, \
                                        InverseExpression, LessEqualExpression, LessThanExpression, \
                                        MatchingEqualExpression, MatchingUnequalExpression, OrExpression, \
                                        SubExpression, UnequalExpression
from pyVHDLModel.Formatting.VHDL import VHDLWriter
from pyVHDLModel.Name            import AttributeName, PredefinedAttribute, SimpleName
from pyVHDLModel.Object          import SharedVariable, Signal, Variable
from pyVHDLModel.Sequential      import CaseStatement, IfStatement, IndexedChoice, LoopStatement, NullStatement, \
                                        OthersCase, SequentialAssertStatement, SequentialConditionalSignalAssignment, \
                                        SequentialConditionalVariableAssignment, SequentialReportStatement, \
                                        SequentialSelectedSignalAssignment, SequentialSelectedVariableAssignment, \
                                        SequentialSimpleSignalAssignment, SequentialStatement, \
                                        SequentialVariableAssignment, WaitStatement
from pyVHDLModel.Subprogram      import Function
from pyVHDLModel.Symbol          import AggregateSymbol, SimpleObjectOrFunctionCallSymbol, Symbol, VariableSymbol
from pyVHDLModel.Visitor         import Visitor
from pyVHDLModel.Warning         import PathLimitWarning, UninterpretedStatementWarning


__all__ = ["ObjectKey", "AssignedValues"]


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


_Body = Union[Iterable[SequentialStatement], ExpressionUnion, None]
"""
Body of a branch or alternative: the statements of an if or case statement, or the value of a conditional or selected
assignment (``None`` if it isn't known).
"""


class _PathLimitExceeded(VHDLModelException):
	"""Raised inside of :class:`ExecutionPaths` to stop the enumeration."""


@export
class ExecutionPaths(metaclass=ExtendedType, slots=True):
	"""
	Represents all execution paths through a process, from its first statement to its last one.

	.. rubric:: Algorithm

	The statements are executed symbolically for a growing list of paths:

	* An if statement continues each path once per branch, and once without a branch, if it has no else branch. A path
	  taking a branch gets the branch's condition, and the negated conditions of the branches before it.
	* A case statement continues each path once per alternative.
	* A signal or variable assignment sets the assigned value of its target. An assignment to the whole object replaces
	  the values assigned to its parts before. A conditional or selected assignment continues each path like an if or case
	  statement.
	* A wait statement with a condition adds its condition.

	A path, whose conditions contradict each other, is dropped: e.g. two case statements on the same signal can't take
	different alternatives in one execution of the process. Conditions are compared, as long as no variable they read is
	assigned between them.

	A statement, which can't be interpreted, is skipped and reported: a procedure call, a loop, a force or release
	assignment. The values of targets assigned in a loop aren't known.
	"""

	_process:    ProcessStatement           #: The process.
	_pathLimit:  int                        #: Maximum number of execution paths.
	_paths:      tuple[ExecutionPath, ...]  #: The execution paths.
	_isComplete: bool                       #: ``False``, if the process has more paths than the limit.
	_resolver:   NameResolver               #: Resolves names in conditions and choices.
	_waitCount:  int                        #: Number of wait statements interpreted.

	def __init__(
		self,
		process:   ProcessStatement,
		pathLimit: int = 20000,
		resolver:  Nullable[NameResolver] = None
	) -> None:
		"""
		Initializes the execution paths of a process by executing it symbolically.

		:param process:                        The process.
		:param pathLimit:                      Optional, maximum number of execution paths. Default: ``20000``.
		:param resolver:                       Optional, resolver for names in conditions and choices, shared by several
		                                       processes. Default: ``None``, a new resolver.
		:raises ValueError:                    If parameter 'process' is None.
		:raises TypeError:                     If parameter 'process' is not of type
		                                       :class:`~pyVHDLModel.Concurrent.ProcessStatement`.
		:raises ValueError:                    If parameter 'pathLimit' is None.
		:raises TypeError:                     If parameter 'pathLimit' is not of type :class:`int`.
		:raises ValueError:                    If parameter 'pathLimit' is less than 1.
		:raises TypeError:                     If parameter 'resolver' is not of type
		                                       :class:`~pyVHDLModel.Analysis.Names.NameResolver`.
		:raises UnhandledCriticalWarningError: If the process has more paths than the limit, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.PathLimitWarning`.
		:raises UnhandledCriticalWarningError: If a statement can't be interpreted, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UninterpretedStatementWarning`.
		"""
		super().__init__()

		if process is None:
			raise ValueError("Parameter 'process' is None.")
		elif not isinstance(process, ProcessStatement):
			ex = TypeError("Parameter 'process' is not of type 'ProcessStatement'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(process)}'.")
			raise ex

		if pathLimit is None:
			raise ValueError("Parameter 'pathLimit' is None.")
		elif not isinstance(pathLimit, int) or isinstance(pathLimit, bool):
			ex = TypeError("Parameter 'pathLimit' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(pathLimit)}'.")
			raise ex
		elif pathLimit < 1:
			ex = ValueError("Parameter 'pathLimit' is less than 1.")
			ex.add_note(f"Got value '{pathLimit}'.")
			raise ex

		if resolver is None:
			resolver = NameResolver()
		elif not isinstance(resolver, NameResolver):
			ex = TypeError("Parameter 'resolver' is not of type 'NameResolver'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(resolver)}'.")
			raise ex

		self._process =    process
		self._pathLimit =  pathLimit
		self._paths =      ()
		self._isComplete = False
		self._resolver =   resolver
		self._waitCount =  0

		try:
			self._paths = tuple(self._ExecuteStatements(process._statements, [ExecutionPath((), {}, ())], ()))
		except _PathLimitExceeded:
			warning = PathLimitWarning(
				f"Process '{self._ProcessName}' has more than {pathLimit} execution paths.",
				process=process,
				pathLimit=pathLimit
			)
			warning.add_note("Raise the path limit, or split the process.")
			WarningCollector.Raise(warning)
		else:
			self._isComplete = True

	@readonly
	def Process(self) -> ProcessStatement:
		"""
		Read-only property to access the process (:attr:`_process`).

		:returns: The process.
		"""
		return self._process

	@readonly
	def PathLimit(self) -> int:
		"""
		Read-only property to access the maximum number of execution paths (:attr:`_pathLimit`).

		:returns: The maximum number of execution paths.
		"""
		return self._pathLimit

	@readonly
	def Paths(self) -> tuple[ExecutionPath, ...]:
		"""
		Read-only property to access the execution paths (:attr:`_paths`).

		:returns: A tuple containing the execution paths, in source order of the branches; empty, if the process has more
		          paths than the limit.
		"""
		return self._paths

	@readonly
	def PathCount(self) -> int:
		"""
		Read-only property to return the number of execution paths.

		:returns: The number of execution paths.
		"""
		return len(self._paths)

	@readonly
	def IsComplete(self) -> bool:
		"""
		Check if all execution paths were enumerated (:attr:`_isComplete`).

		:returns: ``False``, if the process has more paths than the limit.
		"""
		return self._isComplete

	@readonly
	def _ProcessName(self) -> str:
		"""
		Read-only property to return the label of the process for messages.

		:returns: The label, or ``?`` if the process has none.
		"""
		return "?" if self._process._label is None else self._process._label

	def _ExecuteStatements(
		self,
		statements: Iterable[SequentialStatement],
		paths:      list[ExecutionPath],
		enclosing:  tuple[PathCondition, ...]
	) -> list[ExecutionPath]:
		"""
		Execute sequential statements symbolically.

		More paths than the limit stop the enumeration by an exception, which :meth:`__init__` handles.

		:param statements: The statements.
		:param paths:      The paths reaching the first statement.
		:param enclosing:  The conditions enclosing the statements.
		:returns:          The paths after the last statement.
		"""
		for statement in statements:
			if len(paths) == 0:
				break
			elif isinstance(statement, IfStatement):
				branches = [
					(branch._condition, branch._statements)
					for branch in (statement._ifBranch, *statement._elsifBranches)
				]
				if statement._elseBranch is not None:
					branches.append((None, statement._elseBranch._statements))

				paths = self._ExecuteBranches(statement, branches, paths, enclosing)
			elif isinstance(statement, CaseStatement):
				alternatives = [
					(None if isinstance(case, OthersCase) else case._choices, case._statements)
					for case in statement._cases
				]
				paths = self._ExecuteAlternatives(
					statement, statement._expression, statement._isMatching, alternatives, paths, enclosing
				)
			elif isinstance(statement, AssignmentMixin):
				paths = self._ExecuteAssignment(statement, paths, enclosing)
			elif isinstance(statement, WaitStatement):
				paths, enclosing = self._ExecuteWait(statement, paths, enclosing)
			elif not isinstance(statement, (NullStatement, SequentialReportStatement, SequentialAssertStatement)):
				self._SkipStatement(statement, paths, enclosing)

			if len(paths) > self._pathLimit:
				raise _PathLimitExceeded(f"More than {self._pathLimit} execution paths.")

		return paths

	def _ExecuteBranches(
		self,
		statement: SequentialStatement,
		branches:  Iterable[tuple[Nullable[ExpressionUnion], _Body]],
		paths:     list[ExecutionPath],
		enclosing: tuple[PathCondition, ...]
	) -> list[ExecutionPath]:
		"""
		Execute the branches of an if statement or of a conditional assignment.

		:param statement: The statement.
		:param branches:  The branches, each as a 2-tuple of its condition (``None`` for ``else``), and its statements or
		                  the value it assigns.
		:param paths:     The paths reaching the statement.
		:param enclosing: The conditions enclosing the statement.
		:returns:         The paths after the statement.
		"""
		result = []
		for expression, body in branches:
			if expression is None:
				result.extend(self._ExecuteBody(statement, body, paths, enclosing))
				paths = []
				break

			names =     self._NamesOf(expression)
			decisions = self._DecisionsOf(expression, False, names)
			condition = ExpressionCondition(statement, expression, False, decisions, enclosing)
			decisions = self._DecisionsOf(expression, True, names)
			negation =  ExpressionCondition(statement, expression, True, decisions, enclosing)
			result.extend(self._ExecuteBody(
				statement, body, self._TakeCondition(paths, condition), (*enclosing, condition)
			))
			paths =     self._TakeCondition(paths, negation)
			enclosing = (*enclosing, negation)

		result.extend(paths)
		return result

	def _ExecuteAlternatives(
		self,
		statement:    SequentialStatement,
		expression:   ExpressionUnion,
		isMatching:   bool,
		alternatives: Iterable[tuple[Nullable[Iterable[BaseChoice]], _Body]],
		paths:        list[ExecutionPath],
		enclosing:    tuple[PathCondition, ...]
	) -> list[ExecutionPath]:
		"""
		Execute the alternatives of a case statement or of a selected assignment.

		:param statement:    The statement.
		:param expression:   The selecting expression.
		:param isMatching:   ``True`` for a matching case statement or a matching selected assignment.
		:param alternatives: The alternatives, each as a 2-tuple of its choices (``None`` for ``others``), and its
		                     statements or the value it assigns.
		:param paths:        The paths reaching the statement.
		:param enclosing:    The conditions enclosing the statement.
		:returns:            The paths after the statement.
		"""
		result =        []
		subject =       self._SubjectOf(expression)
		names =         self._NamesOf(expression)
		listedChoices = []
		listedValues =  []
		for choices, body in alternatives:
			if isNegated := choices is None:
				choices = listedChoices
				values =  listedValues
			else:
				values = []
				for choice in choices:
					if (choiceValues := self._resolver.ValuesOf(choice, self._process)) is None:
						values = None
						break

					values.extend(choiceValues)

				listedChoices.extend(choices)
				if values is not None:
					listedValues.extend(values)

			if len(choices) == 0:
				# 'others' is the only alternative.
				result.extend(self._ExecuteBody(statement, body, paths, enclosing))
				continue

			decisions = ()
			if values is not None and not isMatching and names is not None:
				decisions = (Decision(subject, tuple(values), isNegated, names), )

			condition = ChoiceCondition(statement, expression, choices, isNegated, isMatching, decisions, enclosing)
			result.extend(self._ExecuteBody(
				statement, body, self._TakeCondition(paths, condition), (*enclosing, condition)
			))

		return result

	def _ExecuteBody(
		self,
		statement: SequentialStatement,
		body:      _Body,
		paths:     list[ExecutionPath],
		enclosing: tuple[PathCondition, ...]
	) -> list[ExecutionPath]:
		"""
		Execute the statements of a branch or alternative, or assign the value of a conditional or selected assignment.

		:param statement: The statement containing the branch or alternative.
		:param body:      The statements, or the assigned value.
		:param paths:     The paths taking the branch or alternative.
		:param enclosing: The conditions enclosing the body.
		:returns:         The paths after the body.
		"""
		if isinstance(statement, AssignmentMixin):
			return self._Assign(statement, body, paths, enclosing)

		return self._ExecuteStatements(body, paths, enclosing)

	def _ExecuteAssignment(
		self,
		statement: SequentialStatement,
		paths:     list[ExecutionPath],
		enclosing: tuple[PathCondition, ...]
	) -> list[ExecutionPath]:
		"""
		Execute a signal or variable assignment.

		:param statement: The assignment.
		:param paths:     The paths reaching the assignment.
		:param enclosing: The conditions enclosing the assignment.
		:returns:         The paths after the assignment.
		"""
		if isinstance(statement, SequentialSimpleSignalAssignment):
			return self._Assign(statement, self._ValueOf(statement, statement._waveform), paths, enclosing)
		elif isinstance(statement, SequentialVariableAssignment):
			return self._Assign(statement, statement._expression, paths, enclosing)
		elif isinstance(statement, SequentialConditionalSignalAssignment):
			branches = [
				(waveform._condition, self._ValueOf(statement, waveform._waveform))
				for waveform in statement._conditionalWaveforms
			]
			return self._ExecuteBranches(statement, branches, paths, enclosing)
		elif isinstance(statement, SequentialConditionalVariableAssignment):
			branches = [
				(alternative._condition, alternative._expression) for alternative in statement._conditionalExpressions
			]
			return self._ExecuteBranches(statement, branches, paths, enclosing)
		elif isinstance(statement, SequentialSelectedSignalAssignment):
			alternatives = [
				(
					None if isinstance(waveform, OthersSelectedWaveform) else waveform._choices,
					self._ValueOf(statement, waveform._waveform)
				)
				for waveform in statement._selectedWaveforms
			]
		elif isinstance(statement, SequentialSelectedVariableAssignment):
			alternatives = [
				(
					None if isinstance(alternative, OthersSelectedExpression) else alternative._choices,
					alternative._expression
				)
				for alternative in statement._selectedExpressions
			]
		else:
			self._SkipStatement(statement, paths, enclosing)
			return paths

		return self._ExecuteAlternatives(
			statement, statement._expression, statement._isMatching, alternatives, paths, enclosing
		)

	def _ExecuteWait(
		self,
		statement: WaitStatement,
		paths:     list[ExecutionPath],
		enclosing: tuple[PathCondition, ...]
	) -> tuple[list[ExecutionPath], tuple[PathCondition, ...]]:
		"""
		Execute a wait statement.

		A wait statement without condition and timeout has no effect at the end of the process: the process waits for its
		signals, as with a sensitivity list.

		:param statement: The wait statement.
		:param paths:     The paths reaching the wait statement.
		:param enclosing: The conditions enclosing the wait statement.
		:returns:         A 2-tuple consisting of:

		                  * The paths after the wait statement.
		                  * The conditions enclosing the statements after the wait statement.
		"""
		if statement._condition is None and statement._timeout is None and statement is self._process._statements[-1]:
			return paths, enclosing

		self._waitCount += 1
		if statement._condition is None or statement._timeout is not None or self._waitCount > 1:
			self._SkipStatement(statement, paths, enclosing)
			return paths, enclosing

		# Signals change, while the process waits.
		for path in paths:
			path._decisions = ()

		expression = statement._condition
		decisions =  self._DecisionsOf(expression, False, self._NamesOf(expression))
		condition =  ExpressionCondition(statement, expression, False, decisions, enclosing)

		return self._TakeCondition(paths, condition), (*enclosing, condition)

	def _SkipStatement(
		self,
		statement: SequentialStatement,
		paths:     list[ExecutionPath],
		enclosing: tuple[PathCondition, ...]
	) -> None:
		"""
		Skip a statement, which can't be interpreted, and report it.

		The targets assigned by the statement, or by the statements in a loop, have unknown values afterwards.

		:param statement:                      The statement.
		:param paths:                          The paths reaching the statement.
		:param enclosing:                      The conditions enclosing the statement.
		:raises UnhandledCriticalWarningError: If no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UninterpretedStatementWarning`.
		"""
		WarningCollector.Raise(UninterpretedStatementWarning(
			f"{statement.__class__.__name__} in process '{self._ProcessName}' isn't interpreted.",
			statement=statement
		))

		for path in paths:
			path._decisions = ()

		for nested in iterateSequentialStatements((statement, )):
			if isinstance(nested, AssignmentMixin):
				self._Assign(nested, None, paths, enclosing)

	def _Assign(
		self,
		statement: SequentialStatement,
		value:     Nullable[ExpressionUnion],
		paths:     list[ExecutionPath],
		enclosing: tuple[PathCondition, ...]
	) -> list[ExecutionPath]:
		"""
		Assign a value to the target of a statement on each path.

		The values of the targets in an aggregate aren't known.

		:param statement:                      The assignment.
		:param value:                          The assigned value, or ``None`` if it isn't known.
		:param paths:                          The paths. They are changed.
		:param enclosing:                      The conditions enclosing the assignment.
		:returns:                              The paths.
		:raises UnhandledCriticalWarningError: If the target is an aggregate, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UninterpretedStatementWarning`.
		"""
		target = statement._target
		if isinstance(target, AggregateSymbol):
			if value is not None:
				WarningCollector.Raise(UninterpretedStatementWarning(
					f"Aggregate target in process '{self._ProcessName}' isn't interpreted.",
					statement=statement
				))

			assignments = [
				PathAssignment(statement, part, None, enclosing) for part in iterateAssignedTargets(target)
			]
		else:
			assignments = [PathAssignment(statement, target, value, enclosing)]

		for assignment in assignments:
			name =       assignment._target._name
			key =        self._SubjectOf(assignment._target)
			root =       name._root._normalizedIdentifier
			isVariable = isinstance(assignment._target, VariableSymbol)
			for path in paths:
				if isinstance(name, SimpleName):
					parts = [
						other for other, previous in path._assignments.items()
						if other != key and previous._target._name._root._normalizedIdentifier == root
					]
					for part in parts:
						del path._assignments[part]

				path._assignments[key] = assignment
				if isVariable:
					path._decisions = tuple(decision for decision in path._decisions if root not in decision._names)

		return paths

	def _TakeCondition(self, paths: Iterable[ExecutionPath], condition: PathCondition) -> list[ExecutionPath]:
		"""
		Continue paths with a condition. A path, whose decisions contradict the condition, is dropped.

		:param paths:     The paths. They aren't changed.
		:param condition: The condition.
		:returns:         List of new paths.
		"""
		return [
			ExecutionPath(
				(*path._conditions, condition),
				path._assignments,
				(*path._decisions, *condition._decisions)
			)
			for path in paths
			if not any(
				decision.Contradicts(earlier) for decision in condition._decisions for earlier in path._decisions
			)
		]

	def _ValueOf(self, statement: SequentialStatement, waveform: list[WaveformElement]) -> Nullable[ExpressionUnion]:
		"""
		Return the value a waveform assigns. The delay is ignored.

		:param statement:                      The signal assignment.
		:param waveform:                       The waveform.
		:returns:                              The value, or ``None`` if the waveform has several elements.
		:raises UnhandledCriticalWarningError: If the waveform has several elements, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UninterpretedStatementWarning`.
		"""
		if len(waveform) == 1:
			return waveform[0]._expression

		WarningCollector.Raise(UninterpretedStatementWarning(
			f"Waveform of {len(waveform)} elements in process '{self._ProcessName}' isn't interpreted.",
			statement=statement
		))
		return None

	def _SubjectOf(self, expression: ExpressionUnion) -> str:
		"""
		Return the key, under which the values of an expression are compared and assigned.

		:param expression: The expression or target.
		:returns:          The normalized identifier of a simple name, otherwise the VHDL text in lower case.
		"""
		while isinstance(expression, SubExpression):
			expression = expression._operand

		if isinstance(expression, Symbol) and isinstance(expression._name, SimpleName):
			return expression._name._normalizedIdentifier

		return self._resolver.Format(expression).lower()

	def _NamesOf(self, expression: ExpressionUnion) -> Nullable[tuple[str, ...]]:
		"""
		Return the simple names in an expression.

		:param expression: The expression.
		:returns:          A tuple containing the normalized names, or ``None`` if two evaluations may have different
		                   values: the expression calls an impure function or reads a shared variable.
		"""
		collector = SimpleNameCollector()
		expression.Visit(collector)
		names = collector.Identifiers
		for name in names:
			declaration = self._resolver.FindName(name, self._process)
			if isinstance(declaration, SharedVariable) or (isinstance(declaration, Function) and not declaration._isPure):
				return None

		return names

	def _DecisionsOf(
		self,
		expression: ExpressionUnion,
		isNegated:  bool,
		names:      Nullable[tuple[str, ...]]
	) -> list[Decision]:
		"""
		Return what a Boolean expression says about the values of its operands.

		``a = '1' and b = '0'`` decides the values of ``a`` and ``b``, if it's true, and nothing about a single value, if
		it's false.

		:param expression: The Boolean expression.
		:param isNegated:  ``True``, if the expression is false.
		:param names:      The simple names in the expression, or ``None`` if two evaluations may have different values.
		:returns:          List of decisions.
		"""
		if names is None:
			return []

		while isinstance(expression, (SubExpression, InverseExpression)):
			if isinstance(expression, InverseExpression):
				isNegated = not isNegated

			expression = expression._operand

		decisions = [Decision(f"?? {self._SubjectOf(expression)}", (StaticValue("true", True), ), isNegated, names)]
		if isinstance(expression, (AndExpression, OrExpression)):
			if isinstance(expression, OrExpression) is isNegated:
				decisions.extend(self._DecisionsOf(expression._leftOperand, isNegated, names))
				decisions.extend(self._DecisionsOf(expression._rightOperand, isNegated, names))
		elif isinstance(expression, (EqualExpression, UnequalExpression)):
			if isinstance(expression, UnequalExpression):
				isNegated = not isNegated

			left =  expression._leftOperand
			right = expression._rightOperand
			for operand, other in (
				(left,  right),
				(right, left)
			):
				while isinstance(operand, SubExpression):
					operand = operand._operand

				if isinstance(operand, Symbol):
					value = self._resolver.ValueOf(other, self._process)
					decisions.append(Decision(self._SubjectOf(operand), (value, ), isNegated, names))

		return decisions


ObjectKey = tuple[Union[Signal, Variable], str]
"""
Identity of a signal or variable: a 2-tuple consisting of:

* The declaration, which may declare several names.
* The normalized name.
"""

AssignedValues = list[tuple[Nullable[ExpressionUnion], SequentialStatement]]
"""
Values assigned to a signal or variable: a list of 2-tuples consisting of:

* The assigned value, or ``None`` if it isn't known.
* The assignment.
"""


@export
class ProcessScan(metaclass=ExtendedType, slots=True):
	"""
	Represents a scan of a process: which signals and variables select alternatives of case statements, and which values
	are assigned to which signals and variables.

	A scan doesn't need the execution paths, so it's fast. It tells, whether enumerating the execution paths is
	worthwhile.
	"""

	_process:             ProcessStatement                 #: The process.
	_selectors:           dict[ObjectKey, CaseStatement]   #: First case statement by selector.
	_otherCaseStatements: list[CaseStatement]              #: Matching case statements, and those with another selector.
	_values:              dict[ObjectKey, AssignedValues]  #: Assigned values by signal or variable.
	_paths:               Nullable[ExecutionPaths]         #: The execution paths, if enumerated.
	_warnings:            list[BaseException]              #: Warnings, which aren't raised yet.

	def __init__(self, process: ProcessStatement, resolver: NameResolver) -> None:
		"""
		Initializes a scan of a process.

		:param process:  The process.
		:param resolver: The resolver for names in the process.
		"""
		super().__init__()

		self._process =             process
		self._selectors =           selectors =           {}
		self._otherCaseStatements = otherCaseStatements = []
		self._values =              values =              {}
		self._paths =               None
		self._warnings =            []

		for statement in iterateSequentialStatements(process._statements):
			if isinstance(statement, CaseStatement):
				if (selector := self.ObjectOf(statement._expression, resolver)) is None or statement._isMatching:
					otherCaseStatements.append(statement)
				elif selector not in selectors:
					selectors[selector] = statement
			elif isinstance(statement, AssignmentMixin):
				assigned = [(value, statement) for value in self.AssignedValuesOf(statement)]
				for symbol in iterateAssignedTargets(statement._target):
					if (target := self.ObjectOf(symbol, resolver)) is not None:
						if target in values:
							values[target].extend(assigned)
						else:
							values[target] = list(assigned)

	@readonly
	def Process(self) -> ProcessStatement:
		"""
		Read-only property to access the process (:attr:`_process`).

		:returns: The process.
		"""
		return self._process

	@readonly
	def Selectors(self) -> dict[ObjectKey, CaseStatement]:
		"""
		Read-only property to access the case statements selecting by a signal or variable (:attr:`_selectors`).

		:returns: Dictionary of the first case statement of each selector, indexed by selector.
		"""
		return self._selectors

	@readonly
	def OtherCaseStatements(self) -> list[CaseStatement]:
		"""
		Read-only property to access the other case statements (:attr:`_otherCaseStatements`).

		:returns: List of case statements, which are matching, or don't select by the simple name of a signal or variable.
		"""
		return self._otherCaseStatements

	@readonly
	def Values(self) -> dict[ObjectKey, AssignedValues]:
		"""
		Read-only property to access the assigned values (:attr:`_values`).

		:returns: Dictionary of the assigned values, indexed by signal or variable.
		"""
		return self._values

	def ObjectOf(self, expression: ExpressionUnion, resolver: NameResolver) -> Nullable[ObjectKey]:
		"""
		Return the signal or variable an expression names.

		:param expression: The expression or target.
		:param resolver:   The resolver for names in the process.
		:returns:          The signal or variable, or ``None`` if the expression isn't a simple name of one.
		"""
		while isinstance(expression, SubExpression):
			expression = expression._operand

		if isinstance(expression, Symbol) and isinstance(expression._name, SimpleName):
			if isinstance(declaration := resolver.FindDeclaration(expression, self._process), (Signal, Variable)):
				return declaration, expression._name._normalizedIdentifier

		return None

	@staticmethod
	def AssignedValuesOf(statement: SequentialStatement) -> list[Nullable[ExpressionUnion]]:
		"""
		Return the values a signal or variable assignment may assign.

		:param statement: The assignment.
		:returns:         List of the values, each ``None`` if it isn't known.
		"""
		if isinstance(statement._target, AggregateSymbol):
			return [None]
		elif isinstance(statement, SequentialSimpleSignalAssignment):
			waveforms = (statement._waveform, )
		elif isinstance(statement, SequentialConditionalSignalAssignment):
			waveforms = [alternative._waveform for alternative in statement._conditionalWaveforms]
		elif isinstance(statement, SequentialSelectedSignalAssignment):
			waveforms = [alternative._waveform for alternative in statement._selectedWaveforms]
		elif isinstance(statement, SequentialVariableAssignment):
			return [statement._expression]
		elif isinstance(statement, SequentialConditionalVariableAssignment):
			return [alternative._expression for alternative in statement._conditionalExpressions]
		elif isinstance(statement, SequentialSelectedVariableAssignment):
			return [alternative._expression for alternative in statement._selectedExpressions]
		else:
			return [None]

		return [waveform[0]._expression if len(waveform) == 1 else None for waveform in waveforms]

	def EnumeratePaths(self, pathLimit: int, resolver: NameResolver) -> tuple[ExecutionPath, ...]:
		"""
		Enumerate the execution paths of the process once.

		The warnings of the enumeration are kept until :meth:`RaiseWarnings`, because the caller might not need the process.
		If the process has more paths than the limit, they are raised at once.

		:param pathLimit:                      Maximum number of execution paths.
		:param resolver:                       The resolver for names in the process.
		:returns:                              A tuple containing the execution paths; empty, if the process has more paths
		                                       than the limit.
		:raises UnhandledCriticalWarningError: If the process has more paths than the limit, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.PathLimitWarning`.
		"""
		if self._paths is None:
			with WarningCollector(self._warnings):
				self._paths = ExecutionPaths(self._process, pathLimit, resolver)

			if not self._paths.IsComplete:
				self.RaiseWarnings()

		return self._paths._paths

	@readonly
	def Paths(self) -> tuple[ExecutionPath, ...]:
		"""
		Read-only property to return the execution paths of the process.

		:returns: A tuple containing the execution paths; empty, if they aren't enumerated (:meth:`EnumeratePaths`).
		"""
		return () if self._paths is None else self._paths._paths

	def RaiseWarnings(self) -> None:
		"""
		Raise the warnings of the enumeration, if they weren't raised yet.

		:raises UnhandledCriticalWarningError: If there is a warning, and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects it.
		"""
		warnings =       self._warnings
		self._warnings = []
		for warning in warnings:
			WarningCollector.Raise(warning)
