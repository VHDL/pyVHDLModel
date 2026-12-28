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
Mode views (IEEE Std 1076-2019, 6.5.2): the names of mode views in ports, parameters and composite elements of mode
views, the attribute ``'converse`` (16.2.8) and aliases of mode views (6.6).

The VHDL code of each test is legal for NVC 1.23 (``nvc --std=2019 -a``).
"""
from pyTooling.Testing         import Testcase
from pyTooling.Warning         import UnhandledCriticalWarningError

from pyVHDLModel               import VHDLVersion
from pyVHDLModel.Association   import GenericAssociationItem
from pyVHDLModel.Base          import Mode
from pyVHDLModel.Declaration   import Alias
from pyVHDLModel.DesignUnit    import Architecture, Component, Entity, Package
from pyVHDLModel.Warning       import UnresolvedModeViewWarning, UnresolvedNameWarning, UnresolvedTypeMarkWarning
from pyVHDLModel.Instantiation import PackageInstantiation
from pyVHDLModel.Interface     import ArrayModeViewElement, ConverseModeView, GenericTypeInterfaceItem, \
                                      ModeViewDeclaration, ModeViewMixin, ParameterArrayViewSignalInterfaceItem, \
                                      ParameterRecordViewSignalInterfaceItem, PortArrayViewSignalInterfaceItem, \
                                      PortRecordViewSignalInterfaceItem, \
                                      PortViewSignalInterfaceItem, RecordModeViewElement, SimpleModeViewElement
from pyVHDLModel.Name          import AttributeKind, AttributeName, Name, SelectedName, SimpleName
from pyVHDLModel.Object        import Signal, Variable
from pyVHDLModel.Subprogram    import FunctionDeclaration, ProcedureBody, ProcedureDeclaration, SubprogramSignature
from pyVHDLModel.Symbol        import ModeViewSymbol, PackageReferenceSymbol, PossibleReference, SimpleSubtypeSymbol, \
                                      Symbol
from pyVHDLModel.Type          import ArrayType, RecordType, RecordTypeElement

from tests.unit                import _entitySymbol, _subtypeSymbol
from tests.unit.Resolution     import _resolve
from tests.unit.Visibility     import _design, _use


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _name(name: str) -> Name:
	"""A name: a dotted name is a selected name (``work.p.V``), a trailing ``'converse`` an attribute name."""
	if name.endswith("'converse"):
		return AttributeName("converse", _name(name[:-9]))

	*prefixes, suffix = name.split(".")
	if len(prefixes) == 0:
		return SimpleName(suffix)

	prefix = SimpleName(prefixes[0])
	for identifier in prefixes[1:]:
		prefix = SelectedName(identifier, prefix)

	return SelectedName(suffix, prefix)


def _view(name: str) -> ModeViewSymbol:
	"""A mode view name, e.g. ``V``, ``V'converse`` or ``work.views.V``."""
	return ModeViewSymbol(_name(name))


def _alias(identifier: str, name: str) -> Alias:
	"""An alias of a mode view or of its converse, e.g. ``alias A is V'converse;``."""
	return Alias(identifier, Symbol(_name(name), PossibleReference.View))


def _record(identifier: str, *elements: tuple[str, str]) -> RecordType:
	"""A record type of (element, type mark) pairs."""
	return RecordType(
		identifier,
		[RecordTypeElement((element, ), _subtypeSymbol(typeMark)) for element, typeMark in elements]
	)


def _port(name: str, subtype: str | None = None) -> PortRecordViewSignalInterfaceItem:
	"""A port ``p : view <name> [of <subtype>]``."""
	subtypeIndication = None if subtype is None else _subtypeSymbol(subtype)
	return PortRecordViewSignalInterfaceItem(("p", ), _view(name), subtypeIndication)


def _arrayPort(name: str, subtype: str) -> PortArrayViewSignalInterfaceItem:
	"""A port ``p : view (<name>) of <subtype>``."""
	return PortArrayViewSignalInterfaceItem(("p", ), _view(name), _subtypeSymbol(subtype))


