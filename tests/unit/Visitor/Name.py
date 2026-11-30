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
# Copyright 2026-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
"""Tests for the walk of names, symbols and association items (:mod:`pyVHDLModel.Visitor`)."""
from pyTooling.MetaClasses   import AbstractClassError
from pyTooling.Testing       import Testcase

from pyVHDLModel.Association import ParameterAssociationItem
from pyVHDLModel.Base        import Direction, SimpleRange
from pyVHDLModel.Expression  import FunctionCall, IntegerLiteral
from pyVHDLModel.Name        import SimpleName, SelectedName, IndexedName, ParenthesisName, AttributeName, SlicedName, \
                                    DesignRootPathName, LibraryRootPathName, RelativeUpPathName, SimplePathName, \
                                    IndexedPathName, ExternalConstantName, ExternalSignalName, ExternalVariableName
from pyVHDLModel.Subprogram  import SubprogramSignature
from pyVHDLModel.Symbol      import ConstrainedCompositeSubtypeSymbol, IndexedObjectOrFunctionCallSymbol, \
                                    SimpleSubtypeSymbol, ConstrainedArraySubtypeSymbol, RecordElementSymbol, \
                                    ResolutionFunctionSymbol, ArrayElementResolution, RecordResolution, \
                                    RecordElementResolution
from pyVHDLModel.Visitor     import Visitor

from tests.unit.Visitor      import NoOverrides, Recorder, FullRecorder


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class ParserName(SimpleName):
	"""A parser's subclass of a model class, like the mirror classes of ``pyGHDL.dom``."""


class ParserCompositeSubtypeSymbol(ConstrainedCompositeSubtypeSymbol):
	"""A parser's subclass of an abstract model class without a walk of its own."""


