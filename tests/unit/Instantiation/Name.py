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
"""Tests for pyVHDLModel.Name."""
from pyTooling.Testing       import Testcase

from pyVHDLModel.Base        import Direction, SimpleRange, RangeFromName
from pyVHDLModel.Expression  import IntegerLiteral, DescendingRangeExpression
from pyVHDLModel.Association import GenericAssociationItem
from pyVHDLModel.Name        import Name, SimpleName, ParenthesisName, IndexedName, SlicedName, SelectedName, \
                                    AttributeName, AllName, OpenName, AttributeKind, PredefinedAttribute, \
                                    DesignRootPathName, LibraryRootPathName, RelativeUpPathName, SimplePathName, \
                                    IndexedPathName, ExternalConstantName, ExternalSignalName, ExternalVariableName
from pyVHDLModel.Subprogram  import SubprogramSignature
from pyVHDLModel.Symbol      import RangeAttributeSymbol

from tests.unit              import _Element, _subtypeSymbol


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class _Name(Name):
	"""A name of no specific kind: :class:`~pyVHDLModel.Name.Name` is abstract."""


class Names(Testcase):
	def test_NoPrefixNoParent(self) -> None:
		name = _Name("foo")

		self.assertEqual("foo", name.Identifier)
		self.assertEqual("foo", name.NormalizedIdentifier)
		self.assertIsNone(name.Prefix)
		self.assertFalse(name.HasPrefix)
		self.assertIs(name, name.Root)
		self.assertIsNone(name.Parent)
		self.assertEqual("foo", str(name))
		self.assertEqual("Name: 'foo'", repr(name))

	def test_IdentifierIsNormalized(self) -> None:
		name = _Name("FOO")

		self.assertEqual("FOO", name.Identifier)
		self.assertEqual("foo", name.NormalizedIdentifier)

	def test_WithPrefix(self) -> None:
		"""``Root`` is inherited from the prefix's own root, so for a two-element chain it's simply the
		prefix itself; see ``test_RootIsTransitiveAcrossAChain`` for a longer chain."""
		prefix = _Name("pkg")
		name = _Name("member", prefix)

		self.assertIs(prefix, name.Prefix)
		self.assertTrue(name.HasPrefix)
		self.assertIs(prefix, name.Root)
		self.assertIs(name, prefix.Parent)

	def test_RootIsTransitiveAcrossAChain(self) -> None:
		root = _Name("a")
		middle = _Name("b", root)
		leaf = _Name("c", middle)

		self.assertIs(root, middle.Root)
		self.assertIs(root, leaf.Root)
		self.assertIs(middle, leaf.Prefix)
		self.assertIs(middle, root.Parent)
		self.assertIs(leaf, middle.Parent)

	def test_WithParent(self) -> None:
		parent = _Element()
		name = _Name("foo", parent=parent)

		self.assertIs(parent, name.Parent)

	def test_Prefix_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			_Name("member", "pkg")

		self.assertEqual("Parameter 'prefix' is not of type 'Name'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)


class SimpleNames(Testcase):
	def test_Construction(self) -> None:
		name = SimpleName("sig")

		self.assertEqual("sig", name.Identifier)
		self.assertFalse(name.HasPrefix)

	def test_IsOperatorSymbol(self) -> None:
		self.assertTrue(SimpleName('"and"').IsOperatorSymbol)
		self.assertFalse(SimpleName("sig").IsOperatorSymbol)

	def test_IsExpandedName(self) -> None:
		self.assertFalse(SimpleName("sig").IsExpandedName)


class ParenthesisNames(Testcase):
	"""
	``arr(3)`` written through the generic ``ParenthesisName``.

	It is e.g. an indexed name, before it's disambiguated into an indexed name, slice, or function call.
	"""

	def test_Construction(self) -> None:
		prefix = SimpleName("arr")
		association = GenericAssociationItem(None, IntegerLiteral(3))
		name = ParenthesisName(prefix, [association])

		self.assertEqual(1, len(name.Associations))
		self.assertIs(association, name.Associations[0])
		self.assertIs(name, association.Parent)
		self.assertEqual("arr(3)", str(name))

	def test_MultipleAssociations(self) -> None:
		"""``mem(1, 2)``"""
		association1 = GenericAssociationItem(None, IntegerLiteral(1))
		association2 = GenericAssociationItem(None, IntegerLiteral(2))
		name =         ParenthesisName(SimpleName("mem"), [association1, association2])

		self.assertListEqual([association1, association2], name.Associations)
		self.assertIs(name, association1.Parent)
		self.assertIs(name, association2.Parent)
		self.assertEqual("mem(1, 2)", str(name))

	def test_NamedAssociation(self) -> None:
		"""``f(x => 1)``"""
		association = GenericAssociationItem(SimpleName("x"), IntegerLiteral(1))
		name =        ParenthesisName(SimpleName("f"), [association])

		self.assertIs(association, name.Associations[0])
		self.assertEqual("f(x => 1)", str(name))


class IndexedNames(Testcase):
	def test_Construction(self) -> None:
		prefix = SimpleName("arr")
		index = IntegerLiteral(3)
		name = IndexedName(prefix, [index])

		self.assertEqual(1, len(name.Indices))
		self.assertIs(index, name.Indices[0])
		self.assertIs(name, index.Parent)
		self.assertEqual("arr(3)", str(name))

	def test_MultipleIndices(self) -> None:
		"""``mem(1, 2)``"""
		index1 = IntegerLiteral(1)
		index2 = IntegerLiteral(2)
		name =   IndexedName(SimpleName("mem"), [index1, index2])

		self.assertListEqual([index1, index2], name.Indices)
		self.assertIs(name, index1.Parent)
		self.assertIs(name, index2.Parent)
		self.assertEqual("mem(1, 2)", str(name))


class SlicedNames(Testcase):
	def test_Construction(self) -> None:
		"""``v(3 downto 0)``."""
		prefix = SimpleName("v")
		rng =    SimpleRange(IntegerLiteral(3), IntegerLiteral(0), Direction.DownTo)
		name =   SlicedName(prefix, rng)

		self.assertEqual("", name.Identifier)
		self.assertIs(prefix, name.Prefix)
		self.assertIs(prefix, name.Root)
		self.assertIs(name, prefix.Parent)
		self.assertIs(rng, name.Range)
		self.assertIs(name, rng.Parent)
		self.assertIsNone(name.Parent)
		self.assertEqual("v(3 downto 0)", str(name))

	def test_RangeFromName(self) -> None:
		"""``v(r'range)``."""
		rng =  RangeFromName(RangeAttributeSymbol(AttributeName("range", SimpleName("r"))))
		name = SlicedName(SimpleName("v"), rng)

		self.assertIs(rng, name.Range)
		self.assertIs(name, rng.Parent)

	def test_WithParent(self) -> None:
		parent = _Element()
		name =   SlicedName(SimpleName("v"), SimpleRange(IntegerLiteral(0), IntegerLiteral(3), Direction.To), parent)

		self.assertIs(parent, name.Parent)

	def test_Prefix_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			SlicedName(None, SimpleRange(IntegerLiteral(3), IntegerLiteral(0), Direction.DownTo))

		self.assertEqual("Parameter 'prefix' is None.", str(context.exception))

	def test_Prefix_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			SlicedName("v", SimpleRange(IntegerLiteral(3), IntegerLiteral(0), Direction.DownTo))

		self.assertEqual("Parameter 'prefix' is not of type 'Name'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Range_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			SlicedName(SimpleName("v"), None)

		self.assertEqual("Parameter 'rng' is None.", str(context.exception))

	def test_Range_Type(self) -> None:
		"""A range expression is an expression, no range."""
		with self.assertRaises(TypeError) as context:
			SlicedName(SimpleName("v"), DescendingRangeExpression(IntegerLiteral(3), IntegerLiteral(0)))

		self.assertEqual("Parameter 'rng' is not of type 'Range'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Expression.DescendingRangeExpression'."], context.exception.__notes__)


class SelectedNames(Testcase):
	def test_Construction(self) -> None:
		prefix = SimpleName("pkg")
		name = SelectedName("member", prefix)

		self.assertEqual("member", name.Identifier)
		self.assertIs(prefix, name.Prefix)
		self.assertIs(name, prefix.Parent)
		self.assertEqual("pkg.member", str(name))

	def test_IsExpandedName(self) -> None:
		"""``lib.pkg.item`` is an expanded name; ``x.y`` may select a record element and isn't one."""
		self.assertTrue(SelectedName("item", SelectedName("pkg", SimpleName("lib"))).IsExpandedName)
		self.assertFalse(SelectedName("y", SimpleName("x")).IsExpandedName)
		indexed = IndexedName(SimpleName("x"), [IntegerLiteral(0)])
		self.assertFalse(SelectedName("z", SelectedName("y", indexed)).IsExpandedName)


class AttributeNames(Testcase):
	def test_Construction(self) -> None:
		prefix = SimpleName("sig")
		name = AttributeName("range", prefix)

		self.assertEqual("range", name.Identifier)
		self.assertEqual("sig'range", str(name))

	def test_PredefinedAttribute(self) -> None:
		"""The identifier is compared case-insensitive."""
		name = AttributeName("Reverse_Range", SimpleName("sig"))

		self.assertIs(PredefinedAttribute.ReverseRange, name.PredefinedAttribute)
		self.assertIs(PredefinedAttribute.ReverseRange, name.Copy().PredefinedAttribute)

	def test_PredefinedAttribute_Value(self) -> None:
		"""A predefined attribute is its designator; its kinds and whether it takes a parameter are data of the member."""
		self.assertEqual("reverse_range", PredefinedAttribute.ReverseRange)
		self.assertIs(PredefinedAttribute.ReverseRange, PredefinedAttribute("reverse_range"))
		self.assertIsInstance(PredefinedAttribute.ReverseRange.Kinds, frozenset)
		self.assertEqual(40, len(PredefinedAttribute))

	def test_PredefinedAttribute_UserDefined(self) -> None:
		name = AttributeName("pin_number", SimpleName("sig"))

		self.assertIsNone(name.PredefinedAttribute)
		self.assertIsNone(name.Kind)

	def test_Kind(self) -> None:
		"""The kind is unknown until the analysis resolves the prefix."""
		name = AttributeName("subtype", SimpleName("sig"))

		self.assertIsNone(name.Kind)
		self.assertIsNone(name.Copy().Kind)

	def test_Kinds(self) -> None:
		"""Each predefined attribute has at least one kind (IEEE Std 1076-2019, 16.2)."""
		for attribute in PredefinedAttribute:
			with self.subTest(attribute=attribute):
				self.assertIsInstance(attribute.Kinds, frozenset)
				self.assertGreater(len(attribute.Kinds), 0)

	def test_Kinds_Value(self) -> None:
		for attribute in (
			PredefinedAttribute.Behavior,
			PredefinedAttribute.InstanceName,
			PredefinedAttribute.PathName,
			PredefinedAttribute.SimpleName,
			PredefinedAttribute.Structure
		):
			with self.subTest(attribute=attribute):
				self.assertSetEqual({AttributeKind.Value}, attribute.Kinds)

	def test_Kinds_Function(self) -> None:
		for attribute in (
			PredefinedAttribute.Active,
			PredefinedAttribute.Driving,
			PredefinedAttribute.DrivingValue,
			PredefinedAttribute.Event,
			PredefinedAttribute.LastActive,
			PredefinedAttribute.LastEvent,
			PredefinedAttribute.LastValue
		):
			with self.subTest(attribute=attribute):
				self.assertSetEqual({AttributeKind.Function}, attribute.Kinds)

	def test_Kinds_PureFunction(self) -> None:
		for attribute in (
			PredefinedAttribute.Image,
			PredefinedAttribute.LeftOf,
			PredefinedAttribute.Pos,
			PredefinedAttribute.Pred,
			PredefinedAttribute.RightOf,
			PredefinedAttribute.Succ,
			PredefinedAttribute.Val
		):
			with self.subTest(attribute=attribute):
				self.assertSetEqual({AttributeKind.PureFunction}, attribute.Kinds)

	def test_Kinds_ImpureFunction(self) -> None:
		self.assertSetEqual({AttributeKind.ImpureFunction}, PredefinedAttribute.Reflect.Kinds)

	def test_Kinds_Type(self) -> None:
		for attribute in (
			PredefinedAttribute.Base,
			PredefinedAttribute.Record
		):
			with self.subTest(attribute=attribute):
				self.assertSetEqual({AttributeKind.Type}, attribute.Kinds)

	def test_Kinds_Subtype(self) -> None:
		for attribute in (
			PredefinedAttribute.DesignatedSubtype,
			PredefinedAttribute.Element,
			PredefinedAttribute.Index,
			PredefinedAttribute.Subtype
		):
			with self.subTest(attribute=attribute):
				self.assertSetEqual({AttributeKind.Subtype}, attribute.Kinds)

	def test_Kinds_Range(self) -> None:
		for attribute in (
			PredefinedAttribute.Range,
			PredefinedAttribute.ReverseRange
		):
			with self.subTest(attribute=attribute):
				self.assertSetEqual({AttributeKind.Range}, attribute.Kinds)

	def test_Kinds_Signal(self) -> None:
		for attribute in (
			PredefinedAttribute.Delayed,
			PredefinedAttribute.Quiet,
			PredefinedAttribute.Stable,
			PredefinedAttribute.Transaction
		):
			with self.subTest(attribute=attribute):
				self.assertSetEqual({AttributeKind.Signal}, attribute.Kinds)

	def test_Kinds_ModeView(self) -> None:
		self.assertSetEqual({AttributeKind.ModeView}, PredefinedAttribute.Converse.Kinds)

	def test_Kinds_ValueOrFunction(self) -> None:
		"""``P'LEFT`` of a scalar type is a value, ``A'LEFT [(N)]`` of an array a function."""
		for attribute in (
			PredefinedAttribute.Ascending,
			PredefinedAttribute.High,
			PredefinedAttribute.Left,
			PredefinedAttribute.Low,
			PredefinedAttribute.Right
		):
			with self.subTest(attribute=attribute):
				self.assertSetEqual({AttributeKind.Value, AttributeKind.Function}, attribute.Kinds)

	def test_Kinds_Length(self) -> None:
		"""``P'LENGTH`` of a discrete or physical type is a pure function, ``A'LENGTH [(N)]`` of an array a function."""
		self.assertSetEqual({AttributeKind.PureFunction, AttributeKind.Function}, PredefinedAttribute.Length.Kinds)

	def test_Kinds_Value_Attribute(self) -> None:
		"""``T'VALUE(X)`` of a scalar type is a pure function, ``R'VALUE`` of a range a value."""
		self.assertSetEqual({AttributeKind.PureFunction, AttributeKind.Value}, PredefinedAttribute.Value.Kinds)

	def test_AcceptsParameter(self) -> None:
		"""Attributes of kind range, subtype or signal accept a parameter; for a function, it's a function call."""
		for attribute in (
			PredefinedAttribute.Range,
			PredefinedAttribute.ReverseRange,
			PredefinedAttribute.Index,
			PredefinedAttribute.Delayed,
			PredefinedAttribute.Stable,
			PredefinedAttribute.Quiet
		):
			with self.subTest(attribute=attribute):
				self.assertTrue(attribute.AcceptsParameter)

		for attribute in (
			PredefinedAttribute.Length,
			PredefinedAttribute.High,
			PredefinedAttribute.Image,
			PredefinedAttribute.Element,
			PredefinedAttribute.Record
		):
			with self.subTest(attribute=attribute):
				self.assertFalse(attribute.AcceptsParameter)

	def test_AcceptsParameter_Kinds(self) -> None:
		"""Only an attribute of kind range, subtype or signal accepts a parameter, but not each of them."""
		for attribute in PredefinedAttribute:
			if attribute.AcceptsParameter:
				with self.subTest(attribute=attribute):
					self.assertTrue(attribute.Kinds & {AttributeKind.Range, AttributeKind.Subtype, AttributeKind.Signal})

		for attribute in (
			PredefinedAttribute.DesignatedSubtype,
			PredefinedAttribute.Element,
			PredefinedAttribute.Subtype,
			PredefinedAttribute.Transaction
		):
			with self.subTest(attribute=attribute):
				self.assertFalse(attribute.AcceptsParameter)

	def test_NoSignatureNoParameter(self) -> None:
		name = AttributeName("range", SimpleName("sig"))

		self.assertIsNone(name.Signature)
		self.assertIsNone(name.Parameter)

	def test_Parameter(self) -> None:
		"""``m'range(2)``."""
		prefix =    SimpleName("m")
		parameter = IntegerLiteral(2)
		name =      AttributeName("range", prefix, parameter=parameter)

		self.assertIs(parameter, name.Parameter)
		self.assertIs(name, parameter.Parent)
		self.assertIs(name, prefix.Parent)
		self.assertIsNone(name.Signature)
		self.assertEqual("m'range(2)", str(name))

	def test_Signature(self) -> None:
		"""``f[integer return bit]'path_name``."""
		parameterType = _subtypeSymbol("integer")
		returnType =    _subtypeSymbol("bit")
		signature =     SubprogramSignature([parameterType], returnType)
		name =          AttributeName("path_name", SimpleName("f"), signature=signature)

		self.assertIs(signature, name.Signature)
		self.assertIs(name, signature.Parent)
		self.assertIs(signature, parameterType.Parent)
		self.assertIs(signature, returnType.Parent)
		self.assertIsNone(name.Parameter)
		self.assertEqual("f[integer return bit]'path_name", str(name))

	def test_SignatureAndParameter(self) -> None:
		"""``f[bit]'user(1)``: the model keeps both, whatever the attribute."""
		name = AttributeName(
			"user", SimpleName("f"), signature=SubprogramSignature([_subtypeSymbol("bit")]), parameter=IntegerLiteral(1)
		)

		self.assertEqual("f[bit]'user(1)", str(name))

	def test_Signature_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			AttributeName("path_name", SimpleName("f"), signature=_subtypeSymbol("integer"))

		self.assertEqual("Parameter 'signature' is not of type 'SubprogramSignature'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Symbol.SimpleSubtypeSymbol'."], context.exception.__notes__)

	def test_Parameter_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			AttributeName("range", SimpleName("m"), parameter=2)

		self.assertEqual("Parameter 'parameter' is not an expression.", str(context.exception))
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)