def _views() -> tuple[Package, dict]:
	"""
	A package of a record type ``R``, an array type ``RV`` of ``R``, a mode view ``V`` of ``R`` and aliases.

	.. code-block:: VHDL

	   package views is
	     type R is record
	       a, b : bit;
	     end record;
	     type RV is array (natural range <>) of R;
	     view V of R is
	       a : out;
	       b : in;
	     end view;
	     alias C is V;            -- alias of the mode view
	     alias A is V'converse;   -- alias of the converse
	     alias B is A;            -- alias of an alias of the converse
	     alias D is A'converse;   -- converse of an alias of the converse
	     type L is record
	       x : R;
	       y : RV(1 downto 0);
	     end record;
	     view LV of L is
	       x : view C;
	       y : view (B);
	     end view;
	   end package;
	"""
	items = {
		"R":  _record("R", ("a", "bit"), ("b", "bit")),
		"RV": ArrayType("RV", [_subtypeSymbol("natural")], _subtypeSymbol("R")),
		"V":  ModeViewDeclaration("V", _subtypeSymbol("R"), [
			SimpleModeViewElement(("a", ), Mode.Out),
			SimpleModeViewElement(("b", ), Mode.In)
		]),
		"C":  _alias("C", "V"),
		"A":  _alias("A", "V'converse"),
		"B":  _alias("B", "A"),
		"D":  _alias("D", "A'converse"),
		"L":  _record("L", ("x", "R"), ("y", "RV")),
		"LV": ModeViewDeclaration("LV", _subtypeSymbol("L"), [
			RecordModeViewElement(("x", ), _view("C")),
			ArrayModeViewElement(("y", ), _view("B"))
		])
	}
	return Package("views", declaredItems=list(items.values())), items


def _analyze(*designUnits) -> list:
	"""Analyze VHDL-2019 design units in library ``lib`` and the package ``views``; return the collected warnings."""
	design = _design(*designUnits, analyze=False, vhdlVersion=VHDLVersion.VHDL2019)
	return _resolve(design)


class ModeViewTestcase(Testcase):
	"""A testcase checking converses of mode views."""

	def assertConverse(self, declaration: ModeViewDeclaration, depth: int, modeView: ModeViewMixin) -> None:
		"""Assert that the mode view is a converse at the depth below the mode view declaration."""
		self.assertIsInstance(modeView, ConverseModeView)
		self.assertIs(declaration, modeView.Declaration)
		self.assertEqual(depth, modeView.Depth)