class Walks(Testcase):
	def test_Abstract(self) -> None:
		"""``Visitor`` is abstract: a visitor derives from it."""
		with self.assertRaises(AbstractClassError):
			Visitor()

	def test_Default(self) -> None:
		"""The events of the base-class do nothing."""
		name = IndexedName(SelectedName("m", SimpleName("work")), [IntegerLiteral(0), IntegerLiteral(1)])

		name.Visit(NoOverrides())

	def test_SelectedName(self) -> None:
		prefix =   SimpleName("ieee")
		name =     SelectedName("numeric_std", prefix)
		recorder = Recorder()

		name.Visit(recorder)

		self.assertEqual([
			("VisitSelectedName",  name),
			("VisitSimpleName",    prefix),
			("DepartSimpleName",   prefix),
			("DepartSelectedName", name),
		], recorder.Events)

	def test_IndexedName(self) -> None:
		prefix =   SimpleName("m")
		first =    IntegerLiteral(0)
		second =   IntegerLiteral(1)
		name =     IndexedName(prefix, [first, second])
		recorder = Recorder()

		name.Visit(recorder)

		self.assertEqual([
			("VisitIndexedName",      name),
			("VisitSimpleName",       prefix),
			("DepartSimpleName",      prefix),
			("VisitIndexList",        name),
			("VisitIntegerLiteral",   first),
			("DepartIntegerLiteral",  first),
			("VisitElementSeparator", name),
			("VisitIntegerLiteral",   second),
			("DepartIntegerLiteral",  second),
			("DepartIndexList",       name),
			("DepartIndexedName",     name),
		], recorder.Events)

	def test_FunctionCall(self) -> None:
		"""Visit, then the children in source order with the token events between them, then depart."""
		function =   SimpleName("resize")
		actual =     SimpleName("a")
		formal =     SimpleName("new_size")
		size =       IntegerLiteral(8)
		positional = ParameterAssociationItem(None, actual)
		named =      ParameterAssociationItem(formal, size)
		name =       ParenthesisName(function, [positional, named])
		symbol =     IndexedObjectOrFunctionCallSymbol(name)
		recorder =   Recorder()

		symbol.Visit(recorder)

		self.assertEqual([
			("VisitSymbol",                   symbol),
			("VisitParenthesisName",          name),
			("VisitSimpleName",               function),
			("DepartSimpleName",              function),
			("VisitAssociationList",          name),
			("VisitAssociationItem",          positional),
			("VisitSimpleName",               actual),
			("DepartSimpleName",              actual),
			("DepartAssociationItem",         positional),
			("VisitAssociationListSeparator", name),
			("VisitAssociationItem",          named),
			("VisitSimpleName",               formal),
			("DepartSimpleName",              formal),
			("VisitArrow",                    named),
			("VisitIntegerLiteral",           size),
			("DepartIntegerLiteral",          size),
			("DepartAssociationItem",         named),
			("DepartAssociationList",         name),
			("DepartParenthesisName",         name),
			("DepartSymbol",                  symbol),
		], recorder.Events)

	def test_AttributeName(self) -> None:
		"""Prefix, signature, attribute designator, parameter in parentheses."""
		prefix =    SimpleName("f")
		typeMark =  SimpleSubtypeSymbol(SimpleName("integer"))
		signature = SubprogramSignature([typeMark])
		parameter = IntegerLiteral(1)
		name =      AttributeName("user", prefix, signature=signature, parameter=parameter)
		recorder =  FullRecorder()

		name.Visit(recorder)

		self.assertEqual([
			("VisitAttributeName",        name),
			("VisitSimpleName",           prefix),
			("DepartSimpleName",          prefix),
			("VisitSubprogramSignature",  signature),
			("VisitSymbol",               typeMark),
			("VisitSimpleName",           typeMark.Name),
			("DepartSimpleName",          typeMark.Name),
			("DepartSymbol",              typeMark),
			("DepartSubprogramSignature", signature),
			("VisitAttributeDesignator",  name),
			("VisitLeftParenthesis",      name),
			("VisitIntegerLiteral",       parameter),
			("DepartIntegerLiteral",      parameter),
			("VisitRightParenthesis",     name),
			("DepartAttributeName",       name),
		], recorder.Events)

	def test_SlicedName(self) -> None:
		"""Prefix, then the discrete range in parentheses."""
		prefix =   SimpleName("v")
		left =     IntegerLiteral(3)
		right =    IntegerLiteral(0)
		rng =      SimpleRange(left, right, Direction.DownTo)
		name =     SlicedName(prefix, rng)
		recorder = FullRecorder()

		name.Visit(recorder)

		self.assertEqual([
			("VisitSlicedName",       name),
			("VisitSimpleName",       prefix),
			("DepartSimpleName",      prefix),
			("VisitLeftParenthesis",  name),
			("VisitSimpleRange",      rng),
			("VisitIntegerLiteral",   left),
			("DepartIntegerLiteral",  left),
			("VisitDirection",        rng),
			("VisitIntegerLiteral",   right),
			("DepartIntegerLiteral",  right),
			("DepartSimpleRange",     rng),
			("VisitRightParenthesis", name),
			("DepartSlicedName",      name),
		], recorder.Events)

	def test_ExternalSignalName(self) -> None:
		"""``<<signal .tb.gen(1).s : bit>>``: path names, index in parentheses, colon, subtype indication."""
		root =     DesignRootPathName()
		first =    SimplePathName("tb", root)
		index =    IntegerLiteral(1)
		second =   IndexedPathName("gen", index, first)
		pathname = SimplePathName("s", second)
		subtype =  SimpleSubtypeSymbol(SimpleName("bit"))
		name =     ExternalSignalName(pathname, subtype)
		recorder = FullRecorder()

		name.Visit(recorder)

		self.assertEqual([
			("VisitExternalSignalName",  name),
			("VisitDesignRootPathName",  root),
			("DepartDesignRootPathName", root),
			("VisitSimplePathName",      first),
			("DepartSimplePathName",     first),
			("VisitIndexedPathName",     second),
			("VisitLeftParenthesis",     second),
			("VisitIntegerLiteral",      index),
			("DepartIntegerLiteral",     index),
			("VisitRightParenthesis",    second),
			("DepartIndexedPathName",    second),
			("VisitSimplePathName",      pathname),
			("DepartSimplePathName",     pathname),
			("VisitColon",               name),
			("VisitSymbol",              subtype),
			("VisitSimpleName",          subtype.Name),
			("DepartSimpleName",         subtype.Name),
			("DepartSymbol",             subtype),
			("DepartExternalSignalName", name),
		], recorder.Events)

	def test_ExternalConstantName(self) -> None:
		"""``<<constant @lib.pkg.c : natural>>``: a package pathname."""
		root =     LibraryRootPathName("lib")
		package =  SimplePathName("pkg", root)
		pathname = SimplePathName("c", package)
		subtype =  SimpleSubtypeSymbol(SimpleName("natural"))
		name =     ExternalConstantName(pathname, subtype)
		recorder = FullRecorder()

		name.Visit(recorder)

		self.assertEqual([
			("VisitExternalConstantName",  name),
			("VisitLibraryRootPathName",   root),
			("DepartLibraryRootPathName",  root),
			("VisitSimplePathName",        package),
			("DepartSimplePathName",       package),
			("VisitSimplePathName",        pathname),
			("DepartSimplePathName",       pathname),
			("VisitColon",                 name),
			("VisitSymbol",                subtype),
			("VisitSimpleName",            subtype.Name),
			("DepartSimpleName",           subtype.Name),
			("DepartSymbol",               subtype),
			("DepartExternalConstantName", name),
		], recorder.Events)

	def test_ExternalVariableName(self) -> None:
		"""``<<variable ^.^.v : integer>>``: a relative pathname with two steps up."""
		first =    RelativeUpPathName()
		second =   RelativeUpPathName(first)
		pathname = SimplePathName("v", second)
		subtype =  SimpleSubtypeSymbol(SimpleName("integer"))
		name =     ExternalVariableName(pathname, subtype)
		recorder = FullRecorder()

		name.Visit(recorder)

		self.assertEqual([
			("VisitExternalVariableName",  name),
			("VisitRelativeUpPathName",    first),
			("DepartRelativeUpPathName",   first),
			("VisitRelativeUpPathName",    second),
			("DepartRelativeUpPathName",   second),
			("VisitSimplePathName",        pathname),
			("DepartSimplePathName",       pathname),
			("VisitColon",                 name),
			("VisitSymbol",                subtype),
			("VisitSimpleName",            subtype.Name),
			("DepartSimpleName",           subtype.Name),
			("DepartSymbol",               subtype),
			("DepartExternalVariableName", name),
		], recorder.Events)

	def test_ParserSubclass(self) -> None:
		"""A parser's subclass inherits the walk of its model class."""
		name =     ParserName("clk")
		recorder = Recorder()

		name.Visit(recorder)

		self.assertEqual([("VisitSimpleName", name), ("DepartSimpleName", name)], recorder.Events)


