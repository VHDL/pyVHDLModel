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
"""Tests for pyVHDLModel.Declaration."""
from pyTooling.Testing       import Testcase

from pyVHDLModel.Base        import ReservedWord
from pyVHDLModel.Name        import SimpleName
from pyVHDLModel.Symbol      import ConstrainedArraySubtypeSymbol, Symbol, PossibleReference, \
                                    SimpleObjectOrFunctionCallSymbol, SimpleSubtypeSymbol
from pyVHDLModel.Expression  import IntegerLiteral
from pyVHDLModel.Declaration import Alias, AttributeSpecification, EntityClass, AllEntityNameList, OthersEntityNameList
from pyVHDLModel.Subprogram  import SubprogramSignature


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class EntityClassEnum(Testcase):
	def test_ReservedWord(self) -> None:
		"""Every entity class but ``Others`` has a reserved word of the same name."""
		self.assertIsNone(EntityClass.Others.ReservedWord)
		for entityClass in EntityClass:
			if entityClass is EntityClass.Others:
				continue

			with self.subTest(entityClass=entityClass.name):
				self.assertIs(ReservedWord[entityClass.name], entityClass.ReservedWord)

	def test_Value(self) -> None:
		self.assertEqual(20, EntityClass.Others.value)
		self.assertIs(EntityClass.View, EntityClass(19))