class Ports(ModeViewTestcase):
	"""The mode view name of a port resolves to the mode view or a converse of it; aliases are followed."""

	def setUp(self) -> None:
		self._package, self._items = _views()

	def _resolvePort(self, port: PortViewSignalInterfaceItem) -> ModeViewSymbol:
		"""Analyze ``entity e is port (<port>); end entity;`` using ``work.views.all``; return the mode view name."""
		entity = Entity("e", [_use("work.views.all")], portItems=[port])
		self.assertListEqual([], _analyze(self._package, entity))
		return port.ModeViewIndication

	def test_ModeView(self) -> None:
		"""``p : view V``"""
		symbol = self._resolvePort(_port("V"))

		self.assertIs(self._items["V"], symbol.ModeView)
		self.assertIs(self._items["V"], symbol.Reference)

	def test_Converse(self) -> None:
		"""``p : view V'converse``: the attribute name denotes the converse of the mode view."""
		symbol = self._resolvePort(_port("V'converse"))

		self.assertConverse(self._items["V"], 1, symbol.ModeView)
		self.assertIs(self._items["V"], symbol.ModeView.Parent)
		self.assertEqual(self._items["V"].Converse(), symbol.ModeView)
		self.assertNotEqual(self._items["V"], symbol.ModeView)
		self.assertIs(AttributeKind.ModeView, symbol.Name.Kind)
		self.assertListEqual([Mode.In, Mode.Out], [element.Mode for element in symbol.ModeView.Elements])

	def test_AliasOfModeView(self) -> None:
		"""``p : view C`` with ``alias C is V;``"""
		symbol = self._resolvePort(_port("C"))

		self.assertIs(self._items["V"], symbol.ModeView)

	def test_AliasOfConverse(self) -> None:
		"""``p : view A`` with ``alias A is V'converse;``"""
		symbol = self._resolvePort(_port("A"))

		self.assertIs(self._items["A"].Name.Reference, symbol.ModeView)
		self.assertConverse(self._items["V"], 1, symbol.ModeView)

	def test_AliasOfAlias(self) -> None:
		"""``p : view B`` with ``alias B is A;``"""
		symbol = self._resolvePort(_port("B"))

		self.assertIs(self._items["A"].Name.Reference, symbol.ModeView)
		self.assertConverse(self._items["V"], 1, symbol.ModeView)

	def test_ConverseOfAliasOfConverse(self) -> None:
		"""``p : view A'converse`` with ``alias A is V'converse;``: a converse two levels below ``V``, equal to ``V``."""
		symbol = self._resolvePort(_port("A'converse"))

		self.assertConverse(self._items["V"], 2, symbol.ModeView)
		self.assertIs(self._items["A"].Name.Reference, symbol.ModeView.Parent)
		self.assertEqual(self._items["V"], symbol.ModeView)
		self.assertListEqual([Mode.Out, Mode.In], [element.Mode for element in symbol.ModeView.Elements])

	def test_ConverseOfConverse(self) -> None:
		"""``p : view V'converse'converse``: a converse two levels below ``V``, equal to ``V``."""
		symbol = self._resolvePort(_port("V'converse'converse"))

		self.assertConverse(self._items["V"], 2, symbol.ModeView)
		self.assertEqual(self._items["V"], symbol.ModeView)
		self.assertIs(AttributeKind.ModeView, symbol.Name.Kind)
		self.assertIs(AttributeKind.ModeView, symbol.Name.Prefix.Kind)

	def test_ConverseOfConverseOfConverse(self) -> None:
		"""``p : view V'converse'converse'converse``: equal to ``V'converse``."""
		symbol = self._resolvePort(_port("V'converse'converse'converse"))

		self.assertConverse(self._items["V"], 3, symbol.ModeView)
		self.assertEqual(self._items["V"].Converse(), symbol.ModeView)

	def test_AliasOfConverseOfConverse(self) -> None:
		"""``p : view X`` with ``alias X is V'converse'converse;``"""
		alias = _alias("X", "V'converse'converse")
		self._package.AddDeclaredItem(alias)
		symbol = self._resolvePort(_port("X"))

		self.assertIs(alias.Name.Reference, symbol.ModeView)
		self.assertConverse(self._items["V"], 2, symbol.ModeView)
		self.assertIs(AttributeKind.ModeView, alias.Name.Name.Kind)
		self.assertIs(AttributeKind.ModeView, alias.Name.Name.Prefix.Kind)

	def test_AliasOfConverseOfAliasOfConverse(self) -> None:
		"""``p : view D`` with ``alias D is A'converse;``: the converse, which the alias references."""
		symbol = self._resolvePort(_port("D"))

		self.assertIs(self._items["D"].Name.Reference, symbol.ModeView)
		self.assertConverse(self._items["V"], 2, symbol.ModeView)
		self.assertEqual(self._items["V"], symbol.ModeView)

	def test_ExpandedName(self) -> None:
		"""``p : view work.views.V'converse`` without a use clause."""
		port =   _port("work.views.V'converse")
		entity = Entity("e", portItems=[port])
		self.assertListEqual([], _analyze(self._package, entity))

		self.assertConverse(self._items["V"], 1, port.ModeViewIndication.ModeView)

	def test_SubtypeIndication(self) -> None:
		"""``p : view V of R``: the subtype indication is a type mark."""
		port = _port("V", "R")
		self._resolvePort(port)

		self.assertIs(self._items["R"], port.Subtype.Reference)

	def test_ArrayModeView(self) -> None:
		"""``p : view (V) of RV``"""
		port =   _arrayPort("V", "RV")
		symbol = self._resolvePort(port)

		self.assertIs(self._items["V"], symbol.ModeView)
		self.assertIs(self._items["RV"], port.Subtype.Reference)

	def test_Component(self) -> None:
		"""``component c is port (p : view (A) of RV); end component;`` in an architecture."""
		port =         _arrayPort("A", "RV")
		component =    Component("c", portItems=[port])
		architecture = Architecture("rtl", _entitySymbol("e"), [_use("work.views.all")], [component])
		self.assertListEqual([], _analyze(self._package, Entity("e"), Entity("c"), architecture))

		self.assertConverse(self._items["V"], 1, port.ModeViewIndication.ModeView)
		self.assertIs(self._items["RV"], port.Subtype.Reference)


class Parameters(ModeViewTestcase):
	"""The mode view name of a signal parameter resolves like the one of a port."""

	def test_Procedure(self) -> None:
		"""``procedure pr(signal s : view (A) of RV);`` in an architecture."""
		package, items = _views()
		parameter =    ParameterArrayViewSignalInterfaceItem(("s", ), _view("A"), _subtypeSymbol("RV"))
		procedure =    ProcedureDeclaration("pr", parameterItems=[parameter])
		architecture = Architecture("rtl", _entitySymbol("e"), [_use("work.views.all")], [procedure])
		self.assertListEqual([], _analyze(package, Entity("e"), architecture))

		self.assertConverse(items["V"], 1, parameter.ModeViewIndication.ModeView)
		self.assertIs(items["RV"], parameter.Subtype.Reference)