class Unknowns(Testcase):
	def test_Unknown(self) -> None:
		"""A class without a walk of its own raises."""
		call = FunctionCall()

		with self.assertRaises(NotImplementedError) as context:
			call.Visit(Recorder())

		self.assertEqual("Model element has no walk for a visitor.", str(context.exception))

	def test_Unknown_Child(self) -> None:
		call =     FunctionCall()
		name =     IndexedName(SimpleName("m"), [call])

		with self.assertRaises(NotImplementedError):
			name.Visit(Recorder())

	def test_Unknown_Symbol(self) -> None:
		"""A constrained subtype symbol isn't walked as a symbol: its walk raises before its name is visited."""
		symbol =   ParserCompositeSubtypeSymbol(SimpleName("bit_vector"))
		recorder = Recorder()

		with self.assertRaises(NotImplementedError):
			symbol.Visit(recorder)

		self.assertEqual([], recorder.Events)


class ResolutionIndications(Testcase):
	"""The resolution indication of a subtype indication is walked before its type mark."""

	def test_ResolutionFunction(self) -> None:
		function = ResolutionFunctionSymbol(SimpleName("resolved"))
		symbol =   SimpleSubtypeSymbol(SimpleName("std_ulogic"), resolution=function)
		recorder = FullRecorder()

		symbol.Visit(recorder)

		self.assertEqual([
			("VisitSymbol",                symbol),
			("VisitResolutionIndication",  symbol),
			("VisitSymbol",                function),
			("VisitSimpleName",            function.Name),
			("DepartSimpleName",           function.Name),
			("DepartSymbol",               function),
			("DepartResolutionIndication", symbol),
			("VisitSimpleName",            symbol.Name),
			("DepartSimpleName",           symbol.Name),
			("DepartSymbol",               symbol),
		], recorder.Events)

	def test_ArrayElementResolution(self) -> None:
		function =   ResolutionFunctionSymbol(SimpleName("resolved"))
		resolution = ArrayElementResolution(function)
		symbol =     ConstrainedArraySubtypeSymbol(SimpleName("std_ulogic_vector"), [], resolution=resolution)
		recorder =   FullRecorder()

		symbol.Visit(recorder)

		self.assertEqual([
			("VisitConstrainedArraySubtypeSymbol",  symbol),
			("VisitResolutionIndication",           symbol),
			("VisitArrayElementResolution",         resolution),
			("VisitSymbol",                         function),
			("VisitSimpleName",                     function.Name),
			("DepartSimpleName",                    function.Name),
			("DepartSymbol",                        function),
			("DepartArrayElementResolution",        resolution),
			("DepartResolutionIndication",          symbol),
			("VisitSimpleName",                     symbol.Name),
			("DepartSimpleName",                    symbol.Name),
			("VisitOpenIndexConstraint",            symbol),
			("DepartConstrainedArraySubtypeSymbol", symbol),
		], recorder.Events)

	def test_RecordResolution(self) -> None:
		a =          RecordElementSymbol(SimpleName("a"))
		f =          ResolutionFunctionSymbol(SimpleName("f"))
		elementA =   RecordElementResolution(a, f)
		b =          RecordElementSymbol(SimpleName("b"))
		g =          ResolutionFunctionSymbol(SimpleName("g"))
		elementB =   RecordElementResolution(b, g)
		resolution = RecordResolution([elementA, elementB])
		recorder =   FullRecorder()

		resolution.Visit(recorder)

		self.assertEqual([
			("VisitRecordResolution",         resolution),
			("VisitRecordElementResolution",  elementA),
			("VisitSymbol",                   a),
			("VisitSimpleName",               a.Name),
			("DepartSimpleName",              a.Name),
			("DepartSymbol",                  a),
			("VisitResolutionIndication",     elementA),
			("VisitSymbol",                   f),
			("VisitSimpleName",               f.Name),
			("DepartSimpleName",              f.Name),
			("DepartSymbol",                  f),
			("DepartResolutionIndication",    elementA),
			("DepartRecordElementResolution", elementA),
			("VisitElementSeparator",         resolution),
			("VisitRecordElementResolution",  elementB),
			("VisitSymbol",                   b),
			("VisitSimpleName",               b.Name),
			("DepartSimpleName",              b.Name),
			("DepartSymbol",                  b),
			("VisitResolutionIndication",     elementB),
			("VisitSymbol",                   g),
			("VisitSimpleName",               g.Name),
			("DepartSimpleName",              g.Name),
			("DepartSymbol",                  g),
			("DepartResolutionIndication",    elementB),
			("DepartRecordElementResolution", elementB),
			("DepartRecordResolution",        resolution),
		], recorder.Events)