class AllNames(Testcase):
	"""``use ieee.numeric_std.all;`` - ``AllName`` is a ``SelectedName`` fixed to the identifier
	``"all"``."""

	def test_Construction(self) -> None:
		prefix = SimpleName("numeric_std")
		name = AllName(prefix)

		self.assertEqual("all", name.Identifier)
		self.assertEqual("numeric_std.all", str(name))

	def test_IsExpandedName(self) -> None:
		self.assertFalse(AllName(SelectedName("numeric_std", SimpleName("ieee"))).IsExpandedName)


class OpenNames(Testcase):
	"""
	Open names with and without a parent.

	Regression test: the ``parent`` argument was previously forwarded positionally into ``Name.
	__init__``'s ``prefix`` parameter instead of its ``parent`` parameter (``super().__init__("open",
	parent)``), so any ``OpenName(parent=...)`` call crashed with an ``AttributeError`` the moment
	``Name.__init__`` tried to read ``prefix._root`` off whatever non-``Name`` object had been passed
	as ``parent``.
	"""

	def test_ConstructionWithoutParent(self) -> None:
		name = OpenName()

		self.assertEqual("open", name.Identifier)
		self.assertIsNone(name.Prefix)
		self.assertIsNone(name.Parent)
		self.assertEqual("open", str(name))

	def test_ConstructionWithParent(self) -> None:
		parent = _Element()
		name = OpenName(parent)

		self.assertIs(parent, name.Parent)
		self.assertIsNone(name.Prefix)