class ModeViewDeclarations(ModeViewTestcase):
	"""The mode view names of composite elements and the names of aliases of mode views."""

	def setUp(self) -> None:
		self._package, self._items = _views()
		self.assertListEqual([], _analyze(self._package))

	def test_Subtype(self) -> None:
		self.assertIs(self._items["L"], self._items["LV"].Subtype.Reference)

	def test_CompositeElements(self) -> None:
		"""``x : view C;`` and ``y : view (B);``"""
		x, y = self._items["LV"].Elements

		self.assertIs(self._items["V"], x.ModeViewName.ModeView)
		self.assertIs(self._items["A"].Name.Reference, y.ModeViewName.ModeView)

	def test_CompositeElements_Converse(self) -> None:
		"""The elements of ``LV'converse`` reference a converse of the elements' mode views."""
		converse = self._items["LV"].Converse()
		x, y =     converse.Elements

		self.assertIs(converse, x.Parent)
		self.assertConverse(self._items["V"], 1, x.ModeViewName.ModeView)
		self.assertIs(self._items["V"], x.ModeViewName.ModeView.Parent)
		self.assertConverse(self._items["V"], 2, y.ModeViewName.ModeView)
		self.assertIs(self._items["A"].Name.Reference, y.ModeViewName.ModeView.Parent)
		self.assertEqual(self._items["V"], y.ModeViewName.ModeView)

	def test_CompositeElements_ConverseOfConverse(self) -> None:
		"""The elements of ``LV'converse'converse`` reference mode views equal to the ones of ``LV``."""
		converse = self._items["LV"].Converse().Converse()
		x, y =     converse.Elements

		self.assertEqual(self._items["LV"], converse)
		self.assertConverse(self._items["V"], 2, x.ModeViewName.ModeView)
		self.assertEqual(self._items["V"], x.ModeViewName.ModeView)
		self.assertConverse(self._items["V"], 3, y.ModeViewName.ModeView)
		self.assertEqual(self._items["A"].Name.Reference, y.ModeViewName.ModeView)

	def test_Aliases(self) -> None:
		"""An alias' name references what it denotes: the mode view, its converse, or an alias of a mode view."""
		items = self._items

		self.assertIs(PossibleReference.View, items["A"].Name.PossibleReferences)
		self.assertIs(items["V"], items["C"].Name.Reference)
		self.assertConverse(items["V"], 1, items["A"].Name.Reference)
		self.assertIs(items["V"], items["A"].Name.Reference.Parent)
		self.assertIs(AttributeKind.ModeView, items["A"].Name.Name.Kind)
		self.assertIs(items["A"], items["B"].Name.Reference)
		self.assertConverse(items["V"], 2, items["D"].Name.Reference)
		self.assertIs(items["A"].Name.Reference, items["D"].Name.Reference.Parent)
		self.assertEqual(items["V"], items["D"].Name.Reference)
		self.assertFalse(items["A"].IsOverloadable)