class Aliases(Testcase):
	"""
	Regression tests: Alias previously had no field at all for what's being aliased - only its own
	identifier and documentation. ``alias b is s;`` lost the fact that ``b`` aliases ``s`` entirely.

	Name is a Symbol (like every other cross-reference in the model), not a bare Name - see the
	class docstring for why there is no single fixed PossibleReference value for it.
	"""

	def test_WithoutSubtype(self) -> None:
		"""``alias b is s;``"""
		name = Symbol(SimpleName("s"), PossibleReference.PackageMember | PossibleReference.EnumLiteral)
		alias = Alias("b", name)

		self.assertEqual("b", alias.Identifier)
		self.assertIs(name, alias.Name)
		self.assertIsNone(alias.Subtype)

	def test_WithSubtype(self) -> None:
		"""``alias a : bit_vector(3 downto 0) is s(3 downto 0);`` - with an explicit subtype, the LRM
		restricts this to referencing an object."""
		name = Symbol(SimpleName("s"), PossibleReference.Object)
		subtype = ConstrainedArraySubtypeSymbol(SimpleName("bit_vector"), [])
		alias = Alias("a", name, subtype)

		self.assertEqual("a", alias.Identifier)
		self.assertIs(name, alias.Name)
		self.assertIs(subtype, alias.Subtype)
		self.assertIsNone(alias.Signature)

	def test_WithSignature(self) -> None:
		"""``alias to_slv is to_stdlogicvector [bit_vector return std_logic_vector];``"""
		parameterType = SimpleSubtypeSymbol(SimpleName("bit_vector"))
		returnType =    SimpleSubtypeSymbol(SimpleName("std_logic_vector"))
		signature =     SubprogramSignature([parameterType], returnType)
		name =          SimpleObjectOrFunctionCallSymbol(SimpleName("to_stdlogicvector"))
		alias =         Alias("to_slv", name, signature=signature)

		self.assertIs(signature, alias.Signature)
		self.assertIs(alias, signature.Parent)
		self.assertIs(signature, parameterType.Parent)
		self.assertIs(signature, returnType.Parent)
		self.assertTrue(alias.IsOverloadable)
		self.assertEqual("alias to_slv is to_stdlogicvector? [bit_vector return std_logic_vector]", str(alias))

	def test_WithSignature_Procedure(self) -> None:
		"""A procedure's signature has no return type mark."""
		parameterType = SimpleSubtypeSymbol(SimpleName("bit"))
		signature =     SubprogramSignature([parameterType])
		alias =         Alias("p2", SimpleObjectOrFunctionCallSymbol(SimpleName("p")), signature=signature)

		self.assertIs(alias.Signature, parameterType.Parent)
		self.assertEqual("alias p2 is p? [bit]", str(alias))

	def test_Signature_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			Alias("b", SimpleObjectOrFunctionCallSymbol(SimpleName("s")), signature="[bit]")

		self.assertEqual("Parameter 'signature' is not of type 'SubprogramSignature'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Signature_WithSubtype(self) -> None:
		"""An object alias has no signature."""
		subtype =   ConstrainedArraySubtypeSymbol(SimpleName("bit_vector"), [])
		signature = SubprogramSignature([SimpleSubtypeSymbol(SimpleName("bit"))])

		with self.assertRaises(ValueError) as context:
			Alias("a", Symbol(SimpleName("s"), PossibleReference.Object), subtype, signature=signature)

		self.assertEqual("Parameter 'signature' is given together with a subtype indication.", str(context.exception))


class AttributeSpecifications(Testcase):
	def test_Construction(self) -> None:
		"""``attribute bits of byte : subtype is 8;``"""
		identifier =    SimpleName("byte")
		attribute =     SimpleName("bits")
		expression =    IntegerLiteral(8)
		specification = AttributeSpecification([identifier], attribute, EntityClass.Subtype, expression)

		self.assertListEqual([identifier], specification.Identifiers)
		self.assertIs(attribute, specification.Attribute)
		self.assertIs(EntityClass.Subtype, specification.EntityClass)
		self.assertIs(expression, specification.Expression)
		self.assertIs(specification, identifier.Parent)
		self.assertIs(specification, attribute.Parent)
		self.assertIs(specification, expression.Parent)

	def test_Construction_SymbolExpression(self) -> None:
		"""``attribute bits of byte : subtype is WIDTH;``"""
		expression =    SimpleObjectOrFunctionCallSymbol(SimpleName("WIDTH"))
		specification = AttributeSpecification([SimpleName("byte")], SimpleName("bits"), EntityClass.Subtype, expression)

		self.assertIs(expression, specification.Expression)
		self.assertIs(specification, expression.Parent)

	def test_ToString(self) -> None:
		"""``attribute bits of byte, word : subtype is 8;``"""
		specification = AttributeSpecification(
			[SimpleName("byte"), SimpleName("word")], SimpleName("bits"), EntityClass.Subtype, IntegerLiteral(8)
		)

		self.assertEqual("attribute bits of byte, word : subtype is 8", str(specification))

	def test_ToString_NameListAll(self) -> None:
		"""``attribute keep of all : signal is 1;``"""
		entityNameList = AllEntityNameList()
		specification =  AttributeSpecification(entityNameList, SimpleName("keep"), EntityClass.Signal, IntegerLiteral(1))

		self.assertEqual("attribute keep of all : signal is 1", str(specification))

	def test_ToString_NameListOthers(self) -> None:
		"""``attribute keep of others : signal is 0;``"""
		entityNameList = OthersEntityNameList()
		specification =  AttributeSpecification(entityNameList, SimpleName("keep"), EntityClass.Signal, IntegerLiteral(0))

		self.assertEqual("attribute keep of others : signal is 0", str(specification))

	def test_Construction_Tuple(self) -> None:
		"""``attribute keep of valid, ready : signal is 1;``"""
		valid =         SimpleName("valid")
		ready =         SimpleName("ready")
		specification = AttributeSpecification((valid, ready), SimpleName("keep"), EntityClass.Signal, IntegerLiteral(1))

		self.assertListEqual([valid, ready], specification.Identifiers)
		self.assertIs(specification, valid.Parent)
		self.assertIs(specification, ready.Parent)

	def test_Construction_NameListAll(self) -> None:
		"""``attribute keep of all : signal is 1;``"""
		entityNameList = AllEntityNameList()
		specification =  AttributeSpecification(entityNameList, SimpleName("keep"), EntityClass.Signal, IntegerLiteral(1))

		self.assertIs(entityNameList, specification.Identifiers)
		self.assertIs(specification, entityNameList.Parent)

	def test_Construction_NameListOthers(self) -> None:
		"""``attribute keep of others : signal is 0;``"""
		entityNameList = OthersEntityNameList()
		specification =  AttributeSpecification(entityNameList, SimpleName("keep"), EntityClass.Signal, IntegerLiteral(0))

		self.assertIs(entityNameList, specification.Identifiers)
		self.assertIs(specification, entityNameList.Parent)

	def test_Identifiers_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			AttributeSpecification(None, SimpleName("keep"), EntityClass.Signal, IntegerLiteral(1))

		self.assertEqual("Parameter 'identifiers' is None.", str(context.exception))

	def test_Identifiers_NotIterable(self) -> None:
		with self.assertRaises(TypeError) as context:
			AttributeSpecification(SimpleName("valid"), SimpleName("keep"), EntityClass.Signal, IntegerLiteral(1))

		self.assertEqual("Parameter 'identifiers' is not iterable.", str(context.exception))
		self.assertListEqual([
			"Got type 'pyVHDLModel.Name.SimpleName'.",
			"Use 'AllEntityNameList' or 'OthersEntityNameList' for 'all' or 'others'."
		], context.exception.__notes__)

	def test_Identifiers_Element(self) -> None:
		with self.assertRaises(TypeError) as context:
			AttributeSpecification(["valid"], SimpleName("keep"), EntityClass.Signal, IntegerLiteral(1))

		self.assertEqual("Element of parameter 'identifiers' is not of type 'Name'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