class DesignRootPathNames(Testcase):
	def test_Construction(self) -> None:
		"""``.``."""
		root = DesignRootPathName()

		self.assertIsNone(root.Prefix)
		self.assertIs(root, root.Root)
		self.assertIsNone(root.Parent)
		self.assertEqual(".", str(root))

	def test_WithParent(self) -> None:
		parent = _Element()
		root =   DesignRootPathName(parent)

		self.assertIs(parent, root.Parent)


class LibraryRootPathNames(Testcase):
	def test_Construction(self) -> None:
		"""``@Lib``."""
		root = LibraryRootPathName("Lib")

		self.assertEqual("Lib", root.Identifier)
		self.assertEqual("lib", root.NormalizedIdentifier)
		self.assertIsNone(root.Prefix)
		self.assertIs(root, root.Root)
		self.assertIsNone(root.Parent)
		self.assertEqual("@Lib", str(root))

	def test_WithParent(self) -> None:
		parent = _Element()
		root =   LibraryRootPathName("lib", parent)

		self.assertIs(parent, root.Parent)

	def test_Identifier_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			LibraryRootPathName(None)

		self.assertEqual("Parameter 'identifier' is None.", str(context.exception))

	def test_Identifier_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			LibraryRootPathName(SimpleName("lib"))

		self.assertEqual("Parameter 'identifier' is not of type 'str'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Name.SimpleName'."], context.exception.__notes__)

	def test_Identifier_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			LibraryRootPathName("")

		self.assertEqual("Parameter 'identifier' is empty.", str(context.exception))