class Diagnostics(Testcase):
	"""A mode view name, which doesn't denote a mode view, is an :exc:`UnresolvedModeViewWarning`."""

	def setUp(self) -> None:
		self._package, self._items = _views()

	def _warnings(self, port: PortViewSignalInterfaceItem) -> list:
		"""Analyze an entity with the port, using ``work.views.all``; return the collected warnings."""
		entity = Entity("e", [_use("work.views.all")], portItems=[port])
		return _analyze(self._package, entity)

	def test_NotFound(self) -> None:
		port =     _port("W")
		warnings = self._warnings(port)

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], UnresolvedModeViewWarning)
		self.assertEqual("Mode view 'W' not found in: e.", str(warnings[0]))
		self.assertIs(port, warnings[0].Place)
		self.assertIs(port.ModeViewIndication, warnings[0].Symbol)
		self.assertIsNone(port.ModeViewIndication.ModeView)

	def test_NotAModeView(self) -> None:
		"""``p : view R``: a record type isn't a mode view."""
		warnings = self._warnings(_port("R"))

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], UnresolvedModeViewWarning)
		self.assertEqual("Mode view 'R' doesn't denote a mode view (found: RecordType).", str(warnings[0]))

	def test_OtherAttribute(self) -> None:
		"""``p : view V'base``: only ``'converse`` denotes a mode view."""
		port =     PortRecordViewSignalInterfaceItem(("p", ), ModeViewSymbol(AttributeName("base", SimpleName("V"))))
		warnings = self._warnings(port)

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], UnresolvedModeViewWarning)
		self.assertEqual("Mode view 'V'base' isn't a mode view name or its attribute 'converse.", str(warnings[0]))

	def test_OtherAttribute_Converse(self) -> None:
		"""``p : view V'base'converse``: the prefix of ``'converse`` is another attribute name."""
		name =     AttributeName("converse", AttributeName("base", SimpleName("V")))
		warnings = self._warnings(PortRecordViewSignalInterfaceItem(("p", ), ModeViewSymbol(name)))

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Mode view 'V'base'converse' isn't a mode view name or its attribute 'converse.", str(warnings[0])
		)

	def test_AliasOfConverse_NotAModeView(self) -> None:
		"""``alias X is R'converse;``: the prefix of ``'converse`` isn't a mode view."""
		alias = _alias("X", "R'converse")
		self._package.AddDeclaredItem(alias)
		warnings = self._warnings(_port("X"))

		self.assertEqual(2, len(warnings))
		self.assertIsInstance(warnings[0], UnresolvedNameWarning)
		self.assertEqual(
			"Prefix 'R' of name 'R'converse' of alias 'X' doesn't denote a mode view (found: RecordType).",
			str(warnings[0])
		)
		self.assertIsNone(alias.Name.Reference)
		self.assertIsInstance(warnings[1], UnresolvedModeViewWarning)
		self.assertEqual("Name of alias 'X' of mode view 'X' isn't resolved.", str(warnings[1]))

	def test_TypeMark_PrefixWithUnresolvedModeView(self) -> None:
		"""``signal s : p'subtype;`` of a port ``p : view W``: without the mode view, the port has no known subtype."""
		port =         _port("W")
		signal =       Signal(("s", ), SimpleSubtypeSymbol(AttributeName("subtype", SimpleName("p"))))
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[signal])
		entity =       Entity("e", [_use("work.views.all")], portItems=[port])
		warnings =     _analyze(self._package, entity, architecture)

		self.assertEqual(2, len(warnings))
		self.assertIsInstance(warnings[0], UnresolvedModeViewWarning)
		self.assertIsInstance(warnings[1], UnresolvedTypeMarkWarning)
		self.assertEqual(
			"Prefix 'p' of type mark 'p'subtype' is declared with mode view 'W', which isn't resolved.",
			str(warnings[1])
		)
		self.assertIsNone(signal.Subtype.Reference)

	def test_TypeMark_PrefixWithSubtypeIndication(self) -> None:
		"""``signal s : p'subtype;`` of a port ``p : view V of R``: the subtype indication is the port's subtype."""
		port =         _port("V", "R")
		signal =       Signal(("s", ), SimpleSubtypeSymbol(AttributeName("subtype", SimpleName("p"))))
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[signal])
		entity =       Entity("e", [_use("work.views.all")], portItems=[port])

		self.assertListEqual([], _analyze(self._package, entity, architecture))
		self.assertIs(self._items["R"], signal.Subtype.Reference)
		self.assertIs(AttributeKind.Subtype, signal.Subtype.Name.Kind)

	def test_TypeMark_PrefixWithArrayModeView(self) -> None:
		"""``signal s : p'element;`` of a port ``p : view (V) of RV``: the element subtype of the port's subtype."""
		port =         _arrayPort("V", "RV")
		signal =       Signal(("s", ), SimpleSubtypeSymbol(AttributeName("element", SimpleName("p"))))
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[signal])
		entity =       Entity("e", [_use("work.views.all")], portItems=[port])

		self.assertListEqual([], _analyze(self._package, entity, architecture))
		self.assertIs(self._items["R"], signal.Subtype.Reference)

	def test_WithoutCollector(self) -> None:
		"""An unresolved mode view name is a critical warning: the analysis isn't silently incomplete."""
		entity = Entity("e", [_use("work.views.all")], portItems=[_port("W")])
		design = _design(self._package, entity, analyze=False, vhdlVersion=VHDLVersion.VHDL2019)

		with self.assertRaises(UnhandledCriticalWarningError):
			design.Analyze()


