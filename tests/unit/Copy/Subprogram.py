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
#
"""
Copy tests for subprogram declarations and bodies (:mod:`pyVHDLModel.Subprogram`).

A package instantiation copies a subprogram declaration or body depending on a generic: the copy has copies of the
return type, the generics and the parameters, grouped as these are. A body's copy has copies of the declared items and
the statements too.
"""
from pyTooling.Testing         import Testcase

from pyVHDLModel.Base          import Mode
from pyVHDLModel.Expression    import IntegerLiteral
from pyVHDLModel.Interface     import ParameterConstantInterfaceItem, ParameterGroup
from pyVHDLModel.Sequential    import NullStatement, ReturnStatement, SequentialVariableAssignment
from pyVHDLModel.Subprogram    import FunctionDeclaration, FunctionBody, OperatorDeclaration, OperatorBody, \
                                      ProcedureDeclaration, ProcedureBody, FunctionMethodBody
from pyVHDLModel.Symbol        import SimpleSubtypeSymbol

from tests.unit                import _subtypeSymbol, _variable, _variableSymbol


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class _NodeFunction(FunctionDeclaration):
	"""A function of a class derived outside pyVHDLModel, whose constructor takes a node first, as ``pyGHDL.dom`` does."""

	_node: object  #: The node the function was translated from.

	def __init__(self, node: object, identifier: str, returnType: SimpleSubtypeSymbol) -> None:
		super().__init__(identifier, returnType)
		self._node = node


def _parameter(identifier: str, typeMark: str) -> ParameterConstantInterfaceItem:
	"""``constant <identifier> : in <typeMark>``."""
	return ParameterConstantInterfaceItem((identifier, ), Mode.In, _subtypeSymbol(typeMark))


