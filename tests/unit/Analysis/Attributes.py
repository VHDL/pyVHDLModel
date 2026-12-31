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
"""Tests for the index of attribute specifications: which named entity has which attribute, and with which value."""
from pathlib                         import Path

from pyTooling.Testing               import Testcase

from pyVHDLModel                     import Design, Document
from pyVHDLModel.Analysis.Attributes import AttributeIndex, AttributeValue
from pyVHDLModel.Base                import Mode
from pyVHDLModel.Concurrent          import ProcessStatement
from pyVHDLModel.Declaration         import AllEntityNameList, Attribute, AttributeSpecification, EntityClass, \
                                            OthersEntityNameList
from pyVHDLModel.DesignUnit          import Architecture, Entity, Package, PackageBody
from pyVHDLModel.Expression          import EnumerationLiteral, IntegerLiteral, StringLiteral
from pyVHDLModel.Interface           import PortSimpleSignalInterfaceItem
from pyVHDLModel.Name                import SimpleName
from pyVHDLModel.Object              import Constant, SharedVariable, Signal
from pyVHDLModel.Symbol              import PackageSymbol, SimpleObjectOrFunctionCallSymbol
from pyVHDLModel.Type                import EnumeratedType

from tests.unit                      import _entitySymbol, _signal, _subtypeSymbol, _variable


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _specification(
	attribute:   str,
	targets,
	value,
	entityClass: EntityClass = EntityClass.Signal
) -> AttributeSpecification:
	"""``attribute <attribute> of <targets> : <entityClass> is <value>;``; a tuple of names, or a marker."""
	if isinstance(targets, tuple):
		targets = [SimpleName(target) for target in targets]

	return AttributeSpecification(targets, SimpleName(attribute), entityClass, value)


def _true() -> SimpleObjectOrFunctionCallSymbol:
	"""The value ``true``."""
	return SimpleObjectOrFunctionCallSymbol(SimpleName("true"))


def _port(identifier: str) -> PortSimpleSignalInterfaceItem:
	"""``<identifier> : out bit``"""
	return PortSimpleSignalInterfaceItem((identifier, ), Mode.Out, _subtypeSymbol("bit"))


def _document(*designUnits) -> Document:
	"""A document, which isn't part of a design, with the given design units."""
	document = Document(Path("document.vhdl"))
	for designUnit in designUnits:
		document.AddDesignUnit(designUnit)

	return document