class Subtypes(ModeViewTestcase):
	"""
	Without a subtype indication after ``of``, an interface signal has the subtype of its mode view (IEEE Std 1076-2019,
	6.5.2).
	"""

	def setUp(self) -> None:
		self._package, self._items = _views()

	def _signal(self, typeMark: Name) -> Signal:
		"""A signal ``s : <type mark>``."""
		return Signal(("s", ), SimpleSubtypeSymbol(typeMark))

	def test_Port(self) -> None:
		"""``signal s : p'subtype;`` of a port with a mode view, a converse, or an alias of one."""
		for name in ("V", "V'converse", "C", "A"):
			with self.subTest(name=name):
				package, items = _views()
				port =         _port(name)
				signal =       self._signal(AttributeName("subtype", SimpleName("p")))
				architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[signal])
				entity =       Entity("e", [_use("work.views.all")], portItems=[port])

				self.assertListEqual([], _analyze(package, entity, architecture))
				self.assertIs(items["R"], signal.Subtype.Reference)
				self.assertIs(AttributeKind.Subtype, signal.Subtype.Name.Kind)
				self.assertIsNone(port.Subtype)
				self.assertIs(items["V"].Subtype, port.EffectiveSubtype)
				self.assertIs(items["V"].Subtype, port.SingleDeclarations[0].EffectiveSubtype)

	def test_Port_Element(self) -> None:
		"""``signal s : p.y'element;`` of a port ``p : view LV``: element ``y`` of record ``L`` is an array of ``R``."""
		signal =       self._signal(AttributeName("element", SelectedName("y", SimpleName("p"))))
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[signal])
		entity =       Entity("e", [_use("work.views.all")], portItems=[_port("LV")])

		self.assertListEqual([], _analyze(self._package, entity, architecture))
		self.assertIs(self._items["R"], signal.Subtype.Reference)

	def test_Parameter(self) -> None:
		"""``variable v : s'subtype;`` in the body of a procedure with a parameter ``signal s : view V``."""
		parameter =    ParameterRecordViewSignalInterfaceItem(("s", ), _view("V"))
		variable =     Variable(("v", ), SimpleSubtypeSymbol(AttributeName("subtype", SimpleName("s"))))
		procedure =    ProcedureBody("q", parameterItems=[parameter], declaredItems=[variable])
		architecture = Architecture("rtl", _entitySymbol("e"), [_use("work.views.all")], declaredItems=[procedure])

		self.assertListEqual([], _analyze(self._package, Entity("e"), architecture))
		self.assertIs(self._items["R"], variable.Subtype.Reference)

	def test_EffectiveSubtype(self) -> None:
		"""The subtype indication, if there is one; the subtype of a mode view is unknown before the analysis."""
		portWithSubtype =    _port("V", "R")
		portWithoutSubtype = _port("V")
		signal =             Signal(("s", ), _subtypeSymbol("R"))
		element =            RecordTypeElement(("e", ), _subtypeSymbol("R"))
		alias =              Alias("a", Symbol(SimpleName("s"), PossibleReference.Signal), _subtypeSymbol("R"))

		self.assertIs(portWithSubtype.Subtype, portWithSubtype.EffectiveSubtype)
		self.assertIs(signal.Subtype, signal.EffectiveSubtype)
		self.assertIs(element.Subtype, element.EffectiveSubtype)
		self.assertIs(alias.Subtype, alias.EffectiveSubtype)
		self.assertIsNone(portWithoutSubtype.EffectiveSubtype)
		self.assertIsNone(Alias("b", Symbol(SimpleName("s"), PossibleReference.Signal)).EffectiveSubtype)

	def test_Signature(self) -> None:
		"""The type mark of a parameter without a subtype indication is the one of the mode view."""
		parameters = [
			ParameterRecordViewSignalInterfaceItem(("s", "t"), _view("V")),
			ParameterRecordViewSignalInterfaceItem(("u", ), _view("V"), _subtypeSymbol("R"))
		]
		procedure = ProcedureDeclaration("q", parameterItems=parameters)
		package =   Package("p", [_use("work.views.all")], declaredItems=[procedure])

		self.assertEqual("[?, ?, R]", str(procedure.Signature))
		self.assertListEqual([], _analyze(self._package, package))
		self.assertEqual("[R, R, R]", str(procedure.Signature))
		self.assertIs(self._items["V"].Subtype, procedure.Signature.ParameterTypes[0])

	def test_Signature_Alias(self) -> None:
		"""``alias a is q [R];`` selects the overload with a parameter ``signal s : view V``."""
		withView =  ProcedureDeclaration("q", parameterItems=[ParameterRecordViewSignalInterfaceItem(("s", ), _view("V"))])
		withArray = ProcedureDeclaration("q", parameterItems=[
			ParameterArrayViewSignalInterfaceItem(("s", ), _view("V"), _subtypeSymbol("RV"))
		])
		alias =     Alias(
			"a",
			Symbol(SimpleName("q"), PossibleReference.SubProgram),
			signature=SubprogramSignature([_subtypeSymbol("R")])
		)
		package =   Package("p", [_use("work.views.all")], declaredItems=[withView, withArray, alias])

		self.assertListEqual([], _analyze(self._package, package))
		self.assertIs(withView, alias.Name.Reference)

	def test_Signature_UnresolvedModeView(self) -> None:
		"""A signature with an unknown type mark has no type profile: it equals no other type profile."""
		procedure = ProcedureDeclaration("q", parameterItems=[
			ParameterRecordViewSignalInterfaceItem(("s", ), _view("W"))
		])
		function =  FunctionDeclaration("f", _subtypeSymbol("R"), parameterItems=[
			ParameterRecordViewSignalInterfaceItem(("s", ), _view("W"))
		])
		package =  Package("p", [_use("work.views.all")], declaredItems=[procedure, function])
		warnings = _analyze(self._package, package)

		self.assertListEqual(
			[UnresolvedModeViewWarning, UnresolvedModeViewWarning],
			[warning.__class__ for warning in warnings]
		)
		self.assertEqual("[?]", str(procedure.Signature))
		self.assertEqual("[? return R]", str(function.Signature))
		self.assertTupleEqual((None, ), procedure.Signature.ParameterTypes)
		self.assertTupleEqual((None, ), procedure.Signature.Copy().ParameterTypes)
		self.assertFalse(procedure.Signature.HasSameTypeProfile(procedure.Signature))
		self.assertFalse(function.IsResolutionFunctionOf(self._items["R"]))

	def test_Signature_Kept(self) -> None:
		"""A signature is kept, unless a type mark is the one of a mode view: it changes with the analysis."""
		kept =    ProcedureDeclaration("q", parameterItems=[
			ParameterRecordViewSignalInterfaceItem(("s", ), _view("V"), _subtypeSymbol("R"))
		])
		notKept = ProcedureDeclaration("q", parameterItems=[ParameterRecordViewSignalInterfaceItem(("s", ), _view("V"))])

		self.assertIs(kept.Signature, kept.Signature)
		self.assertIsNot(notKept.Signature, notKept.Signature)
		self.assertEqual(notKept.Signature, notKept.Signature)