class RelativeUpPathNames(Testcase):
	def test_Construction(self) -> None:
		"""``^.``."""
		up = RelativeUpPathName()

		self.assertIsNone(up.Prefix)
		self.assertIs(up, up.Root)
		self.assertIsNone(up.Parent)
		self.assertEqual("^.", str(up))

	def test_Prefix(self) -> None:
		"""``^.^.``: two steps up."""
		first =  RelativeUpPathName()
		second = RelativeUpPathName(first)

		self.assertIs(first, second.Prefix)
		self.assertIs(first, second.Root)
		self.assertIsNone(first.Parent)
		self.assertEqual("^.^.", str(second))

	def test_WithParent(self) -> None:
		parent = _Element()
		up =     RelativeUpPathName(None, parent)

		self.assertIs(parent, up.Parent)

	def test_Prefix_Type(self) -> None:
		"""``dut.^.`` is illegal: a step up follows a step up only."""
		with self.assertRaises(TypeError) as context:
			RelativeUpPathName(SimplePathName("dut"))

		self.assertEqual("Parameter 'prefix' is not of type 'RelativeUpPathName'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Name.SimplePathName'."], context.exception.__notes__)


class SimplePathNames(Testcase):
	def test_Construction(self) -> None:
		"""``Dut``."""
		pathName = SimplePathName("Dut")

		self.assertEqual("Dut", pathName.Identifier)
		self.assertEqual("dut", pathName.NormalizedIdentifier)
		self.assertIsNone(pathName.Prefix)
		self.assertIs(pathName, pathName.Root)
		self.assertIsNone(pathName.Parent)
		self.assertEqual("Dut", str(pathName))

	def test_Prefix_DesignRoot(self) -> None:
		"""``.tb.dut``."""
		root =  DesignRootPathName()
		first = SimplePathName("tb", root)
		last =  SimplePathName("dut", first)

		self.assertIs(root, first.Prefix)
		self.assertIs(first, last.Prefix)
		self.assertIs(root, last.Root)
		self.assertIsNone(root.Parent)
		self.assertIsNone(first.Parent)
		self.assertEqual(".tb.dut", str(last))

	def test_Prefix_LibraryRoot(self) -> None:
		"""``@lib.pkg``."""
		root =     LibraryRootPathName("lib")
		pathName = SimplePathName("pkg", root)

		self.assertIs(root, pathName.Root)
		self.assertEqual("@lib.pkg", str(pathName))

	def test_Prefix_RelativeUp(self) -> None:
		"""``^.dut``."""
		up =       RelativeUpPathName()
		pathName = SimplePathName("dut", up)

		self.assertIs(up, pathName.Root)
		self.assertEqual("^.dut", str(pathName))

	def test_WithParent(self) -> None:
		parent =   _Element()
		pathName = SimplePathName("dut", None, parent)

		self.assertIs(parent, pathName.Parent)

	def test_Identifier_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			SimplePathName(None)

		self.assertEqual("Parameter 'identifier' is None.", str(context.exception))

	def test_Identifier_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			SimplePathName(SimpleName("dut"))

		self.assertEqual("Parameter 'identifier' is not of type 'str'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Name.SimpleName'."], context.exception.__notes__)

	def test_Identifier_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			SimplePathName("")

		self.assertEqual("Parameter 'identifier' is empty.", str(context.exception))

	def test_Prefix_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			SimplePathName("dut", SimpleName("tb"))

		self.assertEqual("Parameter 'prefix' is not of type 'PathName'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Name.SimpleName'."], context.exception.__notes__)