class Index(Testcase):
	"""
	The attributes of an entity and its architecture.

	.. code-block:: VHDL

	   entity e is
	     port (busy : out bit; phase : out bit);
	     attribute fsm_state of phase : signal is true;
	   end entity;

	   architecture rtl of e is
	     signal state, count, mode : bit;
	     attribute keep : string;
	     attribute keep of State, count : signal is "yes";
	     attribute keep of others : signal is "no";
	     attribute fsm_state of all : signal is true;
	   begin
	     proc: process is
	       variable count : bit;
	     begin
	     end process;
	   end architecture;
	"""

	_document:     Document
	_entity:       Entity
	_architecture: Architecture
	_process:      ProcessStatement
	_index:        AttributeIndex

	def setUp(self) -> None:
		self._entity = Entity("e", portItems=[_port("busy"), _port("phase")], declaredItems=[
			_specification("fsm_state", ("phase", ), _true())
		])
		self._process =      ProcessStatement("proc", [_variable("count", "bit")])
		self._architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[
			Signal(("state", "count", "mode"), _subtypeSymbol("bit")),
			Attribute("keep", _subtypeSymbol("string")),
			_specification("keep", ("State", "count"), StringLiteral("yes")),
			_specification("keep", OthersEntityNameList(), StringLiteral("no")),
			_specification("fsm_state", AllEntityNameList(), _true())
		], statements=[self._process])
		self._document = _document(self._entity, self._architecture)
		self._index =    AttributeIndex(self._document)

	def _texts(self, values) -> list[str]:
		"""The formatted attribute values."""
		return [str(value) for value in values]

	def test_Values(self) -> None:
		self.assertListEqual([
			"attribute fsm_state of phase : signal is true",
			"attribute keep of State : signal is \"yes\"",
			"attribute keep of count : signal is \"yes\"",
			"attribute keep of others : signal is \"no\"",
			"attribute fsm_state of all : signal is true"
		], self._texts(self._index.Values))

	def test_Value(self) -> None:
		"""The properties of an attribute value for a name and for ``others``."""
		specification = self._architecture.DeclaredItems[2]
		explicit =      self._index.Values[1]
		others =        self._index.Values[3]

		self.assertIs(specification, explicit.Specification)
		self.assertEqual("keep", explicit.Attribute.Identifier)
		self.assertIs(specification.Identifiers[0], explicit.Target)
		self.assertIs(EntityClass.Signal, explicit.EntityClass)
		self.assertEqual("\"yes\"", explicit.Value)
		self.assertIs(self._architecture, explicit.Region)
		self.assertTrue(explicit.IsExplicit)
		self.assertEqual("AttributeValue: attribute keep of State : signal is \"yes\"", repr(explicit))

		self.assertIsInstance(others.Target, OthersEntityNameList)
		self.assertFalse(others.IsExplicit)

	def test_Declarations(self) -> None:
		declaration = self._architecture.DeclaredItems[1]

		self.assertTupleEqual((declaration, ), self._index.Declarations())
		self.assertTupleEqual((declaration, ), self._index.Declarations("KEEP"))
		self.assertTupleEqual((), self._index.Declarations("fsm_state"))

	def test_Find(self) -> None:
		"""Every criterion is optional; without any, all values are found."""
		self.assertTupleEqual(self._index.Values, self._index.Find())
		self.assertTupleEqual(self._index.Values[1:4], self._index.Find("Keep"))
		self.assertTupleEqual((), self._index.Find("unknown"))
		self.assertTupleEqual(self._index.Values[:1], self._index.Find(region=self._entity))
		self.assertTupleEqual(self._index.Values, self._index.Find(entityClass=EntityClass.Signal))
		self.assertTupleEqual((), self._index.Find(entityClass=EntityClass.Variable))

	def test_Find_Target(self) -> None:
		"""``others`` covers the signals, which aren't named; ``all`` covers every signal of the architecture."""
		self.assertListEqual([
			"attribute keep of State : signal is \"yes\"",
			"attribute fsm_state of all : signal is true"
		], self._texts(self._index.Find(target="state")))
		self.assertListEqual([
			"attribute keep of others : signal is \"no\"",
			"attribute fsm_state of all : signal is true"
		], self._texts(self._index.Find(target="mode")))
		self.assertListEqual([
			"attribute fsm_state of phase : signal is true"
		], self._texts(self._index.Find(target="phase")))
		self.assertTupleEqual((), self._index.Find(target="busy"))

	def test_ValueOf_Explicit(self) -> None:
		self.assertEqual("\"yes\"", self._index.ValueOf("STATE", "Keep").Value)
		self.assertEqual("\"yes\"", self._index.ValueOf("state", "keep", region=self._architecture).Value)

	def test_ValueOf_Others(self) -> None:
		"""``others`` covers the signal ``mode`` of the architecture, not the port ``busy`` of the entity."""
		self.assertEqual("\"no\"", self._index.ValueOf("mode", "keep").Value)
		self.assertEqual("\"no\"", self._index.ValueOf("mode", "keep", region=self._architecture).Value)
		self.assertIsNone(self._index.ValueOf("busy", "keep"))
		self.assertIsNone(self._index.ValueOf("busy", "keep", region=self._architecture))

	def test_ValueOf_All(self) -> None:
		"""``all`` covers the signal ``count`` of the architecture, not the port ``busy`` of the entity."""
		self.assertIsInstance(self._index.ValueOf("count", "fsm_state").Target, AllEntityNameList)
		self.assertIsNone(self._index.ValueOf("busy", "fsm_state", region=self._architecture))

	def test_ValueOf_EnclosingRegion(self) -> None:
		"""The search continues from the process to the architecture and to its entity."""
		self.assertEqual("\"yes\"", self._index.ValueOf("state", "keep", region=self._process).Value)
		self.assertIs(self._entity, self._index.ValueOf("phase", "fsm_state", region=self._process).Region)
		self.assertIsNone(self._index.ValueOf("state", "keep", region=self._entity))

	def test_ValueOf_EntityClass(self) -> None:
		"""The attribute specification is for signals, the process declares a variable."""
		self.assertIsNone(self._index.ValueOf("count", "keep", EntityClass.Variable, self._process))

	def test_ValueOf_Unknown(self) -> None:
		self.assertIsNone(self._index.ValueOf("state", "unknown"))
		self.assertIsNone(self._index.ValueOf("unknown", "keep"))
		self.assertIsNone(self._index.ValueOf("unknown", "keep", region=self._process))

	def test_Analyzed(self) -> None:
		"""A design and a library are indexed like a document."""
		design =  Design("design")
		design.LoadStdLibrary()
		library = design.GetLibrary("lib")
		design.AddDocument(self._document, library)
		design.Analyze()

		for source in (design, library):
			with self.subTest(source=source.__class__.__name__):
				index = AttributeIndex(source)
				self.assertListEqual(self._texts(self._index.Values), self._texts(index.Values))
				self.assertIs(self._entity, index.ValueOf("phase", "fsm_state", region=self._process).Region)