class Reanalysis(ModeViewTestcase):
	"""Resetting an analysis clears what the resolution of mode view names derived."""

	def test_ResetAnalysis(self) -> None:
		package, items = _views()
		port =   _arrayPort("A'converse", "RV")
		entity = Entity("e", [_use("work.views.all")], portItems=[port])
		design = _design(package, entity, analyze=False, vhdlVersion=VHDLVersion.VHDL2019)
		self.assertListEqual([], _resolve(design))

		design.ResetAnalysis()

		for symbol in (
			port.ModeViewIndication,
			items["LV"].Elements[1].ModeViewName,
			items["LV"].Converse().Elements[1].ModeViewName
		):
			self.assertIsNone(symbol.ModeView)

		self.assertIsNone(port.ModeViewIndication.Name.Kind)
		self.assertIsNone(port.Subtype.Reference)
		self.assertIsNone(items["A"].Name.Reference)
		self.assertIsNone(items["A"].Name.Name.Kind)

	def test_ResolveAgain(self) -> None:
		package, items = _views()
		port =           _port("B")
		design =         _design(
			package,
			Entity("e", [_use("work.views.all")], portItems=[port]),
			analyze=False,
			vhdlVersion=VHDLVersion.VHDL2019
		)
		self.assertListEqual([], _resolve(design))
		first = port.ModeViewIndication.ModeView

		self.assertListEqual([], _resolve(design))
		self.assertConverse(items["V"], 1, port.ModeViewIndication.ModeView)
		self.assertIs(items["A"].Name.Reference, port.ModeViewIndication.ModeView)
		self.assertIsNot(first, port.ModeViewIndication.ModeView)
		self.assertEqual(first, port.ModeViewIndication.ModeView)


class GenericPackages(ModeViewTestcase):
	"""Mode views in a generic package (corpus ``PoC/CSE.vhdl``): the copies in a package instantiation."""

	def setUp(self) -> None:
		"""
		.. code-block:: VHDL

		   package gp is
		     generic (type T);
		     type CSE_Interface is record
		       Command : T;
		       Status  : T;
		     end record;
		     view CSE_OutView of CSE_Interface is
		       Command : out;
		       Status  : in;
		     end view;
		     alias CSE_InView is CSE_OutView'converse;
		     type Pair is record
		       Left, Right : CSE_Interface;
		     end record;
		     view Pair_View of Pair is
		       Left  : view CSE_OutView;
		       Right : view CSE_InView;
		     end view;
		   end package;

		   package p is new work.gp generic map (T => bit);
		"""
		self._items = items = {
			"T":         GenericTypeInterfaceItem("T"),
			"Interface": _record("CSE_Interface", ("Command", "T"), ("Status", "T")),
			"OutView":   ModeViewDeclaration("CSE_OutView", _subtypeSymbol("CSE_Interface"), [
				SimpleModeViewElement(("Command", ), Mode.Out),
				SimpleModeViewElement(("Status", ), Mode.In)
			]),
			"InView":    _alias("CSE_InView", "CSE_OutView'converse"),
			"Pair":      _record("Pair", ("Left", "CSE_Interface"), ("Right", "CSE_Interface")),
			"PairView":  ModeViewDeclaration("Pair_View", _subtypeSymbol("Pair"), [
				RecordModeViewElement(("Left", ), _view("CSE_OutView")),
				RecordModeViewElement(("Right", ), _view("CSE_InView"))
			])
		}
		self._genericPackage = Package(
			"gp",
			genericItems=[items["T"]],
			declaredItems=[item for key, item in items.items() if key != "T"]
		)
		self._instance = PackageInstantiation(
			"p",
			PackageReferenceSymbol(SelectedName("gp", SimpleName("work"))),
			genericAssociationItems=[GenericAssociationItem(SimpleName("T"), _subtypeSymbol("bit"))]
		)

	def test_Copies(self) -> None:
		"""The mode view names of the copies reference the copies in the package instantiation."""
		self.assertListEqual([], _analyze(self._genericPackage, self._instance))

		copies = self._instance.Copies
		items =  self._items
		self.assertIs(copies[items["Interface"]], copies[items["OutView"]].Subtype.Reference)
		outView = copies[items["OutView"]]
		self.assertConverse(outView, 1, copies[items["InView"]].Name.Reference)
		self.assertNotEqual(items["OutView"].Converse(), copies[items["InView"]].Name.Reference)
		left, right = copies[items["PairView"]].Elements
		self.assertIs(outView, left.ModeViewName.ModeView)
		self.assertConverse(outView, 1, right.ModeViewName.ModeView)
		left, right = copies[items["PairView"]].Converse().Elements
		self.assertConverse(outView, 1, left.ModeViewName.ModeView)
		self.assertConverse(outView, 2, right.ModeViewName.ModeView)
		self.assertEqual(outView, right.ModeViewName.ModeView)

	def test_MapToInstance(self) -> None:
		"""A converse maps to a new converse at the same depth below the copy of its mode view declaration."""
		self.assertListEqual([], _analyze(self._genericPackage, self._instance))

		outView = self._instance.Copies[self._items["OutView"]]
		for depth in (1, 2, 3):
			with self.subTest(depth=depth):
				converse = self._items["OutView"]
				for _ in range(depth):
					converse = converse.Converse()

				self.assertConverse(outView, depth, self._instance.MapToInstance(converse))

	def test_Port(self) -> None:
		"""``use work.p.all; entity e is port (x : view CSE_InView); end entity;``"""
		port =   PortRecordViewSignalInterfaceItem(("x", ), _view("CSE_InView"))
		entity = Entity("e", [_use("work.p.all")], portItems=[port])
		self.assertListEqual([], _analyze(self._genericPackage, self._instance, entity))

		self.assertConverse(self._instance.Copies[self._items["OutView"]], 1, port.ModeViewIndication.ModeView)


