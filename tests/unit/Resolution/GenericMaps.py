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
Generic maps of package instantiations (IEEE Std 1076-2008, 4.9, 6.5.6.2 and 6.5.7.2): the actuals of the generics and
the copies of the declarations depending on a generic.

The analysis associates each generic of the uninstantiated package with its actual; a package instantiation substitutes
the generics referenced by the declarations of the uninstantiated package by their actuals. It copies its generics and
the declarations depending on a generic, and shares the other declarations.
"""
from importlib                 import import_module

from pyTooling.Testing         import Testcase
from pyTooling.Warning         import WarningCollector

from pyVHDLModel.Association   import GenericAssociationItem
from pyVHDLModel.Base          import CopyMixin, Direction, ModelEntity, Mode, MultipleNamedEntityMixin, \
                                      NamedEntityMixin, SimpleRange
from pyVHDLModel.Declaration   import Alias
from pyVHDLModel.DesignUnit    import LibraryClause, Package
from pyVHDLModel.Exception     import GenericMapWarning, NotImplementedWarning, PackageInstantiationNotLinkedError, \
                                      UnresolvedNameWarning, UnresolvedTypeMarkWarning
from pyVHDLModel.Expression    import AdditionExpression, IntegerLiteral, SubtractionExpression
from pyVHDLModel.Instantiation import PackageInstantiation
from pyVHDLModel.Interface     import CompositeModeViewElement, GenericConstantInterfaceItem, \
                                      GenericFunctionInterfaceItem, GenericPackageInterfaceItem, \
                                      GenericTypeInterfaceItem, InterfacePackage, ParameterConstantInterfaceItem, \
                                      SimpleModeViewElement
from pyVHDLModel.Name          import AttributeKind, AttributeName, OpenName, SelectedName, SimpleName
from pyVHDLModel.Object        import Constant, Obj
from pyVHDLModel.Subprogram    import Function, FunctionDeclaration, Subprogram, SubprogramSignature
from pyVHDLModel.Symbol        import LibraryReferenceSymbol, PackageReferenceSymbol, \
                                      SimpleObjectOrFunctionCallSymbol, SimpleSubtypeSymbol, \
                                      ConstrainedArraySubtypeSymbol
from pyVHDLModel.Type          import AccessType, AnonymousType, ArrayType, BaseType, ProtectedType, RecordType, \
                                      RecordTypeElement, Subtype

from tests.unit                import _subtypeSymbol
from tests.unit.Visibility     import _constant, _design, _enumeration, _use


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _name(name: str) -> SimpleObjectOrFunctionCallSymbol:
	"""An actual, which is a name, e.g. ``integer``; a dotted name is an expanded name, e.g. ``work.types.word``."""
	*prefixes, suffix = name.split(".")
	if len(prefixes) == 0:
		return SimpleObjectOrFunctionCallSymbol(SimpleName(suffix))

	prefix = SimpleName(prefixes[0])
	for identifier in prefixes[1:]:
		prefix = SelectedName(identifier, prefix)

	return SimpleObjectOrFunctionCallSymbol(SelectedName(suffix, prefix))


def _libraryClause(identifier: str) -> LibraryClause:
	"""A library clause of one library."""
	return LibraryClause([LibraryReferenceSymbol(SimpleName(identifier))])


def _association(formal: str | None, actual) -> GenericAssociationItem:
	"""A named generic association, or a positional one, if ``formal`` is ``None``."""
	return GenericAssociationItem(None if formal is None else SimpleName(formal), actual)


def _constantGeneric(identifiers: tuple[str, ...], default: int | None = None) -> GenericConstantInterfaceItem:
	"""A generic constant of subtype ``natural``, e.g. ``constant N : natural := 8``."""
	return GenericConstantInterfaceItem(
		identifiers,
		Mode.In,
		_subtypeSymbol("natural"),
		None if default is None else IntegerLiteral(default)
	)


def _instantiation(identifier: str, package: str, *associations: GenericAssociationItem) -> PackageInstantiation:
	"""``package <identifier> is new work.<package> generic map (<associations>);``."""
	return PackageInstantiation(
		identifier,
		PackageReferenceSymbol(SelectedName(package, SimpleName("work"))),
		genericAssociationItems=associations
	)


def _interfacePackage(identifier: str, package: str) -> GenericPackageInterfaceItem:
	"""``package <identifier> is new work.<package> generic map (<>)``."""
	return GenericPackageInterfaceItem(
		identifier,
		genericPackage=PackageReferenceSymbol(SelectedName(package, SimpleName("work")))
	)


def _function(identifier: str, typeMark: str) -> Function:
	"""``function <identifier>(a : <typeMark>) return <typeMark>;``."""
	parameter = ParameterConstantInterfaceItem(("a", ), Mode.In, _subtypeSymbol(typeMark))
	return FunctionDeclaration(identifier, _subtypeSymbol(typeMark), parameterItems=[parameter])


def _analyze(*designUnits) -> list:
	"""Analyze the design units in library ``lib``; return the collected warnings."""
	with WarningCollector() as collector:
		_design(*designUnits, analyze=False).Analyze()

	return list(collector.Warnings)


class GenericTypes(Testcase):
	"""The actual of a generic type is the type or subtype its subtype indication denotes (6.5.6.2)."""

	def setUp(self) -> None:
		self._genericPackage = Package("gp", genericItems=[GenericTypeInterfaceItem("T")])

	def test_Named(self) -> None:
		"""``package p is new work.gp generic map (T => integer);``"""
		actual =        _name("integer")
		instantiation = _instantiation("p", "gp", _association("T", actual))
		design =        _design(self._genericPackage, instantiation)

		integer = design.Libraries["std"].Packages["standard"].Types["integer"]
		self.assertDictEqual({"t": integer}, instantiation.Actuals)
		self.assertIs(integer, actual.Reference)

	def test_Positional(self) -> None:
		"""``generic map (integer)``"""
		instantiation = _instantiation("p", "gp", _association(None, _name("integer")))
		design =        _design(self._genericPackage, instantiation)

		self.assertIs(design.Libraries["std"].Packages["standard"].Types["integer"], instantiation.Actuals["t"])

	def test_Subtype(self) -> None:
		"""``generic map (T => natural)``: a subtype."""
		instantiation = _instantiation("p", "gp", _association("T", _name("natural")))
		design =        _design(self._genericPackage, instantiation)

		self.assertIs(design.Libraries["std"].Packages["standard"].Subtypes["natural"], instantiation.Actuals["t"])

	def test_UseClause(self) -> None:
		"""``use work.types.all; package p is new work.gp generic map (T => state);``"""
		state =         _enumeration("state", "idle", "busy")
		instantiation = _instantiation("p", "gp", _association("T", _name("state")))
		instantiation.AddContextItem(_use("work.types.all"))
		_design(Package("types", declaredItems=[state]), self._genericPackage, instantiation)

		self.assertIs(state, instantiation.Actuals["t"])

	def test_ExpandedName(self) -> None:
		"""``generic map (T => work.types.state)``"""
		state =         _enumeration("state", "idle", "busy")
		instantiation = _instantiation("p", "gp", _association("T", _name("work.types.state")))
		_design(Package("types", declaredItems=[state]), self._genericPackage, instantiation)

		self.assertIs(state, instantiation.Actuals["t"])

	def test_AttributeName(self) -> None:
		"""``generic map (T => bit_vector'element)``: the kind of the attribute name is reset with the analysis."""
		actual =        SimpleObjectOrFunctionCallSymbol(AttributeName("element", SimpleName("bit_vector")))
		instantiation = _instantiation("p", "gp", _association("T", actual))
		design =        _design(self._genericPackage, instantiation)

		self.assertIs(design.Libraries["std"].Packages["standard"].Types["bit"], instantiation.Actuals["t"])
		self.assertIs(AttributeKind.Subtype, actual.Name.Kind)

		design.ResetAnalysis()

		self.assertIsNone(actual.Name.Kind)


class GenericConstants(Testcase):
	"""The actual of a generic constant is the associated expression, else its default expression (6.5.6.2)."""

	def test_Named(self) -> None:
		"""``generic (constant N : natural); ... generic map (N => 4);``"""
		actual =        IntegerLiteral(4)
		instantiation = _instantiation("p", "gp", _association("N", actual))
		_design(Package("gp", genericItems=[_constantGeneric(("N", ))]), instantiation)

		self.assertDictEqual({"n": actual}, instantiation.Actuals)

	def test_Positional(self) -> None:
		"""``generic (constant A, B : natural); ... generic map (1, 2);``: each identifier is a position."""
		first =         IntegerLiteral(1)
		second =        IntegerLiteral(2)
		instantiation = _instantiation("p", "gp", _association(None, first), _association(None, second))
		_design(Package("gp", genericItems=[_constantGeneric(("A", "B"))]), instantiation)

		self.assertDictEqual({"a": first, "b": second}, instantiation.Actuals)

	def test_PositionalAndNamed(self) -> None:
		"""``generic (constant A, B : natural); ... generic map (1, B => 2);``"""
		first =         IntegerLiteral(1)
		second =        IntegerLiteral(2)
		instantiation = _instantiation("p", "gp", _association(None, first), _association("B", second))
		_design(Package("gp", genericItems=[_constantGeneric(("A", "B"))]), instantiation)

		self.assertDictEqual({"a": first, "b": second}, instantiation.Actuals)

	def test_Default(self) -> None:
		"""``generic (constant N : natural := 8);``, not associated: the default expression."""
		generic =       _constantGeneric(("N", ), 8)
		instantiation = _instantiation("p", "gp")
		_design(Package("gp", genericItems=[generic]), instantiation)

		self.assertIs(generic.DefaultExpression, instantiation.Actuals["n"])

	def test_Open(self) -> None:
		"""``generic map (N => open)``: the default expression."""
		generic =       _constantGeneric(("N", ), 8)
		instantiation = _instantiation("p", "gp", _association("N", OpenName()))
		_design(Package("gp", genericItems=[generic]), instantiation)

		self.assertIs(generic.DefaultExpression, instantiation.Actuals["n"])


class GenericPackages(Testcase):
	"""The actual of a generic package is an instance of its uninstantiated package (6.5.7.2)."""

	def setUp(self) -> None:
		self._genericPackage =   Package("gp", genericItems=[GenericTypeInterfaceItem("T")])
		self._instance =         _instantiation("p1", "gp", _association("T", _name("integer")))
		self._interfacePackage = _interfacePackage("ip", "gp")
		self._outerPackage =     Package("gp2", genericItems=[self._interfacePackage])

	def test_ExpandedName(self) -> None:
		"""``package p2 is new work.gp2 generic map (ip => work.p1);``"""
		actual =        _name("work.p1")
		instantiation = _instantiation("p2", "gp2", _association("ip", actual))
		_design(self._genericPackage, self._instance, self._outerPackage, instantiation)

		self.assertDictEqual({"ip": self._instance}, instantiation.Actuals)
		self.assertIs(self._instance, actual.Reference)

	def test_SimpleName(self) -> None:
		"""``use work.p1; package p2 is new work.gp2 generic map (ip => p1);``"""
		instantiation = _instantiation("p2", "gp2", _association("ip", _name("p1")))
		instantiation.AddContextItem(_use("work.p1"))
		_design(self._genericPackage, self._instance, self._outerPackage, instantiation)

		self.assertIs(self._instance, instantiation.Actuals["ip"])

	def test_IEEE(self) -> None:
		"""``package fixed_pkg is new IEEE.fixed_generic_pkg generic map (<>)`` takes ``IEEE.fixed_pkg``."""
		interfacePackage = GenericPackageInterfaceItem(
			"fixed_pkg",
			genericPackage=PackageReferenceSymbol(SelectedName("fixed_generic_pkg", SimpleName("IEEE")))
		)
		instantiation =    _instantiation("p", "gp", _association("fixed_pkg", _name("IEEE.fixed_pkg")))
		instantiation.AddContextItem(_libraryClause("ieee"))
		design =           _design(
			Package("gp", [_libraryClause("ieee")], genericItems=[interfacePackage]),
			instantiation,
			ieee=True
		)

		self.assertIs(design.Libraries["ieee"].Packages["fixed_pkg"], instantiation.Actuals["fixed_pkg"])


class InstanceMapping(Testcase):
	"""A package instantiation substitutes the generics of its uninstantiated package by their actuals (4.9)."""

	def setUp(self) -> None:
		self._genericType =     GenericTypeInterfaceItem("T")
		self._genericConstant = _constantGeneric(("A", "B"))
		self._function =        _function("f", "T")
		self._genericPackage =  Package(
			"gp",
			genericItems=[self._genericType, self._genericConstant],
			declaredItems=[self._function]
		)
		self._first =           IntegerLiteral(1)
		self._instance =        _instantiation(
			"p1",
			"gp",
			_association("T", _name("integer")),
			_association("A", self._first),
			_association("B", IntegerLiteral(2))
		)

	def test_GenericType(self) -> None:
		"""``function f(a : T) return T;`` in ``p1``: the type mark ``T`` denotes ``integer``."""
		design = _design(self._genericPackage, self._instance)

		integer = design.Libraries["std"].Packages["standard"].Types["integer"]
		self.assertIs(self._genericType, self._function.ReturnType.Reference)
		self.assertIs(integer, self._instance.MapToInstance(self._function.ReturnType.Reference))
		for parameter in self._function.ParameterItems:
			self.assertIs(integer, self._instance.MapToInstance(parameter.Subtype.Reference))

	def test_GenericConstant(self) -> None:
		"""A generic constant of several identifiers is given by one of its single declarations."""
		_design(self._genericPackage, self._instance)

		self.assertIs(self._first, self._instance.MapToInstance(self._genericConstant.SingleDeclarations[0]))

	def test_GenericConstant_SeveralIdentifiers(self) -> None:
		"""The generic constant ``A, B`` itself is ambiguous."""
		_design(self._genericPackage, self._instance)

		with self.assertRaises(ValueError) as context:
			self._instance.MapToInstance(self._genericConstant)

		self.assertEqual("Parameter 'entity' is a generic constant of several identifiers.", str(context.exception))
		self.assertListEqual(
			["Got identifiers 'A, B'.", "Use one of its single declarations."],
			context.exception.__notes__
		)

	def test_UninstantiatedPackage(self) -> None:
		"""The uninstantiated package denotes the package instantiation."""
		_design(self._genericPackage, self._instance)

		self.assertIs(self._instance, self._instance.MapToInstance(self._genericPackage))

	def test_Declaration(self) -> None:
		"""A declaration of the uninstantiated package, which doesn't depend on a generic, denotes itself."""
		shared = _function("g", "natural")
		self._genericPackage.AddDeclaredItem(shared)
		_design(self._genericPackage, self._instance)

		self.assertIs(shared, self._instance.MapToInstance(shared))

	def test_CopiedDeclaration(self) -> None:
		"""``function f(a : T) return T;`` depends on ``T``: it denotes its copy."""
		_design(self._genericPackage, self._instance)

		self.assertIs(self._instance.Copies[self._function], self._instance.MapToInstance(self._function))

	def test_GenericPackage(self) -> None:
		"""In ``p2 is new work.gp2 generic map (ip => work.p1)``: ``ip`` denotes ``p1``, a generic of ``gp`` its actual."""
		interfacePackage = _interfacePackage("ip", "gp")
		instantiation =    _instantiation("p2", "gp2", _association("ip", _name("work.p1")))
		design =           _design(
			self._genericPackage,
			self._instance,
			Package("gp2", genericItems=[interfacePackage]),
			instantiation
		)

		integer = design.Libraries["std"].Packages["standard"].Types["integer"]
		self.assertIs(self._instance, instantiation.MapToInstance(interfacePackage))
		self.assertIs(integer, instantiation.MapToInstance(self._genericType))
		self.assertIs(self._instance.Copies[self._function], instantiation.MapToInstance(self._function))

	def test_OtherGeneric(self) -> None:
		"""A generic of another package denotes itself."""
		other = GenericTypeInterfaceItem("U")
		_design(self._genericPackage, self._instance, Package("gq", genericItems=[other]))

		self.assertIs(other, self._instance.MapToInstance(other))

	def test_NotLinked(self) -> None:
		"""A package instantiation, which isn't linked to its generic package, raises an exception."""
		with self.assertRaises(PackageInstantiationNotLinkedError) as context:
			self._instance.MapToInstance(self._genericType)

		self.assertEqual(
			"Package instantiation 'p1' isn't linked to its generic package 'work.gp'.",
			str(context.exception)
		)
		self.assertListEqual(["Call 'Analyze()' before."], context.exception.__notes__)

	def test_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			self._instance.MapToInstance(None)

		self.assertEqual("Parameter 'entity' is None.", str(context.exception))

	def test_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			self._instance.MapToInstance("T")

		self.assertEqual("Parameter 'entity' is not of type 'ModelEntity'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)


def _genericPackage() -> tuple[Package, dict]:
	"""
	``package gp is generic (type T; constant C : natural := 3); ... end package;`` with dependent and shared items.

	Dependent: ``arr``, ``word``, ``K``, ``f``, ``h``, ``ptr``, ``node``. Shared: ``bits``, ``L``, ``g``, the incomplete
	type ``node``.
	"""
	items = {
		"T":          GenericTypeInterfaceItem("T"),
		"C":          _constantGeneric(("C", ), 3),
		"arr":        ArrayType("arr", [_subtypeSymbol("natural")], _subtypeSymbol("T")),
		"bits":       ArrayType("bits", [_subtypeSymbol("natural")], _subtypeSymbol("bit")),
		"word":       Subtype("word", ConstrainedArraySubtypeSymbol(
			SimpleName("bits"),
			[SimpleRange(IntegerLiteral(0), SubtractionExpression(_name("C"), IntegerLiteral(1)), Direction.To)]
		)),
		"K":          Constant(("K", ), _subtypeSymbol("natural"), _name("C")),
		"L":          Constant(("L", ), _subtypeSymbol("natural"), IntegerLiteral(8)),
		"f":          _function("f", "arr"),
		"g":          _function("g", "bits"),
		"h":          Alias("h", _name("f"), signature=SubprogramSignature([_subtypeSymbol("arr")], _subtypeSymbol("arr"))),
		"incomplete": AnonymousType("node"),
		"ptr":        AccessType("ptr", _subtypeSymbol("node")),
		"node":       RecordType("node", [
			RecordTypeElement(("value", ), _subtypeSymbol("T")),
			RecordTypeElement(("next", ), _subtypeSymbol("ptr"))
		])
	}
	genericPackage = Package(
		"gp",
		genericItems=[items["T"], items["C"]],
		declaredItems=[item for key, item in items.items() if key not in ("T", "C")]
	)
	return genericPackage, items


class DependentDeclarations(Testcase):
	"""A declared item naming a generic or a dependent item depends on a generic (4.9); the rule compares designators."""

	def test_Rule(self) -> None:
		"""Directly (``arr``, ``word``, ``K``, ``node``) and transitively (``f``, ``h``, ``ptr``), in declaration order."""
		genericPackage, items = _genericPackage()
		_design(genericPackage, analyze=False)

		self.assertTupleEqual(
			tuple(items[key] for key in ("arr", "word", "K", "f", "h", "ptr", "node")),
			genericPackage.FindDependentDeclarations()
		)

	def test_Shared(self) -> None:
		"""``bits``, ``L``, ``g`` and the incomplete type ``node`` name neither a generic nor a dependent item."""
		genericPackage, items = _genericPackage()
		dependents =            genericPackage.FindDependentDeclarations()

		for key in ("bits", "L", "g", "incomplete"):
			self.assertNotIn(items[key], dependents)

	def test_Operator(self) -> None:
		"""``generic (function "+" ...); constant K : natural := A + B;``: the operator names the generic function."""
		genericFunction = GenericFunctionInterfaceItem("+", _subtypeSymbol("natural"))
		constant =        Constant(("K", ), _subtypeSymbol("natural"), AdditionExpression(_name("A"), _name("B")))
		genericPackage =  Package("gp", genericItems=[genericFunction], declaredItems=[constant])

		self.assertTupleEqual((constant, ), genericPackage.FindDependentDeclarations())

	def test_UseClause(self) -> None:
		"""``generic (package ip is new work.gp generic map (<>)); use ip.all;``: the dependent items of ``gp``."""
		genericPackage, _ = _genericPackage()
		dependent = Constant(("X", ), _subtypeSymbol("word"), IntegerLiteral(0))
		shared =    Constant(("Y", ), _subtypeSymbol("bits"), IntegerLiteral(0))
		outerPackage = Package(
			"gp2",
			genericItems=[_interfacePackage("ip", "gp")],
			declaredItems=[_use("ip.all"), dependent, shared]
		)
		_design(genericPackage, outerPackage, analyze=False)

		self.assertTupleEqual((dependent, ), outerPackage.FindDependentDeclarations())

	def test_UseClause_NotFound(self) -> None:
		"""The uninstantiated package of ``ip`` isn't found: each later item naming anything is dependent."""
		interfacePackage = GenericPackageInterfaceItem("ip", genericPackage=PackageReferenceSymbol(SimpleName("gp")))
		before =           Constant(("X", ), _subtypeSymbol("bits"), IntegerLiteral(0))
		after =            Constant(("Y", ), _subtypeSymbol("bits"), IntegerLiteral(0))
		enumeration =      _enumeration("state", "idle", "busy")
		outerPackage =     Package(
			"gp2",
			genericItems=[interfacePackage],
			declaredItems=[before, _use("ip.all"), after, enumeration]
		)
		_design(outerPackage, analyze=False)

		self.assertTupleEqual((after, ), outerPackage.FindDependentDeclarations())


class CopyMixins(Testcase):
	"""The declarations a package instantiation can copy point to their original (:class:`CopyMixin`), no other entity."""

	def test_Hosts(self) -> None:
		"""Objects, types and subtypes, subprograms, aliases and interface packages."""
		for cls in (Obj, BaseType, Subprogram, Alias, InterfacePackage):
			with self.subTest(cls.__name__):
				self.assertTrue(issubclass(cls, CopyMixin))

	def test_Copyable(self) -> None:
		"""Every declaration class with ``Copy()`` has the mixin, except the elements of a record type or a mode view."""
		parts = (RecordTypeElement, SimpleModeViewElement, CompositeModeViewElement)
		for moduleName in ("Object", "Interface", "Declaration", "Type", "Subprogram", "Instantiation"):
			module = import_module(f"pyVHDLModel.{moduleName}")
			for cls in vars(module).values():
				if (
					isinstance(cls, type) and cls.__module__ == module.__name__ and issubclass(cls, ModelEntity)
					and issubclass(cls, (NamedEntityMixin, MultipleNamedEntityMixin)) and hasattr(cls, "Copy")
					and cls not in parts
				):
					with self.subTest(cls.__name__):
						self.assertTrue(issubclass(cls, CopyMixin))

	def test_NoHosts(self) -> None:
		"""A name, a symbol, an expression or a package has no original."""
		for entity in (SimpleName("a"), _subtypeSymbol("bit"), IntegerLiteral(1), Package("p")):
			with self.subTest(entity.__class__.__name__):
				self.assertNotIsInstance(entity, CopyMixin)
				self.assertFalse(hasattr(entity, "Original"))

	def test_NoCopy(self) -> None:
		"""A declaration, which isn't a copy, has no original."""
		self.assertIsNone(_constantGeneric(("C", )).Original)
		self.assertIsNone(_function("f", "bit").Original)


class Copies(Testcase):
	"""A package instantiation owns copies of its generics and of the dependent declarations, pointing to originals."""

	def setUp(self) -> None:
		self._genericPackage, self._items = _genericPackage()
		self._instance =                    _instantiation("p", "gp", _association("T", _name("integer")))

	def test_Copies(self) -> None:
		"""The generics and the dependent declarations are copied: a copy of the same class, owned by the instance."""
		_design(self._genericPackage, self._instance)

		copies = self._instance.Copies
		self.assertListEqual(
			[self._items[key] for key in ("T", "C", "arr", "word", "K", "f", "h", "ptr", "node")],
			list(copies)
		)
		for original, copy in copies.items():
			self.assertIsInstance(copy, CopyMixin)
			self.assertIsNot(original, copy)
			self.assertIs(original.__class__, copy.__class__)
			self.assertIs(original, copy.Original)
			self.assertIs(self._instance, copy.Parent)

	def test_Originals(self) -> None:
		"""A declaration, which isn't a copy, has no original."""
		_design(self._genericPackage, self._instance)

		self.assertIsNone(self._items["f"].Original)
		self.assertIsNone(self._items["bits"].Original)

	def test_References(self) -> None:
		"""A reference of a copy is what the reference of its original denotes in the package instantiation."""
		design = _design(self._genericPackage, self._instance)

		integer = design.Libraries["std"].Packages["standard"].Types["integer"]
		copies =  self._instance.Copies
		items =   self._items
		self.assertIs(integer, copies[items["arr"]].ElementType.Reference)
		self.assertIs(copies[items["arr"]], copies[items["f"]].ParameterItems[0].Subtype.Reference)
		self.assertIs(copies[items["arr"]], copies[items["f"]].ReturnType.Reference)
		self.assertIs(items["bits"], copies[items["word"]].Type.Reference)
		self.assertIs(items["bits"], copies[items["word"]].BaseType)
		self.assertIs(copies[items["node"]], copies[items["ptr"]].DesignatedSubtype.Reference)
		self.assertIs(integer, copies[items["node"]].Elements[0].Subtype.Reference)
		self.assertIs(copies[items["ptr"]], copies[items["node"]].Elements[1].Subtype.Reference)

	def test_Alias(self) -> None:
		"""The copy of ``alias h is f [arr return arr];`` aliases the copy of ``f``."""
		_design(self._genericPackage, self._instance)

		self.assertIs(self._items["f"], self._items["h"].Name.Reference)
		self.assertIs(self._instance.Copies[self._items["f"]], self._instance.Copies[self._items["h"]].Name.Reference)

	def test_ImplicitOperations(self) -> None:
		"""The implicit operations of the copy of ``arr`` operate on the copy."""
		_design(self._genericPackage, self._instance)

		copy =     self._instance.Copies[self._items["arr"]]
		equality = next(operation for operation in copy.ImplicitOperations if operation.Identifier == "=")
		self.assertIs(copy, equality.ParameterItems[0].Subtype.Reference)

	def test_MapToInstance(self) -> None:
		"""A copied declaration denotes its copy, a shared one itself, a copy of a generic the actual."""
		design = _design(self._genericPackage, self._instance)

		integer = design.Libraries["std"].Packages["standard"].Types["integer"]
		copies =  self._instance.Copies
		self.assertIs(copies[self._items["f"]], self._instance.MapToInstance(self._items["f"]))
		self.assertIs(copies[self._items["f"]], self._instance.MapToInstance(copies[self._items["f"]]))
		self.assertIs(self._items["g"], self._instance.MapToInstance(self._items["g"]))
		self.assertIs(integer, self._instance.MapToInstance(copies[self._items["T"]]))

	def test_NotCopyable(self) -> None:
		"""A protected type depending on ``T`` can't be copied yet: it's shared, a non-critical warning."""
		protectedType =  ProtectedType("pt", [_function("get", "T")])
		genericPackage = Package("gq", genericItems=[GenericTypeInterfaceItem("T")], declaredItems=[protectedType])
		instantiation =  _instantiation("p", "gq", _association("T", _name("integer")))
		warnings =       _analyze(genericPackage, instantiation)

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], NotImplementedWarning)
		self.assertEqual(
			"Declared item 'type pt' of package 'gq' depends on a generic, but can't be copied yet: package instantiation "
			"'p' shares it.",
			str(warnings[0])
		)
		self.assertIs(protectedType, warnings[0].Item)
		self.assertNotIn(protectedType, instantiation.Copies)

	def test_ResetAnalysis(self) -> None:
		"""The reset removes the copies; a new analysis copies the same declarations again."""
		design = _design(self._genericPackage, self._instance)
		first =  dict(self._instance.Copies)

		design.ResetAnalysis()
		self.assertDictEqual({}, self._instance.Copies)

		design.Analyze()
		copies = self._instance.Copies
		self.assertListEqual(list(first), list(copies))
		for original, copy in copies.items():
			self.assertIsNot(first[original], copy)
			self.assertIs(original, copy.Original)

		self.assertIs(copies[self._items["arr"]], copies[self._items["f"]].ParameterItems[0].Subtype.Reference)


