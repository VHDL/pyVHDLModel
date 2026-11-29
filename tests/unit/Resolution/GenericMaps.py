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
Generic maps of package instantiations (IEEE Std 1076-2008, 4.9, 6.5.6.2 and 6.5.7.2): the actuals of the generics.

The analysis associates each generic of the uninstantiated package with its actual; a package instantiation substitutes
the generics referenced by the declarations of the uninstantiated package by their actuals.
"""
from pyTooling.Testing         import Testcase
from pyTooling.Warning         import WarningCollector

from pyVHDLModel.Association   import GenericAssociationItem
from pyVHDLModel.Base          import Mode
from pyVHDLModel.DesignUnit    import LibraryClause, Package
from pyVHDLModel.Exception     import GenericMapWarning, NotImplementedWarning, PackageInstantiationNotLinkedError, \
                                      UnresolvedNameWarning, UnresolvedTypeMarkWarning
from pyVHDLModel.Expression    import IntegerLiteral
from pyVHDLModel.Instantiation import PackageInstantiation
from pyVHDLModel.Interface     import GenericConstantInterfaceItem, GenericFunctionInterfaceItem, \
                                      GenericPackageInterfaceItem, GenericTypeInterfaceItem, \
                                      ParameterConstantInterfaceItem
from pyVHDLModel.Name          import OpenName, SelectedName, SimpleName
from pyVHDLModel.Subprogram    import Function
from pyVHDLModel.Symbol        import LibraryReferenceSymbol, PackageReferenceSymbol, SimpleObjectOrFunctionCallSymbol

from tests.unit                import _subtypeSymbol
from tests.unit.Visibility     import _design, _enumeration, _use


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
	return Function(identifier, _subtypeSymbol(typeMark), parameterItems=[parameter])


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
		design =           _design(Package("gp", [_libraryClause("ieee")], genericItems=[interfacePackage]), instantiation)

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
		"""A declaration of the uninstantiated package denotes itself."""
		_design(self._genericPackage, self._instance)

		self.assertIs(self._function, self._instance.MapToInstance(self._function))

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
		self.assertIs(self._function, instantiation.MapToInstance(self._function))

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
