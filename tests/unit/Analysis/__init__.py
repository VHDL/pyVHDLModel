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
Tests for the analyses called on demand: package :mod:`pyVHDLModel.Analysis`.

This package also contains functions to construct the statements and expressions, which the tests of several modules
use.
"""
from pyVHDLModel.Association import ParameterAssociationItem
from pyVHDLModel.Base        import WaveformElement
from pyVHDLModel.Expression  import CharacterLiteral, EqualExpression
from pyVHDLModel.Name        import ParenthesisName, SimpleName
from pyVHDLModel.Sequential  import Case, CaseStatement, ElseBranch, ElsifBranch, IfBranch, IfStatement, \
                                    IndexedChoice, OthersCase, RangedChoice, SequentialSimpleSignalAssignment
from pyVHDLModel.Symbol      import IndexedObjectOrFunctionCallSymbol, SimpleObjectOrFunctionCallSymbol

from tests.unit              import _signalSymbol


def _name(identifier: str) -> SimpleObjectOrFunctionCallSymbol:
	"""``<identifier>`` in an expression."""
	return SimpleObjectOrFunctionCallSymbol(SimpleName(identifier))


def _value(value: str):
	"""``'<value>'`` for a single character ``0`` or ``1``, otherwise the name ``<value>``."""
	return CharacterLiteral(value) if value in ("0", "1") else _name(value)


def _equal(identifier: str, value: str = "1") -> EqualExpression:
	"""``<identifier> = <value>``"""
	return EqualExpression(_name(identifier), _value(value))


def _assign(target: str, value: str) -> SequentialSimpleSignalAssignment:
	"""``<target> <= <value>;``"""
	return SequentialSimpleSignalAssignment(_signalSymbol(target), [WaveformElement(_value(value))])


def _if(condition, statements, *elsifs, otherwise=None) -> IfStatement:
	"""``if <condition> then <statements> elsif ... else <otherwise> end if;``, each elsif a tuple."""
	return IfStatement(
		IfBranch(condition, statements),
		[ElsifBranch(elsifCondition, elsifStatements) for elsifCondition, elsifStatements in elsifs],
		None if otherwise is None else ElseBranch(otherwise)
	)


def _clocked(*statements) -> IfStatement:
	"""``if rising_edge(clk) then <statements> end if;``"""
	name = ParenthesisName(SimpleName("rising_edge"), [ParameterAssociationItem(None, _name("clk"))])

	return _if(IndexedObjectOrFunctionCallSymbol(name), statements)


def _case(selector: str, *alternatives, isMatching: bool = False) -> CaseStatement:
	"""``case <selector> is ... end case;``, each alternative a tuple of choices (``None`` for others) and statements."""
	return CaseStatement(_name(selector), [
		OthersCase(statements) if choices is None else Case(
			[choice if isinstance(choice, RangedChoice) else IndexedChoice(_value(choice)) for choice in choices], statements
		)
		for choices, statements in alternatives
	], isMatching)