class InstanceVisibility(Testcase):
	"""
	A use clause or an expanded name names the declarations of a package instantiation (4.9).

	These are the copies of its generics, its copied and its shared declarations. A type mark naming the copy of a
	generic type denotes the actual.
	"""

	def setUp(self) -> None:
		self._genericPackage, self._items = _genericPackage()
		self._actual =                      IntegerLiteral(5)
		self._instance =                    _instantiation(
			"p",
			"gp",
			_association("T", _name("integer")),
			_association("C", self._actual)
		)

	def _user(self, *useClauses: str, typeMark: str = "T") -> tuple[Package, Constant]:
		"""``package q is <use clauses> constant c1 : <typeMark> := 1; end package;``"""
		constant = _constant("c1", typeMark)
		package =  Package("q", [_use(useClause) for useClause in useClauses], declaredItems=[constant])
		return package, constant

	def test_IterateDeclarations(self) -> None:
		"""The copies of the generics, then the declarations of ``gp``, each replaced by its copy if copied."""
		_design(self._genericPackage, self._instance)

		copies = self._instance.Copies
		items =  self._items
		self.assertListEqual(
			[
				copies[items["T"]], copies[items["C"]], copies[items["arr"]], items["bits"], copies[items["word"]],
				copies[items["K"]], items["L"], copies[items["f"]], items["g"], copies[items["h"]], copies[items["ptr"]],
				copies[items["node"]]
			],
			list(self._instance.IterateDeclarations())
		)

	def test_UseAll(self) -> None:
		"""``use work.p.all;`` makes ``T`` visible, which denotes ``integer``, and ``C``, whose actual is ``5``."""
		package, constant = self._user("work.p.all")
		design =            _design(self._genericPackage, self._instance, package)

		integer = design.Libraries["std"].Packages["standard"].Types["integer"]
		copies =  self._instance.Copies
		self.assertIs(integer, constant.Subtype.Reference)
		self.assertTupleEqual((copies[self._items["C"]], ), package._namespace.Lookup("c").Declarations)
		self.assertIs(self._actual, self._instance.MapToInstance(copies[self._items["C"]]))
		self.assertTupleEqual((copies[self._items["K"]], ), package._namespace.Lookup("k").Declarations)
		self.assertTupleEqual((self._items["L"], ), package._namespace.Lookup("l").Declarations)

	def test_UseAll_Copy(self) -> None:
		"""``use work.p.all; constant c1 : arr := 1;``: ``arr`` denotes the copy."""
		package, constant = self._user("work.p.all", typeMark="arr")
		_design(self._genericPackage, self._instance, package)

		self.assertIs(self._instance.Copies[self._items["arr"]], constant.Subtype.Reference)

	def test_UseAll_Shared(self) -> None:
		"""``use work.p.all; constant c1 : bits := 1;``: ``bits`` denotes the shared declaration of ``gp``."""
		package, constant = self._user("work.p.all", typeMark="bits")
		_design(self._genericPackage, self._instance, package)

		self.assertIs(self._items["bits"], constant.Subtype.Reference)

	def test_UseMember(self) -> None:
		"""``use work.p.T; use work.p.C;``"""
		package, constant = self._user("work.p.T", "work.p.C")
		design =            _design(self._genericPackage, self._instance, package)

		self.assertIs(design.Libraries["std"].Packages["standard"].Types["integer"], constant.Subtype.Reference)
		self.assertTupleEqual(
			(self._instance.Copies[self._items["C"]], ),
			package._namespace.Lookup("c").Declarations
		)

	def test_ExpandedName(self) -> None:
		"""``constant c1 : work.p.T := 1;`` and, with ``use work.p;``, ``constant c2 : p.arr := 1;``."""
		constant = Constant(("c1", ), SimpleSubtypeSymbol(SelectedName("T", SelectedName("p", SimpleName("work")))))
		other =    Constant(("c2", ), SimpleSubtypeSymbol(SelectedName("arr", SimpleName("p"))))
		package =  Package("q", [_use("work.p")], declaredItems=[constant, other])
		design =   _design(self._genericPackage, self._instance, package)

		self.assertIs(design.Libraries["std"].Packages["standard"].Types["integer"], constant.Subtype.Reference)
		self.assertIs(self._instance.Copies[self._items["arr"]], other.Subtype.Reference)

	def test_TypeAttribute(self) -> None:
		"""``constant c1 : work.p.arr'element := 1;``: the element subtype of the copy of ``arr``."""
		typeMark = SimpleSubtypeSymbol(AttributeName(
			"element",
			SelectedName("arr", SelectedName("p", SimpleName("work")))
		))
		constant = Constant(("c1", ), typeMark)
		design =   _design(self._genericPackage, self._instance, Package("q", declaredItems=[constant]))

		self.assertIs(design.Libraries["std"].Packages["standard"].Types["integer"], typeMark.Reference)

	def test_DenoteBy(self) -> None:
		"""As a part of a type mark, the copy of ``T`` denotes the actual, ``T`` itself."""
		design = _design(self._genericPackage, self._instance)

		copy =   self._instance.Copies[self._items["T"]]
		symbol = _subtypeSymbol("T")
		self.assertIs(
			design.Libraries["std"].Packages["standard"].Types["integer"],
			copy.DenoteBy(symbol.Name, self._instance, copy, symbol)
		)
		self.assertIs(self._items["T"], self._items["T"].DenoteBy(symbol.Name, self._genericPackage, copy, symbol))

	def test_NoActual(self) -> None:
		"""Without an actual, the copy of ``T`` denotes itself."""
		instantiation =     _instantiation("p", "gp", _association("C", self._actual))
		package, constant = self._user("work.p.all")
		with WarningCollector() as collector:
			_design(self._genericPackage, instantiation, package)

		self.assertEqual(1, len(collector.Warnings))
		self.assertIsInstance(collector.Warnings[0], GenericMapWarning)
		self.assertIs(instantiation.Copies[self._items["T"]], constant.Subtype.Reference)

	def test_ResetAnalysis(self) -> None:
		"""The reset removes the imported copies; a new analysis imports the new copies."""
		package, constant = self._user("work.p.all", typeMark="arr")
		design = _design(self._genericPackage, self._instance, package)
		first =  constant.Subtype.Reference

		design.ResetAnalysis()
		self.assertFalse(package._namespace.Lookup("arr").IsVisible)
		self.assertIsNone(constant.Subtype.Reference)

		design.Analyze()
		self.assertIsNot(first, constant.Subtype.Reference)
		self.assertIs(self._instance.Copies[self._items["arr"]], constant.Subtype.Reference)