class IndexedPathNames(Testcase):
	def test_Construction(self) -> None:
		"""``Gen(3)``: the label of a for generate statement with an index."""
		index =    IntegerLiteral(3)
		pathName = IndexedPathName("Gen", index)

		self.assertEqual("Gen", pathName.Identifier)
		self.assertEqual("gen", pathName.NormalizedIdentifier)
		self.assertIs(index, pathName.Index)
		self.assertIs(pathName, index.Parent)
		self.assertIsNone(pathName.Prefix)
		self.assertIs(pathName, pathName.Root)
		self.assertIsNone(pathName.Parent)
		self.assertEqual("Gen(3)", str(pathName))

	def test_Prefix(self) -> None:
		"""``.tb.gen(3)``."""
		root =     DesignRootPathName()
		first =    SimplePathName("tb", root)
		pathName = IndexedPathName("gen", IntegerLiteral(3), first)

		self.assertIs(first, pathName.Prefix)
		self.assertIs(root, pathName.Root)
		self.assertIsNone(first.Parent)
		self.assertEqual(".tb.gen(3)", str(pathName))

	def test_WithParent(self) -> None:
		parent =   _Element()
		pathName = IndexedPathName("gen", IntegerLiteral(3), None, parent)

		self.assertIs(parent, pathName.Parent)

	def test_Identifier_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			IndexedPathName(None, IntegerLiteral(3))

		self.assertEqual("Parameter 'identifier' is None.", str(context.exception))

	def test_Identifier_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			IndexedPathName(SimpleName("gen"), IntegerLiteral(3))

		self.assertEqual("Parameter 'identifier' is not of type 'str'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Name.SimpleName'."], context.exception.__notes__)

	def test_Identifier_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			IndexedPathName("", IntegerLiteral(3))

		self.assertEqual("Parameter 'identifier' is empty.", str(context.exception))

	def test_Index_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			IndexedPathName("gen", None)

		self.assertEqual("Parameter 'index' is None.", str(context.exception))

	def test_Index_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			IndexedPathName("gen", 3)

		self.assertEqual("Parameter 'index' is not an expression.", str(context.exception))
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Prefix_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			IndexedPathName("gen", IntegerLiteral(3), SimpleName("tb"))

		self.assertEqual("Parameter 'prefix' is not of type 'PathName'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Name.SimpleName'."], context.exception.__notes__)