class Hiding(Testcase):
	"""A declaration in an inner region hides the one further out."""

	def test_Process(self) -> None:
		"""A process variable hides the shared variable, for which the architecture specifies the attribute."""
		process =  ProcessStatement("proc", [_variable("v", "bit")])
		document = _document(Entity("e"), Architecture("rtl", _entitySymbol("e"), declaredItems=[
			SharedVariable(("v", ), _subtypeSymbol("bit")),
			_specification("keep", ("v", ), _true(), EntityClass.Variable)
		], statements=[process]))
		index =    AttributeIndex(document)

		self.assertIsNotNone(index.ValueOf("v", "keep", EntityClass.Variable))
		self.assertIsNone(index.ValueOf("v", "keep", EntityClass.Variable, process))


class EntityClasses(Testcase):
	"""``others`` and ``all`` cover the named entities of the entity class only."""

	def _covered(self, entityClass: EntityClass, *names: str) -> list[bool]:
		"""``True`` for each name covered by ``attribute a of all : <entityClass> is 1;``."""
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[
			EnumeratedType("t", [EnumerationLiteral("Idle"), EnumerationLiteral("Run")]),
			Constant(("c", ), _subtypeSymbol("bit")),
			_signal("s", "bit"),
			_specification("a", AllEntityNameList(), IntegerLiteral(1), entityClass)
		], statements=[ProcessStatement("proc")])
		index = AttributeIndex(_document(Entity("e"), architecture))

		return [index.ValueOf(name, "a", entityClass) is not None for name in names]

	def test_Classes(self) -> None:
		names = ("t", "c", "s", "idle", "proc", "rtl", "e")

		self.assertListEqual([True, False, False, False, False, False, False], self._covered(EntityClass.Type, *names))
		self.assertListEqual([False, True, False, False, False, False, False], self._covered(EntityClass.Constant, *names))
		self.assertListEqual([False, False, True, False, False, False, False], self._covered(EntityClass.Signal, *names))
		self.assertListEqual([False, False, False, True, False, False, False], self._covered(EntityClass.Literal, *names))
		self.assertListEqual([False, False, False, False, True, False, False], self._covered(EntityClass.Label, *names))
		self.assertListEqual(
			[False, False, False, False, False, True, False], self._covered(EntityClass.Architecture, *names)
		)

	def test_PackageBody(self) -> None:
		"""The search continues from a package body to its package."""
		package =     Package("p", declaredItems=[
			Constant(("c", ), _subtypeSymbol("bit")), _specification("a", ("c", ), IntegerLiteral(1), EntityClass.Constant)
		])
		packageBody = PackageBody(PackageSymbol(SimpleName("p")))
		index =       AttributeIndex(_document(package, packageBody))

		self.assertIs(package, index.ValueOf("c", "a", EntityClass.Constant, packageBody).Region)