class Warnings(Testcase):
	"""A generic map aspect, which doesn't fit the generics, is reported; the generic has no actual then."""

	def setUp(self) -> None:
		self._genericPackage = Package("gp", genericItems=[GenericTypeInterfaceItem("T"), _constantGeneric(("N", ))])

	def _assertWarning(self, warnings: list, warningType: type, message: str) -> None:
		"""Exactly one warning of the type with the message."""
		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], warningType)
		self.assertEqual(message, str(warnings[0]))

	def test_UnknownFormal(self) -> None:
		instantiation = _instantiation(
			"p",
			"gp",
			_association("T", _name("integer")),
			_association("N", IntegerLiteral(1)),
			_association("M", IntegerLiteral(2))
		)
		warnings =      _analyze(self._genericPackage, instantiation)

		self._assertWarning(warnings, GenericMapWarning, "Package 'gp' has no generic 'M' for package instantiation 'p'.")
		self.assertIs(instantiation, warnings[0].Instantiation)
		self.assertIsNone(warnings[0].Formal)
		self.assertIs(instantiation.GenericAssociationItems[2], warnings[0].Association)

	def test_AssociatedTwice(self) -> None:
		instantiation = _instantiation(
			"p",
			"gp",
			_association(None, _name("integer")),
			_association("N", IntegerLiteral(1)),
			_association("T", _name("natural"))
		)
		warnings =      _analyze(self._genericPackage, instantiation)

		self._assertWarning(warnings, GenericMapWarning, "Generic 'T' of package instantiation 'p' is associated twice.")
		self.assertIs(self._genericPackage.GenericItems[0], warnings[0].Formal)

	def test_TooManyPositional(self) -> None:
		instantiation = _instantiation(
			"p",
			"gp",
			_association(None, _name("integer")),
			_association(None, IntegerLiteral(1)),
			_association(None, IntegerLiteral(2))
		)
		warnings =      _analyze(self._genericPackage, instantiation)

		self._assertWarning(
			warnings,
			GenericMapWarning,
			"Package instantiation 'p' has more positional associations than package 'gp' has generics."
		)

	def test_NoActual_Type(self) -> None:
		instantiation = _instantiation("p", "gp", _association("N", IntegerLiteral(1)))
		warnings =      _analyze(self._genericPackage, instantiation)

		self._assertWarning(warnings, GenericMapWarning, "Generic 'T' of package instantiation 'p' has no actual.")
		self.assertNotIn("t", instantiation.Actuals)

	def test_NoActual_Open(self) -> None:
		instantiation = _instantiation("p", "gp", _association("T", OpenName()), _association("N", IntegerLiteral(1)))
		warnings =      _analyze(self._genericPackage, instantiation)

		self._assertWarning(warnings, GenericMapWarning, "Generic 'T' of package instantiation 'p' has no actual.")

	def test_NoActual_Constant(self) -> None:
		instantiation = _instantiation("p", "gp", _association("T", _name("integer")))
		warnings =      _analyze(self._genericPackage, instantiation)

		self._assertWarning(
			warnings,
			GenericMapWarning,
			"Generic constant 'N' of package instantiation 'p' has no actual and no default value."
		)
		self.assertNotIn("n", instantiation.Actuals)

	def test_NotAName(self) -> None:
		instantiation = _instantiation(
			"p",
			"gp",
			_association("T", IntegerLiteral(1)),
			_association("N", IntegerLiteral(1))
		)
		warnings =      _analyze(self._genericPackage, instantiation)

		self._assertWarning(
			warnings,
			GenericMapWarning,
			"Actual '1' of generic 'T' of package instantiation 'p' isn't a name."
		)

	def test_UnresolvedType(self) -> None:
		instantiation = _instantiation(
			"p",
			"gp",
			_association("T", _name("missing")),
			_association("N", IntegerLiteral(1))
		)
		warnings =      _analyze(self._genericPackage, instantiation)

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], UnresolvedTypeMarkWarning)
		self.assertNotIn("t", instantiation.Actuals)

	def test_GenericPackage_NotVisible(self) -> None:
		instantiation = _instantiation("p2", "gp2", _association("ip", _name("work.missing")))
		warnings =      _analyze(
			self._genericPackage,
			Package("gp2", genericItems=[_interfacePackage("ip", "gp")]),
			instantiation
		)

		self._assertWarning(
			warnings,
			UnresolvedNameWarning,
			"Actual 'work.missing' of generic package 'ip' of package instantiation 'p2' isn't a visible package."
		)

	def test_GenericPackage_NotAnInstantiation(self) -> None:
		instantiation = _instantiation("p2", "gp2", _association("ip", _name("work.q")))
		warnings =      _analyze(
			self._genericPackage,
			Package("q"),
			Package("gp2", genericItems=[_interfacePackage("ip", "gp")]),
			instantiation
		)

		self._assertWarning(
			warnings,
			GenericMapWarning,
			"Actual 'work.q' of generic package 'ip' of package instantiation 'p2' isn't a package instantiation."
		)

	def test_GenericPackage_OtherPackage(self) -> None:
		other =         _instantiation("p1", "gq", _association("U", _name("integer")))
		instantiation = _instantiation("p2", "gp2", _association("ip", _name("work.p1")))
		warnings =      _analyze(
			self._genericPackage,
			Package("gq", genericItems=[GenericTypeInterfaceItem("U")]),
			other,
			Package("gp2", genericItems=[_interfacePackage("ip", "gp")]),
			instantiation
		)

		self._assertWarning(
			warnings,
			GenericMapWarning,
			"Actual 'work.p1' of generic package 'ip' of package instantiation 'p2' isn't an instance of package 'gp'."
		)

	def test_MemberFormal(self) -> None:
		"""``generic map (T => integer, N.x => 1)``: a member association isn't resolved yet, a non-critical warning."""
		association =   GenericAssociationItem(SelectedName("x", SimpleName("N")), IntegerLiteral(1))
		instantiation = _instantiation("p", "gp", _association("T", _name("integer")), association)
		warnings =      _analyze(self._genericPackage, instantiation)

		self._assertWarning(
			warnings,
			NotImplementedWarning,
			"Formal 'N.x' of package instantiation 'p' names a member of a generic: member associations aren't resolved yet."
		)
		self.assertIs(association, warnings[0].Item)
		self.assertNotIn("n", instantiation.Actuals)

	def test_GenericSubprogram(self) -> None:
		"""A generic subprogram isn't resolved yet: a non-critical warning."""
		genericFunction = GenericFunctionInterfaceItem("f", _subtypeSymbol("boolean"))
		instantiation =   _instantiation("p", "gq")
		warnings =        _analyze(Package("gq", genericItems=[genericFunction]), instantiation)

		self._assertWarning(
			warnings,
			NotImplementedWarning,
			"Actual of generic subprogram 'f' of package instantiation 'p' isn't resolved yet."
		)
		self.assertIs(genericFunction, warnings[0].Item)