class ExternalNames(Testcase):
	def test_Signal(self) -> None:
		"""``<<signal .tb.dut.S : bit>>``."""
		root =     DesignRootPathName()
		first =    SimplePathName("tb", root)
		second =   SimplePathName("dut", first)
		pathname = SimplePathName("S", second)
		subtype =  _subtypeSymbol("bit")
		name =     ExternalSignalName(pathname, subtype)

		self.assertIs(pathname, name.Pathname)
		self.assertEqual("S", name.Pathname.Identifier)
		self.assertEqual("s", name.Pathname.NormalizedIdentifier)
		self.assertIs(root, name.Pathname.Root)
		self.assertIs(name, root.Parent)
		self.assertIs(name, first.Parent)
		self.assertIs(name, second.Parent)
		self.assertIs(name, pathname.Parent)
		self.assertIs(subtype, name.Subtype)
		self.assertIs(name, subtype.Parent)
		self.assertEqual("", name.Identifier)
		self.assertIsNone(name.Prefix)
		self.assertIs(name, name.Root)
		self.assertIsNone(name.Parent)
		self.assertEqual("<<signal .tb.dut.S : bit?>>", str(name))

	def test_Signal_Index(self) -> None:
		"""``<<signal .tb.gen(3).s : bit>>``."""
		index =   IntegerLiteral(3)
		indexed = IndexedPathName("gen", index, SimplePathName("tb", DesignRootPathName()))
		name =    ExternalSignalName(SimplePathName("s", indexed), _subtypeSymbol("bit"))

		self.assertIs(name, indexed.Parent)
		self.assertIs(indexed, index.Parent)
		self.assertEqual("<<signal .tb.gen(3).s : bit?>>", str(name))

	def test_Constant(self) -> None:
		"""``<<constant @lib.pkg.c : natural>>``."""
		root =    LibraryRootPathName("lib")
		package = SimplePathName("pkg", root)
		name =    ExternalConstantName(SimplePathName("c", package), _subtypeSymbol("natural"))

		self.assertIs(name, root.Parent)
		self.assertIs(name, package.Parent)
		self.assertEqual("<<constant @lib.pkg.c : natural?>>", str(name))

	def test_Constant_NestedPackages(self) -> None:
		"""``<<constant @lib.outer.inner.c : natural>>``."""
		outer = SimplePathName("outer", LibraryRootPathName("lib"))
		name =  ExternalConstantName(SimplePathName("c", SimplePathName("inner", outer)), _subtypeSymbol("natural"))

		self.assertEqual("<<constant @lib.outer.inner.c : natural?>>", str(name))

	def test_Variable(self) -> None:
		"""``<<variable ^.counter : natural>>``."""
		up =   RelativeUpPathName()
		name = ExternalVariableName(SimplePathName("counter", up), _subtypeSymbol("natural"))

		self.assertIs(name, up.Parent)
		self.assertEqual("<<variable ^.counter : natural?>>", str(name))

	def test_Variable_ObjectOnly(self) -> None:
		"""``<<variable counter : natural>>``: a relative pathname without a circumflex accent."""
		pathname = SimplePathName("counter")
		name =     ExternalVariableName(pathname, _subtypeSymbol("natural"))

		self.assertIs(pathname, name.Pathname.Root)
		self.assertEqual("<<variable counter : natural?>>", str(name))

	def test_WithParent(self) -> None:
		parent = _Element()
		name =   ExternalSignalName(SimplePathName("s"), _subtypeSymbol("bit"), parent)

		self.assertIs(parent, name.Parent)

	def test_Pathname_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			ExternalSignalName(None, _subtypeSymbol("bit"))

		self.assertEqual("Parameter 'pathname' is None.", str(context.exception))

	def test_Pathname_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			ExternalSignalName(SelectedName("s", SimpleName("dut")), _subtypeSymbol("bit"))

		self.assertEqual("Parameter 'pathname' is not of type 'SimplePathName'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Name.SelectedName'."], context.exception.__notes__)

	def test_Pathname_Indexed(self) -> None:
		"""``.tb.gen(3)`` is illegal: the rightmost path name is the object simple name."""
		with self.assertRaises(TypeError) as context:
			ExternalSignalName(IndexedPathName("gen", IntegerLiteral(3)), _subtypeSymbol("bit"))

		self.assertEqual("Parameter 'pathname' is not of type 'SimplePathName'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Name.IndexedPathName'."], context.exception.__notes__)

	def test_Pathname_PackageEmpty(self) -> None:
		"""``@lib.c`` is illegal: a package pathname names at least one package."""
		with self.assertRaises(ValueError) as context:
			ExternalConstantName(SimplePathName("c", LibraryRootPathName("lib")), _subtypeSymbol("natural"))

		self.assertEqual(
			"Parameter 'pathname' is a package pathname without a package simple name.",
			str(context.exception)
		)
		self.assertEqual(["Got value '@lib.c'."], context.exception.__notes__)

	def test_Pathname_PackageIndex(self) -> None:
		"""``@lib.pkg(1).c`` is illegal: only a generate statement label has an index."""
		package = IndexedPathName("pkg", IntegerLiteral(1), LibraryRootPathName("lib"))
		with self.assertRaises(ValueError) as context:
			ExternalConstantName(SimplePathName("c", package), _subtypeSymbol("natural"))

		self.assertEqual("Parameter 'pathname' is a package pathname with an index.", str(context.exception))
		self.assertEqual(["Got value '@lib.pkg(1).c'."], context.exception.__notes__)

	def test_Subtype_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			ExternalSignalName(SimplePathName("s"), None)

		self.assertEqual("Parameter 'subtype' is None.", str(context.exception))

	def test_Subtype_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			ExternalSignalName(SimplePathName("s"), SimpleName("bit"))

		self.assertEqual("Parameter 'subtype' is not of type 'Symbol'.", str(context.exception))
		self.assertEqual(["Got type 'pyVHDLModel.Name.SimpleName'."], context.exception.__notes__)