class Parameters(Testcase):
	"""Wrong parameters are rejected."""

	def _assertRaises(self, exceptionType, message: str, note, function, *args, **kwargs) -> None:
		"""The function raises an exception with that message and that note, or no note."""
		with self.assertRaises(exceptionType) as context:
			function(*args, **kwargs)

		self.assertEqual(message, str(context.exception))
		self.assertListEqual([] if note is None else [note], getattr(context.exception, "__notes__", []))

	def test_Index(self) -> None:
		self._assertRaises(ValueError, "Parameter 'source' is None.", None, AttributeIndex, None)
		self._assertRaises(
			TypeError, "Parameter 'source' is not of type 'Design', 'Library' or 'Document'.", "Got type 'str'.",
			AttributeIndex, "e.vhdl"
		)

	def test_Queries(self) -> None:
		index = AttributeIndex(_document())

		message = "Parameter 'attribute' is not of type 'str'."
		self._assertRaises(TypeError, message, "Got type 'int'.", index.Declarations, 1)
		self._assertRaises(TypeError, message, "Got type 'int'.", index.Find, 1)
		self._assertRaises(TypeError, message, "Got type 'int'.", index.ValueOf, "s", 1)
		self._assertRaises(ValueError, "Parameter 'attribute' is None.", None, index.ValueOf, "s", None)

		message = "Parameter 'target' is not of type 'str'."
		self._assertRaises(TypeError, message, "Got type 'int'.", index.Find, target=1)
		self._assertRaises(TypeError, message, "Got type 'int'.", index.ValueOf, 1, "keep")
		self._assertRaises(ValueError, "Parameter 'target' is None.", None, index.ValueOf, None, "keep")

		message = "Parameter 'entityClass' is not of type 'EntityClass'."
		self._assertRaises(TypeError, message, "Got type 'str'.", index.Find, entityClass="signal")
		self._assertRaises(TypeError, message, "Got type 'str'.", index.ValueOf, "s", "keep", "signal")
		self._assertRaises(ValueError, "Parameter 'entityClass' is None.", None, index.ValueOf, "s", "keep", None)

		message = "Parameter 'region' is not of type 'DeclarativeRegionMixin'."
		self._assertRaises(TypeError, message, "Got type 'str'.", index.Find, region="rtl")
		self._assertRaises(TypeError, message, "Got type 'str'.", index.ValueOf, "s", "keep", region="rtl")

	def test_Value(self) -> None:
		specification = _specification("keep", ("s", ), _true())
		target =        specification.Identifiers[0]
		region =        Entity("e")

		self._assertRaises(
			ValueError, "Parameter 'specification' is None.", None,
			AttributeValue, None, target, region, "1"
		)
		self._assertRaises(
			TypeError, "Parameter 'specification' is not of type 'AttributeSpecification'.", "Got type 'str'.",
			AttributeValue, "keep", target, region, "1"
		)
		self._assertRaises(
			ValueError, "Parameter 'target' is None.", None,
			AttributeValue, specification, None, region, "1"
		)
		self._assertRaises(
			TypeError, "Parameter 'target' is not of type 'Name' or 'EntityNameListMarker'.", "Got type 'str'.",
			AttributeValue, specification, "s", region, "1"
		)
		self._assertRaises(
			ValueError, "Parameter 'region' is None.", None,
			AttributeValue, specification, target, None, "1"
		)
		self._assertRaises(
			TypeError, "Parameter 'region' is not of type 'DeclarativeRegionMixin'.", "Got type 'str'.",
			AttributeValue, specification, target, "e", "1"
		)
		self._assertRaises(
			ValueError, "Parameter 'value' is None.", None,
			AttributeValue, specification, target, region, None
		)
		self._assertRaises(
			TypeError, "Parameter 'value' is not of type 'str'.", "Got type 'int'.",
			AttributeValue, specification, target, region, 1
		)