class Corpus(ModeViewTestcase):
	"""The mode views of the corpus ``IO/Common.vhdl`` (VHDL/Interfaces), with ``bit`` for ``std_logic``."""

	def test_Common(self) -> None:
		"""
		.. code-block:: VHDL

		   package Common is
		     type Differatial_Interface is record
		       P : bit;
		       N : bit;
		     end record;
		     view Differatial_OutView of Differatial_Interface is
		       P : out;
		       N : out;
		     end view;
		     alias Differatial_InView is Differatial_OutView'converse;
		     alias LVDS_OutView is Differatial_OutView;
		     alias LVDS_InView  is Differatial_InView;
		     type DifferentialLane_Interface is record
		       TX : Differatial_Interface;
		       RX : Differatial_Interface;
		     end record;
		     view DifferentialLane_TransmitterView of DifferentialLane_Interface is
		       TX : view Differatial_OutView;
		       RX : view Differatial_InView;
		     end view;
		   end package;

		   use work.Common.all;
		   entity Transceiver is
		     port (
		       Lane : view DifferentialLane_TransmitterView;
		       TX   : view LVDS_OutView;
		       RX   : view LVDS_InView
		     );
		   end entity;
		"""
		outView =  ModeViewDeclaration("Differatial_OutView", _subtypeSymbol("Differatial_Interface"), [
			SimpleModeViewElement(("P", "N"), Mode.Out)
		])
		laneView = ModeViewDeclaration("DifferentialLane_TransmitterView", _subtypeSymbol("DifferentialLane_Interface"), [
			RecordModeViewElement(("TX", ), _view("Differatial_OutView")),
			RecordModeViewElement(("RX", ), _view("Differatial_InView"))
		])
		common =   Package("Common", declaredItems=[
			_record("Differatial_Interface", ("P", "bit"), ("N", "bit")),
			outView,
			_alias("Differatial_InView", "Differatial_OutView'converse"),
			_alias("LVDS_OutView", "Differatial_OutView"),
			_alias("LVDS_InView", "Differatial_InView"),
			_record("DifferentialLane_Interface", ("TX", "Differatial_Interface"), ("RX", "Differatial_Interface")),
			laneView
		])
		lane =   PortRecordViewSignalInterfaceItem(("Lane", ), _view("DifferentialLane_TransmitterView"))
		tx =     PortRecordViewSignalInterfaceItem(("TX", ), _view("LVDS_OutView"))
		rx =     PortRecordViewSignalInterfaceItem(("RX", ), _view("LVDS_InView"))
		entity = Entity("Transceiver", [_use("work.Common.all")], portItems=[lane, tx, rx])
		self.assertListEqual([], _analyze(common, entity))

		self.assertIs(laneView, lane.ModeViewIndication.ModeView)
		self.assertIs(outView, tx.ModeViewIndication.ModeView)
		self.assertConverse(outView, 1, rx.ModeViewIndication.ModeView)
		self.assertIs(Mode.In, rx.ModeViewIndication.ModeView.Elements[0].Mode)
		self.assertConverse(outView, 1, laneView.Elements[1].ModeViewName.ModeView)
		txElement, rxElement = laneView.Converse().Elements
		self.assertConverse(outView, 1, txElement.ModeViewName.ModeView)
		self.assertConverse(outView, 2, rxElement.ModeViewName.ModeView)
		self.assertEqual(outView, rxElement.ModeViewName.ModeView)