class Functions(Testcase):
	def test_Copy(self) -> None:
		"""``function f(a : T; b : natural) return T;``: return type and parameters are copies."""
		original = FunctionDeclaration(
			"f",
			_subtypeSymbol("T"),
			parameterItems=[_parameter("a", "T"), _parameter("b", "natural")]
		)

		copy = original.Copy()

		self.assertIs(FunctionDeclaration, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertEqual("f", copy.Identifier)
		self.assertIsNot(original.ReturnType, copy.ReturnType)
		self.assertIs(copy, copy.ReturnType.Parent)
		self.assertListEqual(["a", "b"], [parameter.Identifiers[0] for parameter in copy.ParameterItems])
		for originalParameter, parameter in zip(original.ParameterItems, copy.ParameterItems):
			self.assertIsNot(originalParameter, parameter)
			self.assertIs(copy, parameter.Parent)

	def test_Copy_Groups(self) -> None:
		"""The copied parameters are grouped as the original ones, with the groups' names."""
		first =  _parameter("a", "T")
		second = _parameter("b", "natural")
		original = FunctionDeclaration(
			"f",
			_subtypeSymbol("T"),
			parameterItems=[first, second],
			parameterGroups=[ParameterGroup([first], "data"), ParameterGroup([second], "options")]
		)

		copy = original.Copy()

		self.assertListEqual(["data", "options"], [group.Identifier for group in copy.ParameterGroups])
		self.assertListEqual(copy.ParameterItems[:1], copy.ParameterGroups[0].ParameterItems)
		self.assertIs(copy.ParameterGroups[1], copy.ParameterItems[1].Group)

	def test_Copy_Operator(self) -> None:
		"""A copy of an operator declaration, a pyVHDLModel class derived from :class:`Function`, is an operator."""
		original = OperatorDeclaration(
			"+",
			_subtypeSymbol("T"),
			parameterItems=[_parameter("l", "T"), _parameter("r", "T")]
		)

		copy = original.Copy()

		self.assertIs(OperatorDeclaration, type(copy))
		self.assertEqual("+", copy.Identifier)

	def test_Copy_Body(self) -> None:
		"""``function f(a : T) return T is variable v : T; begin return 1; end function;``: copied with its body part."""
		original = FunctionBody(
			"f",
			_subtypeSymbol("T"),
			False,
			parameterItems=[_parameter("a", "T")],
			declaredItems=[_variable("v", "T")],
			statements=[ReturnStatement(IntegerLiteral(1))]
		)

		copy = original.Copy()

		self.assertIs(FunctionBody, type(copy))
		self.assertFalse(copy.IsPure)
		self.assertIsNot(original.ParameterItems[0], copy.ParameterItems[0])
		self.assertIsNot(original.DeclaredItems[0], copy.DeclaredItems[0])
		self.assertIs(copy, copy.DeclaredItems[0].Parent)
		self.assertIsNone(copy.DeclaredItems[0].Original)
		self.assertIs(ReturnStatement, type(copy.Statements[0]))
		self.assertIsNot(original.Statements[0], copy.Statements[0])
		self.assertIs(copy, copy.Statements[0].Parent)

	def test_Copy_OperatorBody(self) -> None:
		"""``function "+" return T is variable v : T; begin null; end function;``: declared items and statements."""
		original = OperatorBody("+", _subtypeSymbol("T"), declaredItems=[_variable("v", "T")], statements=[NullStatement()])

		copy = original.Copy()

		self.assertIs(OperatorBody, type(copy))
		self.assertEqual("+", copy.Identifier)
		self.assertIsNot(original.DeclaredItems[0], copy.DeclaredItems[0])
		self.assertIs(copy, copy.DeclaredItems[0].Parent)
		self.assertIs(NullStatement, type(copy.Statements[0]))
		self.assertIsNot(original.Statements[0], copy.Statements[0])
		self.assertIs(copy, copy.Statements[0].Parent)

	def test_Copy_MethodBody(self) -> None:
		"""The body of a method in a protected type body copies its statements, as a function body does."""
		original = FunctionMethodBody("f", _subtypeSymbol("T"), statements=[NullStatement()])

		copy = original.Copy()

		self.assertIs(FunctionMethodBody, type(copy))
		self.assertIs(NullStatement, type(copy.Statements[0]))
		self.assertIsNot(original.Statements[0], copy.Statements[0])

	def test_Copy_DerivedConstructor(self) -> None:
		"""A copy of a function of a class with another constructor, e.g. of ``pyGHDL.dom``, is a pyVHDLModel function."""
		original = _NodeFunction("node", "f", _subtypeSymbol("T"))

		copy = original.Copy()

		self.assertIs(FunctionDeclaration, type(copy))
		self.assertEqual("T", copy.ReturnType.Name.Identifier)


class Procedures(Testcase):
	def test_Copy(self) -> None:
		"""``procedure p(a : T);``: the parameter is a copy."""
		original = ProcedureDeclaration("p", parameterItems=[_parameter("a", "T")])

		copy = original.Copy()

		self.assertIs(ProcedureDeclaration, type(copy))
		self.assertEqual("p", copy.Identifier)
		self.assertIsNot(original.ParameterItems[0], copy.ParameterItems[0])
		self.assertIs(copy, copy.ParameterItems[0].Parent)

	def test_Copy_Body(self) -> None:
		"""``procedure p(a : T) is variable v : T; begin v := 1; null; end procedure;``: copied with its body part."""
		original = ProcedureBody(
			"p",
			parameterItems=[_parameter("a", "T")],
			declaredItems=[_variable("v", "T")],
			statements=[SequentialVariableAssignment(_variableSymbol("v"), IntegerLiteral(1)), NullStatement()]
		)

		copy = original.Copy()

		self.assertIs(ProcedureBody, type(copy))
		self.assertIsNot(original.ParameterItems[0], copy.ParameterItems[0])
		self.assertIs(copy, copy.ParameterItems[0].Parent)
		self.assertIs(copy, copy.DeclaredItems[0].Parent)
		self.assertListEqual(
			[SequentialVariableAssignment, NullStatement],
			[type(statement) for statement in copy.Statements]
		)
		for statement in copy.Statements:
			self.assertIs(copy, statement.Parent)
