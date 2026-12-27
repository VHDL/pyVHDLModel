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
# Copyright 2017-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
# Copyright 2016-2017 Patrick Lehmann - Dresden, Germany                                                               #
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
**An abstract VHDL language model.**

This package provides a unified abstract language model for VHDL. Projects reading from source files can derive own
classes and implement additional logic to create a concrete language model for their tools.

Projects consuming pre-processed VHDL data (parsed, analyzed or elaborated) can build higher level features and services
on such a model, while supporting multiple frontends.

.. admonition:: Copyright Information

   :copyright: Copyright 2017-2026 Patrick Lehmann - Bötzingen, Germany
   :copyright: Copyright 2016-2017 Patrick Lehmann - Dresden, Germany
   :license: Apache License, Version 2.0
"""
from __future__ import annotations

__author__ =            "Patrick Lehmann"
__email__ =             "Paebbels@gmail.com"
__copyright__ =         "2016-2026, Patrick Lehmann"
__license__ =           "Apache License, Version 2.0"
__version__ =           "0.48.0"
# __keywords__ =          []
__project_url__ =       "https://github.com/VHDL/pyVHDLModel"
__documentation_url__ = "https://vhdl.github.io/pyVHDLModel"
__issue_tracker_url__ = "https://GitHub.com/VHDL/pyVHDLModel/issues"


from enum                      import unique, Enum, Flag
from pathlib                   import Path

from typing                    import TYPE_CHECKING, Union, cast, Generator, Optional as Nullable

from pyTooling.Common          import getFullyQualifiedName, getTypeName, firstValue
from pyTooling.Decorators      import export, readonly
from pyTooling.Graph           import Graph, Vertex, Edge
from pyTooling.Warning         import WarningCollector

from pyVHDLModel.Exception     import VHDLModelException, LibraryExistsInDesignError, \
                                      LibraryRegisteredToForeignDesignError, LibraryNotRegisteredError, \
                                      EntityExistsInLibraryError, ArchitectureExistsInLibraryError, \
                                      PackageExistsInLibraryError, PackageBodyExistsError, \
                                      ConfigurationExistsInLibraryError, ContextExistsInLibraryError, \
                                      ReferencedLibraryNotExistingError, LibraryNotFoundError, EntityNotFoundError, \
                                      PackageNotFoundError, ConfigurationNotFoundError, ContextNotFoundError, \
                                      AlreadyInDesignError, NotAChildError, DuplicateDocumentError, \
                                      DuplicateDesignUnitError, LibraryInUseError, PackageInstantiationNotLinkedError, \
                                      UseClauseLibraryNotVisibleError, ContextReferenceLibraryNotVisibleError, \
                                      PackageInstantiationLibraryNotVisibleError, \
                                      EntityInstantiationLibraryNotVisibleError, LibraryClauseLibraryNotFoundError, \
                                      PackageInstantiationLibraryNotFoundError, \
                                      EntityInstantiationLibraryNotFoundError, ComponentEntityNotFoundError, \
                                      InstantiatedEntityNotFoundError, ArchitectureEntityNotFoundError, \
                                      PackageBodyPackageNotFoundError, LibraryReferenceNotLinkedError, \
                                      UseClauseNotLinkedError, HierarchyNotComputedError, \
                                      CompileOrderNotComputedError, UnknownSymbolKindError, \
                                      UnknownSecondaryUnitKindError, AmbiguousTopLevelError, NotAGenericPackageError, \
                                      CompileOrderCycleError
from pyVHDLModel.Warning       import NotImplementedWarning, BlackboxWarning, DuplicateDeclarationWarning, \
                                      UnresolvedNameWarning, VHDLVersionWarning, LoopControlWarning, \
                                      DeferredConstantWarning, CompileOrderCycleWarning, DesignUnitCycleWarning, \
                                      DesignUnitOrderWarning
from pyVHDLModel.Base          import ModelEntity, NamedEntityMixin, DocumentedEntityMixin
from pyVHDLModel.Name          import AllName
from pyVHDLModel.Namespace     import Namespace
from pyVHDLModel.Object        import Signal, Constant, DeferredConstant, SharedVariable, Variable, File
from pyVHDLModel.Symbol        import PackageReferenceSymbol, AllPackageMembersReferenceSymbol, \
                                      PackageMemberReferenceSymbol
from pyVHDLModel.Common        import AllowBlackboxMixin
from pyVHDLModel.Regions       import WithGenericsMixin, DeclarativeRegionMixin, DeclarationRegionMixin, \
                                      ConcurrentDeclarationRegionMixin, SequentialDeclarationRegionMixin, \
                                      ProtectedTypeDeclarationRegionMixin
from pyVHDLModel.Concurrent    import EntityInstantiation, ComponentInstantiation, ConfigurationInstantiation, \
                                      IfGenerateStatement, ForGenerateStatement, CaseGenerateStatement, \
                                      ConcurrentStatementsMixin, ConcurrentBlockStatement
from pyVHDLModel.DesignUnit    import DesignUnit, PrimaryUnit, Architecture, PackageBody, Context, Entity, \
                                      Configuration, Package, Component, UseClause
from pyVHDLModel.PSLModel      import VerificationUnit, VerificationProperty, VerificationMode, PSLEntity
from pyVHDLModel.Instantiation import PackageInstantiation, ProcedureInstantiation, FunctionInstantiation
from pyVHDLModel.Type          import BaseType, FullType, Subtype
from pyVHDLModel.Configuration import ComponentConfiguration
from pyVHDLModel.Declaration   import Alias, Attribute, AttributeSpecification
from pyVHDLModel.Interface     import ModeViewDeclaration, InterfacePackage
from pyVHDLModel.Subprogram    import Subprogram, SubprogramDeclarationMixin
from pyVHDLModel.Sequential    import SequentialStatementsMixin

if TYPE_CHECKING:
	from pyVHDLModel.Visitor     import Visitor


# Classes of declared items each declarative region accepts (ClassVar _DECLARED_ITEM_TYPES).
ConcurrentDeclarationRegionMixin._DECLARED_ITEM_TYPES = (
	BaseType, Subprogram, Package, PackageBody, Constant, Signal, SharedVariable, File, Alias, Component, Attribute,
	AttributeSpecification, ComponentConfiguration, ModeViewDeclaration, UseClause, PSLEntity
)
Package._DECLARED_ITEM_TYPES = (
	BaseType, SubprogramDeclarationMixin, ProcedureInstantiation, FunctionInstantiation, Package, PackageBody, Constant,
	DeferredConstant, Signal, SharedVariable, File, Alias, Component, Attribute, AttributeSpecification,
	ComponentConfiguration, ModeViewDeclaration, UseClause, PSLEntity
)
SequentialDeclarationRegionMixin._DECLARED_ITEM_TYPES = (
	BaseType, Subprogram, Package, PackageBody, Constant, Variable, File, Alias, Attribute, AttributeSpecification,
	UseClause
)
ProtectedTypeDeclarationRegionMixin._DECLARED_ITEM_TYPES = (
	SubprogramDeclarationMixin, ProcedureInstantiation, FunctionInstantiation
)


@export
@unique
class VHDLVersion(Enum):
	"""
	An enumeration for all possible version numbers for VHDL and VHDL-AMS.

	A version can be given as integer or string and is represented as a unified
	enumeration value.

	This enumeration supports compare operators.
	"""

	Any =                -1  #: Any
	VHDL87 =             87  #: VHDL-1987
	VHDL93 =             93  #: VHDL-1993
	AMS93 =            1993  #: VHDL-AMS-1993
	AMS99 =            1999  #: VHDL-AMS-1999
	VHDL2000 =         2000  #: VHDL-2000
	VHDL2002 =         2002  #: VHDL-2002
	VHDL2008 =         2008  #: VHDL-2008
	AMS2017 =          2017  #: VHDL-AMS-2017
	VHDL2019 =         2019  #: VHDL-2019
	Latest =          10000  #: Latest VHDL (2019)

	__VERSION_MAPPINGS__: dict[Union[int, str], Enum] = {
		-1:       Any,
		87:       VHDL87,
		93:       VHDL93,
		# 93:       AMS93,
		99:       AMS99,
		0:        VHDL2000,
		2:        VHDL2002,
		8:        VHDL2008,
		17:       AMS2017,
		19:       VHDL2019,
		1987:     VHDL87,
		# 1993:     VHDL93,
		1993:     AMS93,
		1999:     AMS99,
		2000:     VHDL2000,
		2002:     VHDL2002,
		2008:     VHDL2008,
		2017:     AMS2017,
		2019:     VHDL2019,
		10000:    Latest,
		"Any":    Any,
		"87":     VHDL87,
		"93":     VHDL93,
		# "93":     AMS93,
		"99":     AMS99,
		"00":     VHDL2000,
		"02":     VHDL2002,
		"08":     VHDL2008,
		"17":     AMS2017,
		"19":     VHDL2019,
		"1987":   VHDL87,
		# "1993":   VHDL93,
		"1993":   AMS93,
		"1999":   AMS99,
		"2000":   VHDL2000,
		"2002":   VHDL2002,
		"2008":   VHDL2008,
		"2017":   AMS2017,
		"2019":   VHDL2019,
		"Latest": Latest,
	}  #: Dictionary of VHDL and VHDL-AMS year codes variants as integer and strings for mapping to unique enum values.

	def __init__(self, *_) -> None:
		"""Patch the embedded MAP dictionary"""
		for k, v in self.__class__.__VERSION_MAPPINGS__.items():
			if (not isinstance(v, self.__class__)) and (v == self.value):
				self.__class__.__VERSION_MAPPINGS__[k] = self

	@classmethod
	def Parse(cls, value: Union[int, str]) -> VHDLVersion:
		"""
		Parses a VHDL or VHDL-AMS year code as integer or string to an enum value.

		:param value:       VHDL/VHDL-AMS year code.
		:returns:           Enumeration value.
		:raises ValueError: If the year code is not recognized.
		"""
		try:
			return cls.__VERSION_MAPPINGS__[value]
		except KeyError:
			raise ValueError(f"Value '{value!s}' cannot be parsed to member of {cls.__name__}.")

	def __lt__(self, other: Any) -> bool:
		"""
		Compare two VHDL/VHDL-AMS versions if the version is less than the second operand.

		:param other:      Parameter to compare against.
		:returns:          True if version is less than the second operand.
		:raises TypeError: If parameter ``other`` is not of type :class:`VHDLVersion`.
		"""
		if isinstance(other, VHDLVersion):
			return self.value < other.value
		else:
			ex = TypeError("Second operand is not of type 'VHDLVersion'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			raise ex

	def __le__(self, other: Any) -> bool:
		"""
		Compare two VHDL/VHDL-AMS versions if the version is less or equal than the second operand.

		:param other:      Parameter to compare against.
		:returns:          True if version is less or equal than the second operand.
		:raises TypeError: If parameter ``other`` is not of type :class:`VHDLVersion`.
		"""
		if isinstance(other, VHDLVersion):
			return self.value <= other.value
		else:
			ex = TypeError("Second operand is not of type 'VHDLVersion'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			raise ex

	def __gt__(self, other: Any) -> bool:
		"""
		Compare two VHDL/VHDL-AMS versions if the version is greater than the second operand.

		:param other:      Parameter to compare against.
		:returns:          True if version is greater than the second operand.
		:raises TypeError: If parameter ``other`` is not of type :class:`VHDLVersion`.
		"""
		if isinstance(other, VHDLVersion):
			return self.value > other.value
		else:
			ex = TypeError("Second operand is not of type 'VHDLVersion'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			raise ex

	def __ge__(self, other: Any) -> bool:
		"""
		Compare two VHDL/VHDL-AMS versions if the version is greater or equal than the second operand.

		:param other:      Parameter to compare against.
		:returns:          True if version is greater or equal than the second operand.
		:raises TypeError: If parameter ``other`` is not of type :class:`VHDLVersion`.
		"""
		if isinstance(other, VHDLVersion):
			return self.value >= other.value
		else:
			ex = TypeError("Second operand is not of type 'VHDLVersion'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			raise ex

	def __ne__(self, other: Any) -> bool:
		"""
		Compare two VHDL/VHDL-AMS versions if the version is unequal to the second operand.

		:param other:      Parameter to compare against.
		:returns:          True if version is unequal to the second operand.
		:raises TypeError: If parameter ``other`` is not of type :class:`VHDLVersion`.
		"""
		if isinstance(other, VHDLVersion):
			return self.value != other.value
		else:
			ex = TypeError("Second operand is not of type 'VHDLVersion'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			raise ex

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two VHDL/VHDL-AMS versions if the version is equal to the second operand.

		:param other:      Parameter to compare against.
		:returns:          True if version is equal to the second operand.
		:raises TypeError: If parameter ``other`` is not of type :class:`VHDLVersion`.
		"""
		if isinstance(other, VHDLVersion):
			if (self is self.__class__.Any) or (other is self.__class__.Any):
				return True
			else:
				return self.value == other.value
		else:
			ex = TypeError("Second operand is not of type 'VHDLVersion'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			raise ex

	def __hash__(self) -> int:
		"""
		Return the hash of the VHDL version using the underlying version number.

		.. note::

		   ``Any`` compares equal to every other member (see :meth:`__eq__`), which no hash value can satisfy
		   simultaneously for all members without collapsing every member to the same hash. This implementation
		   hashes by ``self.value``, which is internally consistent for all comparisons *except* those
		   involving ``Any`` - avoid using ``Any`` as a dict key or set member.

		:returns: Hash value of the underlying VHDL version number.
		"""
		return hash(self.value)

	@readonly
	def IsVHDL(self) -> bool:
		"""
		Check if the version is a VHDL (not VHDL-AMS) version.

		:returns: ``True``, if the version is a VHDL version.
		"""
		return self in (self.VHDL87, self.VHDL93, self.VHDL2002, self.VHDL2008, self.VHDL2019)

	@readonly
	def IsAMS(self) -> bool:
		"""
		Check if the version is a VHDL-AMS (not VHDL) version.

		:returns: ``True``, if the version is a VHDL-AMS version.
		"""
		return self is self.AMS93 or self is self.AMS99 or self is self.AMS2017

	def __str__(self) -> str:
		"""
		Formats the VHDL version to pattern ``VHDL'xx`` or in case of VHDL-AMS to ``VHDL-AMS'xx``.

		:returns: Formatted VHDL/VHDL-AMS version.
		"""
		if self.value == self.Any.value:
			return "VHDL'Any"
		elif self.value == self.Latest.value:
			return "VHDL'Latest"

		year = str(self.value)[-2:]
		if self.IsVHDL:
			return f"VHDL'{year}"
		else:
			return f"VHDL-AMS'{year}"

	def __repr__(self) -> str:
		"""
		Formats the VHDL/VHDL-AMS version to pattern ``xxxx``.

		:returns: Formatted VHDL/VHDL-AMS version.
		"""
		if self.value == self.Any.value:
			return "Any"
		elif self.value == self.Latest.value:
			return "Latest"
		else:
			return str(self.value)


@export
class IEEEFlavor(Flag):
	"""
	The ``IEEE`` VHDL library as a fixed set of predefined VHDL packages according to IEEE Std. 1076.

	Nonetheless, some vendors decided to sneak in additional packages into the ``IEEE`` namespace. |br|
	Supported flavors are:

	* ``Synopsys``
	* ``MentorGraphics``

	In addition, IEEE Std. 1076.X extensions can be loaded. |br|
	Supported extensions are:

	* ``WithVITAL`` - IEEE Std. 1076.4
	"""
	Unknown =        0   #: Unknown IEEE flavor
	IEEE =           1   #: IEEE Std. 1076 compliant list of IEEE packages.
	Synopsys =       2   #: Additional packages created by Synopsys are visible within the IEEE library.
	MentorGraphics = 4   #: Additional packages created by Mentor Graphics are visible within the IEEE library.
	WithVITAL =      32  #: Additionally load IEEE Std 1076.4 VITAL packages. (VITAL = VHDL Initiative Towards ASIC Libraries)


@export
@unique
class ObjectClass(Enum):
	"""
	An ``ObjectClass`` is an enumeration and represents an object's class (``constant``, ``signal``, ...).

	In case no *object class* is defined, ``Default`` is used, so the *object class* is inferred from context.
	"""

	Default =    0  #: Object class not defined, thus it's context dependent.
	Constant =   1  #: Constant
	Variable =   2  #: Variable
	Signal =     3  #: Signal
	File =       4  #: File
	Type =       5  #: Type
	Procedure =  6  #: Procedure
	Function =   7  #: Function
	Package =    8  #: Package

	def __str__(self) -> str:
		"""
		Formats the object class.

		:returns: Formatted object class.
		"""
		return (
			"", "constant", "variable", "signal", "file", "type", "procedure", "function", "package"
		)[cast(int, self.value)]       # TODO: check performance


@export
@unique
class DesignUnitKind(Flag):
	"""
	A ``DesignUnitKind`` is an enumeration and represents the kind of design unit (``Entity``, ``Architecture``, ...).
	"""
	Context =           1                                                              #: Context
	Package =           2                                                              #: Package
	PackageBody =       4                                                              #: Package Body
	Entity =            8                                                              #: Entity
	Architecture =      16                                                             #: Architecture
	Configuration =     32                                                             #: Configuration

	Primary =           Context | Configuration | Entity | Package                     #: List of primary design units.
	Secondary =         PackageBody | Architecture                                     #: List of secondary design units.
	WithContext =       Configuration | Package | Entity | PackageBody | Architecture  #: List of design units with a context.
	WithDeclaredItems = Package | Entity | PackageBody | Architecture                  #: List of design units having a declaration region.

	All =               Primary | Secondary                                            #: List of all design units.


@export
@unique
class DependencyGraphVertexKind(Flag):
	"""
	A ``DependencyGraphVertexKind`` is an enumeration and represents the kind of vertex in the dependency graph.
	"""
	Document =      1    #: A document (VHDL source file).
	Library =       2    #: A VHDL library.

	Context =       4    #: A context design unit.
	Package =       8    #: A package design unit.
	PackageBody =   16   #: A package body design unit.
	Entity =        32   #: A entity design unit.
	Architecture =  64   #: A architecture design unit.
	Component =     128  #: A VHDL component.
	Configuration = 256  #: A configuration design unit.


@export
@unique
class DependencyGraphEdgeKind(Flag):
	"""
	A ``DependencyGraphEdgeKind`` is an enumeration and represents the kind of edge in the dependency graph.

	An edge kind combines the kind of the edge's destination with the relation between source and destination, e.g.
	:attr:`UseClause` is ``Package | Reference``.
	"""
	Document =                   1                                #: The destination is a document.
	Library =                    2                                #: The destination is a library.
	Context =                    4                                #: The destination is a context.
	Package =                    8                                #: The destination is a package.
	Entity =                     16                               #: The destination is an entity.
	Architecture =               32                               #: The destination is an architecture.
	Configuration =              64                               #: The destination is a configuration.
	Component =                  128                              #: The destination is a component.

	DeclaredIn =                 256                              #: The source is declared in the destination.
	Order =                      512                              #: The source is compiled after the destination.
	Reference =                  1024                             #: The source references the destination by a clause.
	Implementation =             2048                             #: The source implements the destination.
	Instantiation =              4096                             #: The source instantiates the destination.
	Binding =                    8192                             #: The source is bound to the destination.

	SourceFile =                 Document | DeclaredIn            #: A design unit is declared in a document.
	CompileOrder =               Document | Order                 #: A document is compiled after another document.

	LibraryClause =              Library | Reference              #: A library clause references a library.
	UseClause =                  Package | Reference              #: A use clause references a package.
	ContextReference =           Context | Reference              #: A context reference references a context.

	EntityImplementation =       Entity | Implementation          #: An architecture implements an entity.
	PackageImplementation =      Package | Implementation         #: A package body implements a package.

	EntityInstantiation =        Entity | Instantiation           #: An architecture instantiates an entity.
	ComponentInstantiation =     Component | Instantiation        #: An architecture instantiates a component.
	ConfigurationInstantiation = Configuration | Instantiation    #: An architecture instantiates a configuration.

	DeclaringPackage =           Package | DeclaredIn             #: A component is declared in a package.
	DeclaringArchitecture =      Architecture | DeclaredIn        #: A component is declared in an architecture.
	EntityBinding =              Entity | Binding                 #: A component is bound to an entity.

	PackageInstantiation =       Package | Instantiation          #: A design unit instantiates a generic package.


@export
@unique
class ObjectGraphVertexKind(Flag):
	"""
	A ``ObjectGraphVertexKind`` is an enumeration and represents the kind of vertex in the object graph.
	"""
	Type =             1
	Subtype =          2

	Constant =         4
	DeferredConstant = 8
	Variable =         16
	Signal =           32
	File =             64

	Alias =            128


@export
@unique
class ObjectGraphEdgeKind(Flag):
	"""
	A ``ObjectGraphEdgeKind`` is an enumeration and represents the kind of edge in the object graph.
	"""
	BaseType =              1
	Subtype =               2

	ReferenceInExpression = 4


@export
class Design(ModelEntity, AllowBlackboxMixin):
	"""
	A ``Design`` represents set of VHDL libraries as well as all loaded and analysed source files (see :class:`~pyVHDLModel.Document`).

	It's the root of this code document-object-model (CodeDOM). It contains at least one VHDL library (see :class:`~pyVHDLModel.Library`). When the design is
	analysed (see :meth:`Analyze`), multiple graph data structures will be created and populated with vertices and edges. As a first result, the design's compile
	order and hierarchy can be iterated. As a second result, the design's *top-level* is identified and referenced from the design (see :attr:`TopLevel`).

	The *design* contains references to the following graphs:

	* :attr:`DependencyGraph`
	* :attr:`CompileOrderGraph`
	* :attr:`HierarchyGraph`
	* :attr:`ObjectGraph`
	"""
	_name:              Nullable[str]         #: Name of the design.
	_libraries:         dict[str, Library]    #: List of all libraries defined for a design.
	_documents:         list[Document]        #: List of all documents loaded for a design.
	_documentsByPath:   dict[Path, Document]  #: The documents loaded for a design, indexed by path.
	_dependencyGraph:   Graph                 #: The graph of all dependencies in the designs.
	_compileOrderGraph: Graph                 #: A graph derived from dependency graph containing the order of documents for compilation.
	_hierarchyGraph:    Graph                 #: A graph derived from dependency graph containing the design hierarchy.
	_objectGraph:       Graph                 #: The graph of all types and objects in the design.
	_toplevel:          Nullable[Entity]      #: When computed, the toplevel design unit is cached in this field.
	_analysisOrder:     list[DesignUnit]      #: Design units of the documents with declared items, in order of analysis.


	def __init__(
		self,
		name:          Nullable[str] = None,
		allowBlackbox: bool = False
	) -> None:
		"""
		Initialize a VHDL design.

		:param name:          Optional, name of the design. Default: ``None``, an unnamed design.
		:param allowBlackbox: Optional, specify if blackboxes are allowed in this design. Default: ``False``.
		"""
		super().__init__()
		AllowBlackboxMixin.__init__(self, allowBlackbox)

		self._name = name

		self._libraries =       {}
		self._documents =       []
		self._documentsByPath = {}

		self._compileOrderGraph = Graph()
		self._dependencyGraph =   Graph()
		self._hierarchyGraph =    Graph()
		self._objectGraph =       Graph()
		self._toplevel =          None
		self._analysisOrder =     []

	@readonly
	def Name(self) -> Nullable[str]:
		"""
		Read-only property to access the design's name (:attr:`_name`).

		:returns: The name of the design.
		"""
		return self._name

	@readonly
	def Libraries(self) -> dict[str, Library]:
		"""
		Read-only property to access the dictionary of library names and VHDL libraries (:attr:`_libraries`).

		:returns: A dictionary of library names and VHDL libraries.
		"""
		return self._libraries

	@readonly
	def Documents(self) -> list[Document]:
		"""
		Read-only property to access the list of all documents (VHDL source files) loaded for this design (:attr:`_documents`).

		:returns: A list of all documents.
		"""
		return self._documents

	@readonly
	def CompileOrderGraph(self) -> Graph:
		"""
		Read-only property to access the compile-order graph (:attr:`_compileOrderGraph`).

		Its vertices are the design's documents; an edge points from a document to a document it depends on, i.e. which
		must be compiled before (:meth:`ComputeCompileOrder`).

		:returns: Reference to the compile-order graph.
		"""
		return self._compileOrderGraph

	@readonly
	def DependencyGraph(self) -> Graph:
		"""
		Read-only property to access the dependency graph (:attr:`_dependencyGraph`).

		Its vertices are the design's documents, libraries and design units (key ``kind``,
		:class:`DependencyGraphVertexKind`), its edges the dependencies between them (key ``kind``,
		:class:`DependencyGraphEdgeKind`), e.g. a use clause or an instantiation. It also holds the edges of the compile
		order between the document vertices (kind :data:`DependencyGraphEdgeKind.CompileOrder`), which
		:meth:`ComputeCompileOrder` adds, so an export shows the compile order beside the dependencies. A consumer
		interested in one kind filters the edges by their ``kind``.

		:returns: Reference to the dependency graph.
		"""
		return self._dependencyGraph

	@readonly
	def HierarchyGraph(self) -> Graph:
		"""
		Read-only property to access the hierarchy graph (:attr:`_hierarchyGraph`).

		:returns: Reference to the hierarchy graph.
		"""
		return self._hierarchyGraph

	@readonly
	def ObjectGraph(self) -> Graph:
		"""
		Read-only property to access the object graph (:attr:`_objectGraph`).

		:returns: Reference to the object graph.
		"""
		return self._objectGraph

	@readonly
	def TopLevel(self) -> Entity:
		"""
		Read-only property to return the design's *top-level* (:attr:`_toplevel`).

		When called the first time, the hierarchy graph is checked for its root elements. When there is only one root element in the graph, a new field ``toplevel``
		is added to :attr:`_hierarchyGraph` referencing that single element. In addition, the result is cached in :attr:`_toplevel`.

		:returns:                          Reference to the design's *top-level*.
		:raises HierarchyNotComputedError: If the hierarchy graph is not yet computed from dependency graph. |br|
		                                   Call :meth:`Analyze` or :meth:`AnalyzeDependencies` before.
		:raises AmbiguousTopLevelError:    If there is more than one *top-level*.
		"""
		# Check for cached result
		if self._toplevel is not None:
			return self._toplevel

		if self._hierarchyGraph.VertexCount == 0:
			ex = HierarchyNotComputedError("Hierarchy is not yet computed from dependency graph.")
			ex.add_note("Call 'Analyze()' or 'AnalyzeDependencies()' before accessing 'TopLevel'.")
			raise ex

		roots = tuple(self._hierarchyGraph.IterateRoots())
		if len(roots) == 1:
			toplevel = roots[0]
			self._hierarchyGraph["toplevel"] = toplevel
			self._toplevel = toplevel.Value

			return toplevel.Value
		else:
			raise AmbiguousTopLevelError(
				f"Found more than one toplevel: {', '.join(str(r) for r in roots)}.",
				topLevels=tuple(root.Value for root in roots)
			)

	def LoadStdLibrary(self, vhdlVersion: VHDLVersion = VHDLVersion.VHDL2008) -> Library:
		"""
		Load the predefined VHDL library ``std`` into the design.

		This will create a virtual source code file ``std.vhdl`` and register VHDL design units of library ``std`` to that file.

		:param vhdlVersion: Optional, the VHDL version of the library's packages. Default: ``VHDLVersion.VHDL2008``.
		:returns:           The library object of library ``std``.
		:raises ValueError: If parameter 'vhdlVersion' is None.
		:raises TypeError:  If parameter 'vhdlVersion' is not of type :class:`~pyVHDLModel.VHDLVersion`.
		:raises ValueError: If parameter 'vhdlVersion' is not a supported VHDL version (VHDL-2008, VHDL-2019).
		"""
		from pyVHDLModel.STD import Std

		library = Std(vhdlVersion)

		doc = Document(Path("std.vhdl"), vhdlVersion=vhdlVersion, parent=self)
		for designUnit in library.IterateDesignUnits():
			doc._AddDesignUnit(designUnit)

		self.AddLibrary(library)

		return library

	def LoadIEEELibrary(
		self,
		vhdlVersion: VHDLVersion =          VHDLVersion.VHDL2008,
		flavor:      Nullable[IEEEFlavor] = None
	) -> Library:
		"""
		Load the predefined VHDL library ``ieee`` into the design.

		This will create a virtual source code file ``ieee.vhdl`` and register VHDL design units of library ``ieee`` to that file.

		:param vhdlVersion:             Optional, the VHDL version of the library's packages.
		                                Default: ``VHDLVersion.VHDL2008``.
		:param flavor:                  Optional, select the IEEE library flavor: IEEE, Synopsys, MentorGraphics.
		                                Default: ``None``, the IEEE flavor.
		:returns:                       The library object of library ``ieee``.
		:raises ValueError:             If parameter 'vhdlVersion' is None.
		:raises TypeError:              If parameter 'vhdlVersion' is not of type :class:`~pyVHDLModel.VHDLVersion`.
		:raises ValueError:             If parameter 'vhdlVersion' is not a supported VHDL version (VHDL-2008, VHDL-2019).
		:raises UnknownIEEEFlavorError: If the given IEEE library flavor is unknown.
		"""
		from pyVHDLModel.IEEE import Ieee

		library = Ieee(vhdlVersion, flavor)

		doc = Document(Path("ieee.vhdl"), vhdlVersion=vhdlVersion, parent=self)
		for designUnit in library.IterateDesignUnits():
			doc._AddDesignUnit(designUnit)

		self.AddLibrary(library)

		return library

	def LoadVITALPackages(self) -> Library:
		"""
		Load the predefined VITAL packages (IEEE Std 1076.4) into the design's library ``ieee``.

		The packages ``VITAL_Timing``, ``VITAL_Primitives`` and ``VITAL_Memory`` and their package bodies are added to the
		library and registered to its virtual source code file ``ieee.vhdl``, with the library's VHDL version. The flavor
		:data:`IEEEFlavor.WithVITAL <pyVHDLModel.IEEEFlavor.WithVITAL>` of :meth:`LoadIEEELibrary` does the same while
		loading the library.

		:returns:                      The library object of library ``ieee``.
		:raises LibraryNotFoundError:  If the design has no predefined library ``ieee``. |br|
		                               Call :meth:`LoadIEEELibrary` before.
		:raises IEEEFlavorChangeError: If the library has the VITAL packages already.
		"""
		from pyVHDLModel.IEEE import Ieee

		if not isinstance(library := self._libraries.get("ieee"), Ieee):
			ex = LibraryNotFoundError("Library 'ieee' not found in design.", libraryName="ieee")
			ex.add_note("Call 'LoadIEEELibrary()' before loading the VITAL packages.")
			raise ex

		document = firstValue(library._packages)._document
		for designUnit in library.LoadVITALPackages():
			document._AddDesignUnit(designUnit)

		return library

	def AddLibrary(self, library: Library) -> None:
		"""
		Add a VHDL library to the design.

		Ensure the libraries name doesn't collide with existing libraries in the design. |br|
		If ok, set the libraries parent reference to the design.

		:param library:                                Library object to loaded.
		:raises LibraryExistsInDesignError:            If the library already exists in the design.
		:raises LibraryRegisteredToForeignDesignError: If library is already used by a different design.
		"""
		libraryIdentifier = library.NormalizedIdentifier
		if libraryIdentifier in self._libraries:
			raise LibraryExistsInDesignError(f"Library '{library._identifier}' already exists in design.", library=library)

		if library._parent is not None:
			raise LibraryRegisteredToForeignDesignError(
				f"Library '{library._identifier}' already registered in design '{library.Parent}'.",
				library=library
			)

		self._libraries[libraryIdentifier] = library
		library.Parent = self

	def RemoveLibrary(self, library: Library) -> None:
		"""
		Remove a VHDL library from the design.

		The library is detached: its parent is cleared. Its design units stay design units of the library, so the library
		can be added to a design again (:meth:`AddLibrary`).

		:param library:            The VHDL library to remove.
		:raises ValueError:        If parameter 'library' is ``None``.
		:raises TypeError:         If parameter 'library' is not of type :class:`Library`.
		:raises NotAChildError:    If parameter 'library' is not a library of this design.
		:raises LibraryInUseError: If documents of this design still use the library.

		.. seealso::

		   :meth:`AddLibrary`
		      |rarr| Add a VHDL library to the design.
		   :meth:`RemoveDocument`
		      |rarr| Remove a document from the design.
		"""
		if library is None:
			raise ValueError("Parameter 'library' is None.")
		elif not isinstance(library, Library):
			ex = TypeError("Parameter 'library' is not of type 'Library'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(library)}'.")
			raise ex
		elif self._libraries.get(library._normalizedIdentifier) is not library:
			raise NotAChildError(
				f"Library '{library._identifier}' is not a library of this design.",
				element=library,
				parent=self
			)

		users = tuple(document for document in self._documents if document._library is library)
		if len(users) > 0:
			paths = "', '".join(str(document._path) for document in users)
			ex = LibraryInUseError(
				f"Library '{library._identifier}' is used by {len(users)} document(s).",
				element=library,
				users=users
			)
			ex.add_note(f"Used by: '{paths}'.")
			ex.add_note("Remove the documents from the design first.")
			raise ex

		del self._libraries[library._normalizedIdentifier]
		library._parent = None

	def GetLibrary(self, libraryName: str) -> Library:
		"""
		Return an (existing) VHDL library object of name ``libraryName``.

		If the requested VHDL library doesn't exist, a new VHDL library with that name will be created.

		:param libraryName: Name of the requested VHDL library.
		:returns:           The VHDL library object.
		"""
		libraryIdentifier = libraryName.lower()
		try:
			return self._libraries[libraryIdentifier]
		except KeyError:
			lib = Library(libraryName, parent=self)
			self._libraries[libraryIdentifier] = lib
			lib.Parent = self
			return lib

	def GetEntity(self, libraryName: str, entityName: str) -> Entity:
		"""
		Return the entity named ``entityName`` from the library named ``libraryName``.

		The lookup is case-insensitive. Nothing is created, if the library or entity doesn't exist.

		:param libraryName:           Name of the library containing the entity.
		:param entityName:            Name of the requested entity.
		:returns:                     The entity.
		:raises ValueError:           If parameter 'libraryName' is None or empty.
		:raises TypeError:            If parameter 'libraryName' is not of type :class:`str`.
		:raises ValueError:           If parameter 'entityName' is None or empty.
		:raises TypeError:            If parameter 'entityName' is not of type :class:`str`.
		:raises LibraryNotFoundError: If the library doesn't exist in the design.
		:raises EntityNotFoundError:  If the entity doesn't exist in the library.
		"""
		if libraryName is None:
			raise ValueError("Parameter 'libraryName' is None.")
		elif not isinstance(libraryName, str):
			ex = TypeError("Parameter 'libraryName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(libraryName)}'.")
			raise ex
		elif libraryName == "":
			raise ValueError("Parameter 'libraryName' is empty.")

		if entityName is None:
			raise ValueError("Parameter 'entityName' is None.")
		elif not isinstance(entityName, str):
			ex = TypeError("Parameter 'entityName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(entityName)}'.")
			raise ex
		elif entityName == "":
			raise ValueError("Parameter 'entityName' is empty.")

		libraryIdentifier = libraryName.lower()
		if libraryIdentifier not in self._libraries:
			raise LibraryNotFoundError(f"Library '{libraryName}' not found in design.", libraryName=libraryName)

		library =          self._libraries[libraryIdentifier]
		entityIdentifier = entityName.lower()
		if entityIdentifier not in library._entities:
			raise EntityNotFoundError(
				f"Entity '{entityName}' not found in library '{libraryName}'.",
				entityName=entityName,
				libraryName=libraryName
			)

		return library._entities[entityIdentifier]

	def SearchEntity(self, entityName: str) -> tuple[Entity, ...]:
		"""
		Return all entities named ``entityName`` from the libraries of the design.

		The search is case-insensitive. Each entity references its library by
		:attr:`~pyVHDLModel.DesignUnit.DesignUnit.Library`.

		:param entityName:  Name of the searched entity.
		:returns:           A tuple containing the entities, in the order of the design's libraries; empty, if no library
		                    contains one.
		:raises ValueError: If parameter 'entityName' is None or empty.
		:raises TypeError:  If parameter 'entityName' is not of type :class:`str`.
		"""
		if entityName is None:
			raise ValueError("Parameter 'entityName' is None.")
		elif not isinstance(entityName, str):
			ex = TypeError("Parameter 'entityName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(entityName)}'.")
			raise ex
		elif entityName == "":
			raise ValueError("Parameter 'entityName' is empty.")

		entityIdentifier = entityName.lower()
		return tuple(
			library._entities[entityIdentifier]
			for library in self._libraries.values()
			if entityIdentifier in library._entities
		)

	def GetPackage(self, libraryName: str, packageName: str) -> Package:
		"""
		Return the package named ``packageName`` from the library named ``libraryName``.

		The lookup is case-insensitive. Nothing is created, if the library or package doesn't exist.

		:param libraryName:           Name of the library containing the package.
		:param packageName:           Name of the requested package.
		:returns:                     The package.
		:raises ValueError:           If parameter 'libraryName' is None or empty.
		:raises TypeError:            If parameter 'libraryName' is not of type :class:`str`.
		:raises ValueError:           If parameter 'packageName' is None or empty.
		:raises TypeError:            If parameter 'packageName' is not of type :class:`str`.
		:raises LibraryNotFoundError: If the library doesn't exist in the design.
		:raises PackageNotFoundError: If the package doesn't exist in the library.
		"""
		if libraryName is None:
			raise ValueError("Parameter 'libraryName' is None.")
		elif not isinstance(libraryName, str):
			ex = TypeError("Parameter 'libraryName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(libraryName)}'.")
			raise ex
		elif libraryName == "":
			raise ValueError("Parameter 'libraryName' is empty.")

		if packageName is None:
			raise ValueError("Parameter 'packageName' is None.")
		elif not isinstance(packageName, str):
			ex = TypeError("Parameter 'packageName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(packageName)}'.")
			raise ex
		elif packageName == "":
			raise ValueError("Parameter 'packageName' is empty.")

		libraryIdentifier = libraryName.lower()
		if libraryIdentifier not in self._libraries:
			raise LibraryNotFoundError(f"Library '{libraryName}' not found in design.", libraryName=libraryName)

		library =           self._libraries[libraryIdentifier]
		packageIdentifier = packageName.lower()
		if packageIdentifier not in library._packages:
			raise PackageNotFoundError(
				f"Package '{packageName}' not found in library '{libraryName}'.",
				packageName=packageName,
				libraryName=libraryName
			)

		return library._packages[packageIdentifier]

	def SearchPackage(self, packageName: str) -> tuple[Package, ...]:
		"""
		Return all packages named ``packageName`` from the libraries of the design.

		The search is case-insensitive. Each package references its library by
		:attr:`~pyVHDLModel.DesignUnit.DesignUnit.Library`.

		:param packageName: Name of the searched package.
		:returns:           A tuple containing the packages, in the order of the design's libraries; empty, if no library
		                    contains one.
		:raises ValueError: If parameter 'packageName' is None or empty.
		:raises TypeError:  If parameter 'packageName' is not of type :class:`str`.
		"""
		if packageName is None:
			raise ValueError("Parameter 'packageName' is None.")
		elif not isinstance(packageName, str):
			ex = TypeError("Parameter 'packageName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(packageName)}'.")
			raise ex
		elif packageName == "":
			raise ValueError("Parameter 'packageName' is empty.")

		packageIdentifier = packageName.lower()
		return tuple(
			library._packages[packageIdentifier]
			for library in self._libraries.values()
			if packageIdentifier in library._packages
		)

	def GetConfiguration(self, libraryName: str, configurationName: str) -> Configuration:
		"""
		Return the configuration named ``configurationName`` from the library named ``libraryName``.

		The lookup is case-insensitive. Nothing is created, if the library or configuration doesn't exist.

		:param libraryName:                 Name of the library containing the configuration.
		:param configurationName:           Name of the requested configuration.
		:returns:                           The configuration.
		:raises ValueError:                 If parameter 'libraryName' is None or empty.
		:raises TypeError:                  If parameter 'libraryName' is not of type :class:`str`.
		:raises ValueError:                 If parameter 'configurationName' is None or empty.
		:raises TypeError:                  If parameter 'configurationName' is not of type :class:`str`.
		:raises LibraryNotFoundError:       If the library doesn't exist in the design.
		:raises ConfigurationNotFoundError: If the configuration doesn't exist in the library.
		"""
		if libraryName is None:
			raise ValueError("Parameter 'libraryName' is None.")
		elif not isinstance(libraryName, str):
			ex = TypeError("Parameter 'libraryName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(libraryName)}'.")
			raise ex
		elif libraryName == "":
			raise ValueError("Parameter 'libraryName' is empty.")

		if configurationName is None:
			raise ValueError("Parameter 'configurationName' is None.")
		elif not isinstance(configurationName, str):
			ex = TypeError("Parameter 'configurationName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(configurationName)}'.")
			raise ex
		elif configurationName == "":
			raise ValueError("Parameter 'configurationName' is empty.")

		libraryIdentifier = libraryName.lower()
		if libraryIdentifier not in self._libraries:
			raise LibraryNotFoundError(f"Library '{libraryName}' not found in design.", libraryName=libraryName)

		library =                 self._libraries[libraryIdentifier]
		configurationIdentifier = configurationName.lower()
		if configurationIdentifier not in library._configurations:
			raise ConfigurationNotFoundError(
				f"Configuration '{configurationName}' not found in library '{libraryName}'.",
				configurationName=configurationName,
				libraryName=libraryName
			)

		return library._configurations[configurationIdentifier]

	def SearchConfiguration(self, configurationName: str) -> tuple[Configuration, ...]:
		"""
		Return all configurations named ``configurationName`` from the libraries of the design.

		The search is case-insensitive. Each configuration references its library by
		:attr:`~pyVHDLModel.DesignUnit.DesignUnit.Library`.

		:param configurationName: Name of the searched configuration.
		:returns:                 A tuple containing the configurations, in the order of the design's libraries; empty, if
		                          no library contains one.
		:raises ValueError:       If parameter 'configurationName' is None or empty.
		:raises TypeError:        If parameter 'configurationName' is not of type :class:`str`.
		"""
		if configurationName is None:
			raise ValueError("Parameter 'configurationName' is None.")
		elif not isinstance(configurationName, str):
			ex = TypeError("Parameter 'configurationName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(configurationName)}'.")
			raise ex
		elif configurationName == "":
			raise ValueError("Parameter 'configurationName' is empty.")

		configurationIdentifier = configurationName.lower()
		return tuple(
			library._configurations[configurationIdentifier]
			for library in self._libraries.values()
			if configurationIdentifier in library._configurations
		)

	def GetContext(self, libraryName: str, contextName: str) -> Context:
		"""
		Return the context named ``contextName`` from the library named ``libraryName``.

		The lookup is case-insensitive. Nothing is created, if the library or context doesn't exist.

		:param libraryName:           Name of the library containing the context.
		:param contextName:           Name of the requested context.
		:returns:                     The context.
		:raises ValueError:           If parameter 'libraryName' is None or empty.
		:raises TypeError:            If parameter 'libraryName' is not of type :class:`str`.
		:raises ValueError:           If parameter 'contextName' is None or empty.
		:raises TypeError:            If parameter 'contextName' is not of type :class:`str`.
		:raises LibraryNotFoundError: If the library doesn't exist in the design.
		:raises ContextNotFoundError: If the context doesn't exist in the library.
		"""
		if libraryName is None:
			raise ValueError("Parameter 'libraryName' is None.")
		elif not isinstance(libraryName, str):
			ex = TypeError("Parameter 'libraryName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(libraryName)}'.")
			raise ex
		elif libraryName == "":
			raise ValueError("Parameter 'libraryName' is empty.")

		if contextName is None:
			raise ValueError("Parameter 'contextName' is None.")
		elif not isinstance(contextName, str):
			ex = TypeError("Parameter 'contextName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(contextName)}'.")
			raise ex
		elif contextName == "":
			raise ValueError("Parameter 'contextName' is empty.")

		libraryIdentifier = libraryName.lower()
		if libraryIdentifier not in self._libraries:
			raise LibraryNotFoundError(f"Library '{libraryName}' not found in design.", libraryName=libraryName)

		library =           self._libraries[libraryIdentifier]
		contextIdentifier = contextName.lower()
		if contextIdentifier not in library._contexts:
			raise ContextNotFoundError(
				f"Context '{contextName}' not found in library '{libraryName}'.",
				contextName=contextName,
				libraryName=libraryName
			)

		return library._contexts[contextIdentifier]

	def SearchContext(self, contextName: str) -> tuple[Context, ...]:
		"""
		Return all contexts named ``contextName`` from the libraries of the design.

		The search is case-insensitive. Each context references its library by
		:attr:`~pyVHDLModel.DesignUnit.DesignUnit.Library`.

		:param contextName: Name of the searched context.
		:returns:           A tuple containing the contexts, in the order of the design's libraries; empty, if no library
		                    contains one.
		:raises ValueError: If parameter 'contextName' is None or empty.
		:raises TypeError:  If parameter 'contextName' is not of type :class:`str`.
		"""
		if contextName is None:
			raise ValueError("Parameter 'contextName' is None.")
		elif not isinstance(contextName, str):
			ex = TypeError("Parameter 'contextName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(contextName)}'.")
			raise ex
		elif contextName == "":
			raise ValueError("Parameter 'contextName' is empty.")

		contextIdentifier = contextName.lower()
		return tuple(
			library._contexts[contextIdentifier]
			for library in self._libraries.values()
			if contextIdentifier in library._contexts
		)

	# TODO: allow overloaded parameter library to be str?
	def AddDocument(self, document: Document, library: Library) -> None:
		"""
		Add a document (VHDL source file) to the design and register all embedded design units to the given VHDL library.

		All checks are done, before the design, the document or the library is changed.

		.. rubric:: Algorithm

		1. Check the document isn't a document of a design, and the design contains no document of the same path.
		2. Check none of the document's entities, architectures, packages, package bodies, configurations and contexts
		   exists in the library.
		3. Add the document to the design and set the document's library.
		4. Add the document's entities, architectures, packages, package bodies, configurations and contexts to the
		   library and update their library membership.

		:param document:                           The VHDL source code file.
		:param library:                            The VHDL library used to register the embedded design units to.
		:raises ValueError:                        If parameter 'document' is ``None``.
		:raises TypeError:                         If parameter 'document' is not of type :class:`Document`.
		:raises AlreadyInDesignError:              If parameter 'document' is already a document of a design.
		:raises DuplicateDocumentError:            If the design already contains a document of the same path.
		:raises ValueError:                        If parameter 'library' is ``None``.
		:raises TypeError:                         If parameter 'library' is not of type :class:`Library`.
		:raises LibraryNotRegisteredError:         If the given VHDL library is not a library in the design.
		:raises EntityExistsInLibraryError:        If the processed entity's name is already existing in the VHDL library.
		:raises ArchitectureExistsInLibraryError:  If the processed architecture's name is already existing in the VHDL library.
		:raises PackageExistsInLibraryError:       If the processed package's name is already existing in the VHDL library.
		:raises PackageBodyExistsError:            If the processed package body's name is already existing in the VHDL library.
		:raises ConfigurationExistsInLibraryError: If the processed configuration's name is already existing in the VHDL library.
		:raises ContextExistsInLibraryError:       If the processed context's name is already existing in the VHDL library.

		.. seealso::

		   :meth:`RemoveDocument`
		      |rarr| Remove a document from the design.
		"""
		if document is None:
			raise ValueError("Parameter 'document' is None.")
		elif not isinstance(document, Document):
			ex = TypeError("Parameter 'document' is not of type 'Document'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(document)}'.")
			raise ex
		elif isinstance(document._parent, Design) and document._parent._documentsByPath.get(document._path) is document:
			ex = AlreadyInDesignError(
				f"Document '{document._path}' is already a document of a design.",
				element=document,
				parent=document._parent
			)
			ex.add_note("Remove it from its design first.")
			raise ex

		if (existing := self._documentsByPath.get(document._path)) is not None:
			raise DuplicateDocumentError(
				f"Design already contains a document of path '{document._path}'.",
				path=document._path,
				parent=self,
				element=document,
				existing=existing
			)

		if library is None:
			raise ValueError("Parameter 'library' is None.")
		elif not isinstance(library, Library):
			ex = TypeError("Parameter 'library' is not of type 'Library'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(library)}'.")
			raise ex
		elif self._libraries.get(library._normalizedIdentifier) is not library:
			raise LibraryNotRegisteredError(
				f"Library '{library._identifier}' is not registered in the design.",
				library=library
			)

		for entityIdentifier, entity in document._entities.items():
			if entityIdentifier in library._entities:
				raise EntityExistsInLibraryError(
					f"Entity '{entity._identifier}' already exists in library '{library._identifier}'.",
					entity=entity,
					library=library
				)

		for entityIdentifier, architectures in document._architectures.items():
			architecturesPerEntity = library._architectures.get(entityIdentifier, {})
			for architectureIdentifier, architecture in architectures.items():
				if architectureIdentifier in architecturesPerEntity:
					raise ArchitectureExistsInLibraryError(
						f"Architecture '{architecture._identifier}' for entity '{architecture._entity._name._identifier}' already "
						f"exists in library '{library._identifier}'.",
						architecture=architecture,
						library=library
					)

		for packageIdentifier, package in document._packages.items():
			if packageIdentifier in library._packages:
				raise PackageExistsInLibraryError(
					f"Package '{package._identifier}' already exists in library '{library._identifier}'.",
					package=package,
					library=library
				)

		for packageBodyIdentifier, packageBody in document._packageBodies.items():
			if packageBodyIdentifier in library._packageBodies:
				raise PackageBodyExistsError(
					f"Package body '{packageBody._identifier}' already exists in library '{library._identifier}'.",
					packageBody=packageBody,
					library=library
				)

		for configurationIdentifier, configuration in document._configurations.items():
			if configurationIdentifier in library._configurations:
				raise ConfigurationExistsInLibraryError(
					f"Configuration '{configuration._identifier}' already exists in library '{library._identifier}'.",
					configuration=configuration,
					library=library
				)

		for contextIdentifier, context in document._contexts.items():
			if contextIdentifier in library._contexts:
				raise ContextExistsInLibraryError(
					f"Context '{context._identifier}' already exists in library '{library._identifier}'.",
					context=context,
					library=library
				)

		self._documents.append(document)
		self._documentsByPath[document._path] = document
		document.Parent = self
		document._library = library

		for entityIdentifier, entity in document._entities.items():
			library._entities[entityIdentifier] = entity
			entity.Library = library

		for entityIdentifier, architectures in document._architectures.items():
			if (architecturesPerEntity := library._architectures.get(entityIdentifier)) is None:
				library._architectures[entityIdentifier] = architecturesPerEntity = {}

			for architectureIdentifier, architecture in architectures.items():
				architecturesPerEntity[architectureIdentifier] = architecture
				architecture.Library = library

		for packageIdentifier, package in document._packages.items():
			library._packages[packageIdentifier] = package
			package.Library = library

		for packageBodyIdentifier, packageBody in document._packageBodies.items():
			library._packageBodies[packageBodyIdentifier] = packageBody
			packageBody.Library = library

		for configurationIdentifier, configuration in document._configurations.items():
			library._configurations[configurationIdentifier] = configuration
			configuration.Library = library

		for contextIdentifier, context in document._contexts.items():
			library._contexts[contextIdentifier] = context
			context.Library = library

	def RemoveDocument(self, document: Document) -> None:
		"""
		Remove a document (VHDL source file) from the design.

		The document is detached: its parent and library are cleared. Its entities, architectures, packages, package bodies,
		configurations and contexts leave the library, and their parent is cleared. The design units stay design units of
		the document, so the document can be added to a design again.

		:param document:        The VHDL source code file.
		:raises ValueError:     If parameter 'document' is ``None``.
		:raises TypeError:      If parameter 'document' is not of type :class:`Document`.
		:raises NotAChildError: If parameter 'document' is not a document of this design.

		.. seealso::

		   :meth:`AddDocument`
		      |rarr| Add a document to the design.
		"""
		if document is None:
			raise ValueError("Parameter 'document' is None.")
		elif not isinstance(document, Document):
			ex = TypeError("Parameter 'document' is not of type 'Document'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(document)}'.")
			raise ex

		if self._documentsByPath.get(document._path) is not document:
			raise NotAChildError(
				f"Document '{document._path}' is not a document of this design.",
				element=document,
				parent=self
			)

		library = document._library
		for entityIdentifier, entity in document._entities.items():
			del library._entities[entityIdentifier]
			entity._parent = None

		for entityIdentifier, architectures in document._architectures.items():
			architecturesPerEntity = library._architectures[entityIdentifier]
			for architectureIdentifier, architecture in architectures.items():
				del architecturesPerEntity[architectureIdentifier]
				architecture._parent = None

			if len(architecturesPerEntity) == 0:
				del library._architectures[entityIdentifier]

		for packageIdentifier, package in document._packages.items():
			del library._packages[packageIdentifier]
			package._parent = None

		for packageBodyIdentifier, packageBody in document._packageBodies.items():
			del library._packageBodies[packageBodyIdentifier]
			packageBody._parent = None

		for configurationIdentifier, configuration in document._configurations.items():
			del library._configurations[configurationIdentifier]
			configuration._parent = None

		for contextIdentifier, context in document._contexts.items():
			del library._contexts[contextIdentifier]
			context._parent = None

		for index, item in enumerate(self._documents):
			if item is document:
				del self._documents[index]
				break
		del self._documentsByPath[document._path]
		document._parent = None
		document._library = None

	def IterateDesignUnits(self, filter: DesignUnitKind = DesignUnitKind.All) -> Generator[DesignUnit, None, None]:
		"""
		Iterate all design units in the design.

		A union of :class:`~pyVHDLModel.DesignUnitKind` values can be given to filter the returned result for suitable
		design units.

		.. rubric:: Algorithm

		1. Iterate all VHDL libraries.

		   1. Iterate all contexts in that library.
		   2. Iterate all packages in that library.
		   3. Iterate all package bodies in that library.
		   4. Iterate all entites in that library.
		   5. Iterate all architectures in that library.
		   6. Iterate all configurations in that library.

		:param filter: Optional, an enumeration with possibly multiple flags to filter the returned design units.
		               Default: ``DesignUnitKind.All``.
		:returns:      A generator to iterate all matched design units in the design.

		.. seealso::

		   :meth:`pyVHDLModel.Library.IterateDesignUnits`
		     Iterate all design units in the library.
		   :meth:`pyVHDLModel.Document.IterateDesignUnits`
		     Iterate all design units in the document.
		"""
		for library in self._libraries.values():
			yield from library.IterateDesignUnits(filter)

	def Analyze(self) -> None:
		"""
		Analyze the whole design.

		The analysis can be repeated, e.g. after the design was changed: the previous analysis is reset first.

		.. rubric:: Algorithm

		1. Reset a previous analysis. |br|
		   |rarr| :meth:`ResetAnalysis`
		2. Check the VHDL versions of the documents against the predefined library ``std``. |br|
		   |rarr| :meth:`CheckVHDLVersions`
		3. Analyze dependencies of design units. |br|
		   This will also yield the design hierarchy and the compiler order.
		4. Analyze the types and objects of the design. |br|
		   |rarr| :meth:`AnalyzeObjects`
		5. Analyze the statements of the design. |br|
		   |rarr| :meth:`AnalyzeStatements`

		A design, which can't be resolved completely, reports what is missing as critical warnings: the analysis isn't
		aborted, but the model isn't silently incomplete either. Collect them with a
		:class:`~pyTooling.Warning.WarningCollector`.

		.. seealso::

		   :meth:`ResetAnalysis`
		     Reset everything an analysis derived.

		   :meth:`AnalyzeDependencies`
		     Analyze the dependencies of design units.

		   :meth:`AnalyzeObjects`
		     Analyze the types and objects of the design.

		   :meth:`AnalyzeStatements`
		     Analyze the statements of the design.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		:raises UnhandledCriticalWarningError: If a type mark can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the name of an alias can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If an incomplete type has no full type declaration, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.IncompleteTypeWarning`.
		:raises UnhandledCriticalWarningError: If a resolution function name or a record element of a record resolution
		                                       can't be resolved, and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects the :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If the generic map aspect of a package instantiation doesn't fit the generics
		                                       of its uninstantiated package, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.GenericMapWarning`.
		:raises UnhandledCriticalWarningError: If a document's VHDL version differs from the one of the predefined
		                                       library ``std``, and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects the :exc:`~pyVHDLModel.Warning.VHDLVersionWarning`.
		:raises UnhandledCriticalWarningError: If a deferred constant has no full declaration, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DeferredConstantWarning`.
		:raises UnhandledCriticalWarningError: If documents depend on each other in a cycle, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.CompileOrderCycleWarning`.
		:raises UnhandledCriticalWarningError: If design units depend on each other in a cycle, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DesignUnitCycleWarning`.
		:raises UnhandledCriticalWarningError: If a design unit references a primary unit declared after it in the same
		                                       document, and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DesignUnitOrderWarning`.
		:raises UnhandledCriticalWarningError: If the loop label of a next or exit statement doesn't denote an enclosing
		                                       loop statement, or a next or exit statement without loop label isn't
		                                       inside a loop statement, and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects the :exc:`~pyVHDLModel.Warning.LoopControlWarning`.
		"""
		self.ResetAnalysis()
		self.CheckVHDLVersions()
		self.AnalyzeDependencies()
		self.AnalyzeObjects()
		self.AnalyzeStatements()

	def CheckVHDLVersions(self) -> None:
		"""
		Check the VHDL version of each document against the VHDL version of the predefined library ``std``.

		Documents of different VHDL versions aren't analyzed together: the predefined libraries declare the declarations
		of one VHDL version, e.g. a file type of a VHDL-2019 document declares operations using ``std.standard``'s
		``file_origin_kind``, which the VHDL-2008 library ``std`` doesn't declare. A design without the predefined library
		``std`` (:attr:`Library.IsPredefined`) isn't checked.

		:raises UnhandledCriticalWarningError: If a document's VHDL version differs from the one of the predefined
		                                       library ``std``, and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects the :exc:`~pyVHDLModel.Warning.VHDLVersionWarning`.
		"""
		if (std := self._libraries.get("std")) is None or not std.IsPredefined:
			return

		for document in self._documents:
			if document._vhdlVersion is not std._vhdlVersion:
				warning = VHDLVersionWarning(
					f"Document '{document._path}' has VHDL version {document._vhdlVersion}, the predefined library 'std' "
					f"{std._vhdlVersion}.",
					document=document,
					library=std
				)
				warning.add_note("Load the predefined libraries with the VHDL version of the documents.")
				WarningCollector.Raise(warning)

	def ResetAnalysis(self) -> None:
		"""
		Reset everything an analysis (:meth:`Analyze`) derived, so the design can be analyzed again.

		Everything built by the user is kept: libraries, documents, design units, declarations and the declarations in
		namespaces. Lookup tables built by indexing (e.g. :meth:`IndexPackages`) are kept too, as indexing again yields
		the same lookup tables. Resetting a design, which wasn't analyzed, changes nothing.

		.. rubric:: Algorithm

		1. Delete the dependency, compile-order, hierarchy and object graph (:meth:`~pyTooling.Graph.Graph.Delete`), so
		   their vertices and edges are freed at once, replace them by empty graphs, and forget the top-level and the
		   order of analysis of the design units.
		2. Clear the references to vertices of all libraries, documents and design units.
		3. Clear the references of all design units: referenced libraries, packages and contexts, the symbols of library
		   clauses, use clauses and context references, and the items imported into namespaces. Use clauses in declarative
		   regions nested in a design unit are cleared too, as are the references of type marks and alias names
		   (:meth:`ResolveTypeMarks`), of resolution function names (:meth:`ResolveResolutionFunctions`) and the base types
		   of subtypes; a subtype of a predefined library (:attr:`Library.IsPredefined`) keeps its base type. The implicit
		   operations are removed from the namespaces (:meth:`IndexImplicitOperations`); a type, which isn't predefined,
		   creates them again on the next access. The next and exit statements of processes and subprograms are unlinked
		   from their loop statements (:meth:`LinkLoopControlStatements`).
		4. Unlink architectures from entities and package bodies from packages: an entity's architectures, a package's
		   body, the symbols referencing the entity or package, and the link to the parent namespace. Unlink deferred
		   constants from their full declarations.
		5. Unlink package instantiations from their generic package: the symbol, the package body, the components copied
		   from it, the copies of its generics and declarations (:attr:`PackageInstantiation.Copies
		   <pyVHDLModel.Instantiation.PackageInstantiation.Copies>`), the actuals of the generics and the references of the
		   actuals' symbols.
		6. Unbind all components: their entity and blackbox state.
		7. Clear the symbols of entity and component instantiations.
		"""
		self._dependencyGraph.Delete()
		self._compileOrderGraph.Delete()
		self._hierarchyGraph.Delete()
		self._objectGraph.Delete()

		self._dependencyGraph =   Graph()
		self._compileOrderGraph = Graph()
		self._hierarchyGraph =    Graph()
		self._objectGraph =       Graph()
		self._toplevel =          None
		self._analysisOrder =     []

		for library in self._libraries.values():
			library._dependencyVertex = None

		for document in self._documents:
			document._dependencyVertex =   None
			document._compileOrderVertex = None

		for designUnit in self.IterateDesignUnits():
			designUnit._dependencyVertex = None
			designUnit._hierarchyVertex =  None
			designUnit._referencedLibraries.clear()
			designUnit._referencedPackages.clear()
			designUnit._referencedContexts.clear()
			references = (*designUnit._libraryReferences, *designUnit._packageReferences, *designUnit._contextReferences)
			for reference in references:
				for symbol in reference._symbols:
					symbol._reference = None

		for designUnit in self.IterateDesignUnits(DesignUnitKind.WithContext):
			designUnit._namespace.ClearImports()

		for context in self.IterateDesignUnits(DesignUnitKind.Context):
			context._namespace.ClearImports()

		for designUnit in self.IterateDesignUnits(DesignUnitKind.WithDeclaredItems):
			for region in designUnit.IterateDeclarationRegions():
				region._namespace.ClearImports()
				region._namespace.ClearImplicitOperations()
				for item in region._Declarations():
					item.ResetReferences(designUnit, region)

				if isinstance(region, SequentialStatementsMixin):
					for statement in region.IterateLoopControlStatements():
						statement._loop = None
						if statement._loopReference is not None:
							statement._loopReference._reference = None

		for entity in self.IterateDesignUnits(DesignUnitKind.Entity):  # type: Entity
			for architecture in entity._architectures.values():
				architecture._namespace.ParentNamespace = None

			entity._architectures.clear()

		for architecture in self.IterateDesignUnits(DesignUnitKind.Architecture):  # type: Architecture
			architecture._entity._reference = None
			architecture._namespace.ParentNamespace = None
			for instance in architecture.IterateInstantiations():
				if isinstance(instance, EntityInstantiation):
					instance._entity._reference = None
				elif isinstance(instance, ComponentInstantiation):
					instance._component._reference = None

		for package in self.IterateDesignUnits(DesignUnitKind.Package):  # type: Package
			for deferredConstant in package._deferredConstants.values():
				deferredConstant._constantReference = None

			if package._packageBody is not None:
				package._packageBody._namespace.ParentNamespace = None
				package._packageBody = None

			if isinstance(package, PackageInstantiation):
				package.ResetReferences(package, package)
				package._packageReference._reference = None
				package._components.clear()
				package._copies.clear()

		for packageBody in self.IterateDesignUnits(DesignUnitKind.PackageBody):  # type: PackageBody
			packageBody._package._reference = None
			packageBody._namespace.ParentNamespace = None

		for _, _, component in self._IterateComponents():
			component._entity =           None
			component._isBlackbox =       None
			component._dependencyVertex = None

	def AnalyzeDependencies(self) -> None:
		"""
		Analyze the dependencies of design units.

		.. rubric:: Algorithm

		1. Create all vertices of the dependency graph by iterating all design units in all libraries. |br|
		   |rarr| :meth:`CreateDependencyGraph`
		2. Create the compile order graph. |br|
		   |rarr| :meth:`CreateCompileOrderGraph`
		3. Index all packages. |br|
		   |rarr| :meth:`IndexPackages`
		4. Index all entities. |br|
		   |rarr| :meth:`IndexEntities`
		5. Link all architectures. |br|
		   |rarr| :meth:`LinkArchitectures`
		6. Index all architectures. |br|
		   |rarr| :meth:`IndexArchitectures`
		7. Link all package bodies. |br|
		   |rarr| :meth:`LinkPackageBodies`
		8. Index all package bodies. |br|
		   |rarr| :meth:`IndexPackageBodies`
		9. Link all deferred constants to their full declarations. |br|
		   |rarr| :meth:`LinkDeferredConstants`
		10. Link all package instances. |br|
		    |rarr| :meth:`LinkPackageInstances`
		11. Link all contexts. |br|
		    |rarr| :meth:`LinkContexts`
		12. Link all library references. |br|
		    |rarr| :meth:`LinkLibraryReferences`
		13. Link all package references. |br|
		    |rarr| :meth:`LinkPackageReferences`
		14. Link all context references. |br|
		    |rarr| :meth:`LinkContextReferences`
		15. Link all components. |br|
		    |rarr| :meth:`LinkComponents`
		16. Link all instantiations. |br|
		    |rarr| :meth:`LinkInstantiations`
		17. Create the hierarchy graph. |br|
		    |rarr| :meth:`CreateHierarchyGraph`
		18. Compute the compile order. |br|
		    |rarr| :meth:`ComputeCompileOrder`

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		:raises UnhandledCriticalWarningError: If a deferred constant has no full declaration, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DeferredConstantWarning`.
		:raises UnhandledCriticalWarningError: If documents depend on each other in a cycle, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.CompileOrderCycleWarning`.
		:raises UnhandledCriticalWarningError: If design units depend on each other in a cycle, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DesignUnitCycleWarning`.
		:raises UnhandledCriticalWarningError: If a design unit references a primary unit declared after it in the same
		                                       document, and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DesignUnitOrderWarning`.
		"""
		self.CreateDependencyGraph()
		self.CreateCompileOrderGraph()

		self.IndexPackages()
		self.IndexEntities()

		self.LinkArchitectures()
		self.IndexArchitectures()
		self.LinkPackageBodies()
		self.IndexPackageBodies()
		self.LinkDeferredConstants()
		self.LinkPackageInstances()
		self.LinkContexts()
		self.LinkLibraryReferences()
		self.LinkPackageReferences()
		self.LinkContextReferences()

		self.LinkComponents()
		self.LinkInstantiations()
		self.CreateHierarchyGraph()
		self.ComputeCompileOrder()

	def CreateDependencyGraph(self) -> None:
		"""
		Create all vertices of the dependency graph by iterating all design units in all libraries.

		This method will purely create a sea of vertices without any linking between vertices. The edges will be created later by other methods. |br|
		See :meth:`AnalyzeDependencies` for these methods and their algorithmic order. Documents get their vertices from
		:meth:`CreateCompileOrderGraph`, components from :meth:`LinkComponents`.

		Each vertex has the following properties:

		* The vertex' ID is the design unit's identifier.
		* The vertex' value references the design unit.
		* A key-value-pair called ``kind`` denotes the vertex's kind as an enumeration value of type :class:`DependencyGraphVertexKind`.
		* A key-value-pair called ``predefined`` denotes if the referenced library or design unit belongs to a VHDL
		  predefined library (``std`` or ``ieee``, IEEE Std 1076-2008, 16) by its name, also if read from source files.

		.. rubric:: Algorithm

		1. Iterate all libraries in the design.

		   * Create a vertex for that library and reference the library by the vertex' value field. |br|
		     In return, set the library's :attr:`~pyVHDLModel.Library._dependencyVertex` field to reference the created vertex.

		   1. Iterate all contexts in that library.

		      * Create a vertex for that context and reference the context by the vertex' value field. |br|
		        In return, set the context's :attr:`~pyVHDLModel.DesignUnit.Context._dependencyVertex` field to reference the created vertex.

		   2. Iterate all packages in that library.

		      * Create a vertex for that package and reference the package by the vertex' value field. |br|
		        In return, set the package's :attr:`~pyVHDLModel.DesignUnit.Package._dependencyVertex` field to reference the created vertex.

		   3. Iterate all package bodies in that library.

		      * Create a vertex for that package body and reference the package body by the vertex' value field. |br|
		        In return, set the package body's :attr:`~pyVHDLModel.DesignUnit.PackageBody._dependencyVertex` field to reference the created vertex.

		   4. Iterate all entities in that library.

		      * Create a vertex for that entity and reference the entity by the vertex' value field. |br|
		        In return, set the entity's :attr:`~pyVHDLModel.DesignUnit.Entity._dependencyVertex` field to reference the created vertex.

		   5. Iterate all architectures in that library.

		      * Create a vertex for that architecture and reference the architecture by the vertex' value field. |br|
		        In return, set the architecture's :attr:`~pyVHDLModel.DesignUnit.Architecture._dependencyVertex` field to reference the created vertex.

		   6. Iterate all configurations in that library.

		      * Create a vertex for that configuration and reference the configuration by the vertex' value field. |br|
		        In return, set the configuration's :attr:`~pyVHDLModel.DesignUnit.Configuration._dependencyVertex` field to reference the created vertex.
		"""
		predefinedLibraries = ("std", "ieee")

		for libraryIdentifier, library in self._libraries.items():
			predefined = libraryIdentifier in predefinedLibraries

			dependencyVertex = Vertex(
				vertexID=f"{libraryIdentifier}",
				value=library,
				graph=self._dependencyGraph
			)
			dependencyVertex["kind"] =       DependencyGraphVertexKind.Library
			dependencyVertex["predefined"] = predefined
			library._dependencyVertex =      dependencyVertex

			for contextIdentifier, context in library._contexts.items():
				dependencyVertex = Vertex(
					vertexID=f"{libraryIdentifier}.{contextIdentifier}",
					value=context,
					graph=self._dependencyGraph
				)
				dependencyVertex["kind"] =       DependencyGraphVertexKind.Context
				dependencyVertex["predefined"] = predefined
				context._dependencyVertex =      dependencyVertex

			for packageIdentifier, package in library._packages.items():
				dependencyVertex = Vertex(
					vertexID=f"{libraryIdentifier}.{packageIdentifier}",
					value=package,
					graph=self._dependencyGraph
				)
				dependencyVertex["kind"] =       DependencyGraphVertexKind.Package
				dependencyVertex["predefined"] = predefined
				package._dependencyVertex =      dependencyVertex

			for packageBodyIdentifier, packageBody in library._packageBodies.items():
				dependencyVertex = Vertex(
					vertexID=f"{libraryIdentifier}.{packageBodyIdentifier}(body)",
					value=packageBody,
					graph=self._dependencyGraph
				)
				dependencyVertex["kind"] =       DependencyGraphVertexKind.PackageBody
				dependencyVertex["predefined"] = predefined
				packageBody._dependencyVertex =  dependencyVertex

			for entityIdentifier, entity in library._entities.items():
				dependencyVertex = Vertex(
					vertexID=f"{libraryIdentifier}.{entityIdentifier}",
					value=entity,
					graph=self._dependencyGraph
				)
				dependencyVertex["kind"] =       DependencyGraphVertexKind.Entity
				dependencyVertex["predefined"] = predefined
				entity._dependencyVertex =       dependencyVertex

			for entityIdentifier, architectures in library._architectures.items():
				for architectureIdentifier, architecture in architectures.items():
					dependencyVertex = Vertex(
						vertexID=f"{libraryIdentifier}.{entityIdentifier}({architectureIdentifier})",
						value=architecture,
						graph=self._dependencyGraph
					)
					dependencyVertex["kind"] =       DependencyGraphVertexKind.Architecture
					dependencyVertex["predefined"] = predefined
					architecture._dependencyVertex = dependencyVertex

			for configurationIdentifier, configuration in library._configurations.items():
				dependencyVertex = Vertex(
					vertexID=f"{libraryIdentifier}.{configurationIdentifier}",
					value=configuration,
					graph=self._dependencyGraph
				)
				dependencyVertex["kind"] =        DependencyGraphVertexKind.Configuration
				dependencyVertex["predefined"] =  predefined
				configuration._dependencyVertex = dependencyVertex

	def CreateCompileOrderGraph(self) -> None:
		"""
		Create a compile-order graph with bidirectional references to the dependency graph.

		Add vertices representing a document (VHDL source file) to the dependency graph. Each "document" vertex in dependency graph is copied into the compile-order
		graph and bidirectionally referenced.

		In addition, each vertex of a corresponding design unit in a document is linked to the vertex representing that document to express the design unit in
		document relationship.

		Each added vertex has the following properties:

		* The vertex' ID is the document's filename.
		* The vertex' value references the document.
		* A key-value-pair called ``kind`` denotes the vertex's kind as an enumeration value of type :class:`DependencyGraphVertexKind`.
		* A key-value-pair called ``predefined`` does not exist.

		.. rubric:: Algorithm

		1. Iterate all documents in the design.

		   * Create a vertex for that document with the document's path as vertex ID and reference the document by the
		     vertex' value field. |br|
		     In return, set the documents's :attr:`~pyVHDLModel.Document._dependencyVertex` field to reference the created vertex.
		   * Copy the vertex from dependency graph to compile-order graph and link both vertices bidirectionally. |br|
		     In addition, set the documents's :attr:`~pyVHDLModel.Document._dependencyVertex` field to reference the copied vertex.

		     * Add a key-value-pair called ``compileOrderVertex`` to the dependency graph's vertex.
		     * Add a key-value-pair called ``dependencyVertex`` to the compiler-order graph's vertex.

		   1. Iterate the documents design units and create an edge from the design unit's corresponding dependency vertex to the documents corresponding
		      dependency vertex. This expresses a "design unit is located in document" relation.

		      * Add a key-value-pair called `kind`` denoting the edge's kind as an enumeration value of type :class:`DependencyGraphEdgeKind`.
		"""
		for document in self._documents:
			dependencyVertex = Vertex(vertexID=str(document._path), value=document, graph=self._dependencyGraph)
			dependencyVertex["kind"] = DependencyGraphVertexKind.Document
			document._dependencyVertex = dependencyVertex

			compilerOrderVertex = dependencyVertex.Copy(
				self._compileOrderGraph,
				copyDict=True,
				linkingKeyToOriginalVertex="dependencyVertex",
				linkingKeyFromOriginalVertex="compileOrderVertex"
			)
			document._compileOrderVertex = compilerOrderVertex

			for designUnit in document._designUnits:
				edge = dependencyVertex.EdgeFromVertex(designUnit._dependencyVertex)
				edge["kind"] = DependencyGraphEdgeKind.SourceFile

	def LinkContexts(self) -> None:
		"""
		Resolves and links all items (library clauses, use clauses and nested context references) in contexts.

		It iterates all contexts in the design. Therefore, the library of the context is used as the working library. By
		default, the working library is implicitly referenced in
		:data:`~pyVHDLModel.DesignUnit.DesignUnit._referencedLibraries`. In addition, a new empty dictionary is created in
		:data:`~pyVHDLModel.DesignUnit.DesignUnit._referencedPackages` and
		:data:`~pyVHDLModel.DesignUnit.DesignUnit._referencedContexts` for that working library.

		At first, all library clauses are resolved (a library clause my have multiple library reference symbols). For each
		referenced library an entry in :data:`~pyVHDLModel.DesignUnit.DesignUnit._referencedLibraries` is generated and new
		empty dictionaries in :data:`~pyVHDLModel.DesignUnit.DesignUnit._referencedPackages` and
		:data:`~pyVHDLModel.DesignUnit.DesignUnit._referencedContexts` for that working library. In addition, a vertex in
		the dependency graph is added for that relationship.

		The library clauses of all contexts are resolved before the use clauses of any context.

		At second, all use clauses are linked as the use clauses of a design unit's context clause (a use clause may have
		multiple package member reference symbols). |br|
		|rarr| :meth:`_LinkUseClause`

		The declarations they make potentially visible are imported into the context's namespace. The design units
		referencing the context import them from there (:meth:`LinkContextReferences`).

		:raises ReferencedLibraryNotExistingError:  If a library clause references a library, which doesn't exist in the
		                                            design.
		:raises UseClauseLibraryNotVisibleError:    If a use clause references a library, whose name isn't visible
		                                            (:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`).
		:raises PackageNotFoundError:               If a use clause references a package, which doesn't exist in its
		                                            library.
		:raises UnknownSymbolKindError:             If the type of a symbol in a use clause is unknown.
		:raises PackageInstantiationNotLinkedError: If a use clause names a package instantiation, which isn't linked to its
		                                            generic package. |br|
		                                            Call :meth:`LinkPackageInstances` before.
		:raises UnhandledCriticalWarningError:      If a use clause names a package member, which the package doesn't
		                                            declare, a primary unit, which the library doesn't contain, a prefix,
		                                            which isn't a visible package, or an uninstantiated generic package, and
		                                            no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                            :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		"""
		for context in self.IterateDesignUnits(DesignUnitKind.Context):  # type: Context
			# Create entries in _referenced*** for the current working library under its real name.
			workingLibrary: Library = context.Library
			libraryNormalizedIdentifier = workingLibrary._normalizedIdentifier

			context._referencedLibraries[libraryNormalizedIdentifier] = self._libraries[libraryNormalizedIdentifier]
			context._referencedPackages[libraryNormalizedIdentifier] = {}
			context._referencedContexts[libraryNormalizedIdentifier] = {}

			# Process all library clauses
			for libraryReference in context._libraryReferences:
				# A library clause can have multiple comma-separated references
				for libraryName in libraryReference.Symbols:
					libraryNormalizedIdentifier = libraryName.Name._normalizedIdentifier
					try:
						library = self._libraries[libraryNormalizedIdentifier]
					except KeyError as cause:
						raise ReferencedLibraryNotExistingError(
							f"Library '{libraryName.Name._identifier}' referenced by library clause of context "
							f"'{context._identifier}' doesn't exist in design.",
							context=context,
							librarySymbol=libraryName
						) from cause
						# TODO: add position to these messages

					libraryName.Library = library

					context._referencedLibraries[libraryNormalizedIdentifier] = library
					context._referencedPackages[libraryNormalizedIdentifier] = {}
					context._referencedContexts[libraryNormalizedIdentifier] = {}

					dependency = context._dependencyVertex.EdgeToVertex(library._dependencyVertex, edgeValue=libraryReference)
					dependency["kind"] = DependencyGraphEdgeKind.LibraryClause

		for context in self.IterateDesignUnits(DesignUnitKind.Context):  # type: Context
			for packageReference in context._packageReferences:
				self._LinkUseClause(context, context._namespace, packageReference, True)

	def LinkArchitectures(self) -> None:
		"""
		Link all architectures to corresponding entities in all libraries.

		.. rubric:: Algorithm

		1. Iterate all libraries:

		   1. Iterate all architecture groups (grouped per entity symbol's name).
		      |rarr| :meth:`pyVHDLModel.Library.LinkArchitectures`

		      * Check if entity symbol's name exists as an entity in this library.

		      1. For each architecture in the same architecture group:

		         * Add architecture to entities architecture dictionary :attr:`pyVHDLModel.DesignUnit.Entity._architectures`.
		         * Assign found entity to architecture's entity symbol :attr:`pyVHDLModel.DesignUnit.Architecture._entity`
		         * Set parent namespace of architecture's namespace to the entitie's namespace.
		         * Add an edge in the dependency graph from the architecture's corresponding dependency vertex to the entity's corresponding dependency vertex.

		.. seealso::

		   :meth:`LinkPackageBodies`
		     Link all package bodies to corresponding packages in all libraries.
		   :meth:`LinkPackageInstances`
		     Link all package instances to corresponding generic packages in all libraries.
		"""
		for library in self._libraries.values():
			library.LinkArchitectures()

	def LinkPackageBodies(self) -> None:
		"""
		Link all package bodies to corresponding packages in all libraries.

		.. rubric:: Algorithm

		1. Iterate all libraries:

		   1. Iterate all package bodies.
		      |rarr| :meth:`pyVHDLModel.Library.LinkPackageBodies`

		      * Check if package body symbol's name exists as a package in this library.
		      * Add package body to package :attr:`pyVHDLModel.DesignUnit.Package._packageBody`.
		      * Assign found package to package body's package symbol :attr:`pyVHDLModel.DesignUnit.PackageBody._package`
		      * Set parent namespace of package body's namespace to the package's namespace.
		      * Add an edge in the dependency graph from the package body's corresponding dependency vertex to the package's corresponding dependency vertex.

		.. seealso::

		   :meth:`LinkArchitectures`
		     Link all architectures to corresponding entities in all libraries.
		   :meth:`LinkPackageInstances`
		     Link all package instances to corresponding generic packages in all libraries.
		"""
		for library in self._libraries.values():
			library.LinkPackageBodies()

	def LinkPackageInstances(self) -> None:
		"""
		Link all package instances to corresponding generic packages in all libraries.

		.. rubric:: Algorithm

		1. Iterate all libraries:

		   1. Iterate all package instances.
		      |rarr| :meth:`pyVHDLModel.Library.LinkPackageInstances`

          .. todo::

		         * Check if package instance's symbol's name exists as a generic package in this library.
		         * Add generic package to package instance :attr:`pyVHDLModel.DesignUnit.Package._packageBody`.
		         * Assign found package to package body's package symbol :attr:`pyVHDLModel.DesignUnit.PackageBody._package`
		         * Set parent namespace of package body's namespace to the package's namespace.
		         * Add an edge in the dependency graph from the package body's corresponding dependency vertex to the package's corresponding dependency vertex.

		.. seealso::

		   :meth:`LinkArchitectures`
		     Link all architectures to corresponding entities in all libraries.
		   :meth:`LinkPackageBodies`
		     Link all package bodies to corresponding packages in all libraries.
		"""
		for library in self._libraries.values():
			library.LinkPackageInstances()

	def LinkLibraryReferences(self) -> None:
		"""
		Link all library references (library clause) to the matching VHDL library.

		.. rubric:: Algorithm

		1. Iterate all design units with contexts:

		   * If the design unit is a primary unit:

		     1. Iterate all library identifiers in ``DEFAULT_LIBRARIES`` (``std``):

		        * Get the referenced library by name from the design.
		        * Add an entry in the design unit's ``_referencedLibraries`` dictionary referencing the referenced library.
		        * Add an empty dictionary in the design unit's ``_referencedPackages`` dictionary.
		        * Add an empty dictionary in the design unit's ``_referencedContexts`` dictionary.
		        * Add an edge in the dependency graph from design unit to the referenced library.

		     2. Get the design unit's library, unless it's a library in ``DEFAULT_LIBRARIES``:

		        * Add an entry in the design unit's ``_referencedLibraries`` dictionary referencing the referenced library.
		        * Add an empty dictionary in the design unit's ``_referencedPackages`` dictionary.
		        * Add an empty dictionary in the design unit's ``_referencedContexts`` dictionary.
		        * Add an edge in the dependency graph from design unit to the referenced library.

		   * If the design unit is a secondary unit:

		     * If design unit is an architecture, get the corresponding entity's referenced libraries.
		     * If design unit is a package body, get the corresponding package's referenced libraries.
		     * Otherwise, raise an exception

		     For every referenced library create new dictionary entries in the design unit's ``_referencedLibraries``.

		2. Iterate every library reference (library clause) in the design unit:

		   * Iterate every library symbol within the library reference:

		     * Get the library identifier from the symbol.
		     * Continue the inner loop, if identifier is ``work``.
		     * Get the referenced library from the design or raise an exception.
		     * Update the library symbol's target with the referenced library.
		     * Add an entry in the design unit's ``_referencedLibraries`` dictionary referencing the referenced library.
		     * Add an empty dictionary in the design unit's ``_referencedPackages`` dictionary.
		     * Add an empty dictionary in the design unit's ``_referencedContexts`` dictionary.
		     * Add an edge in the dependency graph from design unit to the referenced library.

		.. seealso::

		   :meth:`LinkPackageReferences`
		     Link *use clause*.
		   :meth:`LinkContextReferences`
		     Link *context clause*.
		   :meth:`AnalyzeDependencies`
		     Analyze dependencies and link relations.

		:raises LibraryNotFoundError:              If library ``std`` isn't loaded. |br|
		                                           Call :meth:`LoadStdLibrary` before.
		:raises UnknownSecondaryUnitKindError:     If a secondary unit is neither an architecture nor a package body.
		:raises LibraryClauseLibraryNotFoundError: If a library clause references a library, which doesn't exist in the
		                                           design.
		"""
		DEFAULT_LIBRARIES = ("std",)

		for designUnit in self.IterateDesignUnits(DesignUnitKind.WithContext):
			# All primary units supporting a context, have at least one library implicitly referenced
			if isinstance(designUnit, PrimaryUnit):
				for libraryIdentifier in DEFAULT_LIBRARIES:
					try:
						referencedLibrary = self._libraries[libraryIdentifier]
					except KeyError as cause:
						ex = LibraryNotFoundError(
							f"Library '{libraryIdentifier}' not found in design.",
							libraryName=libraryIdentifier
						)
						ex.add_note("Call 'LoadStdLibrary()' before analyzing a design.")
						raise ex from cause

					designUnit._referencedLibraries[libraryIdentifier] = referencedLibrary
					designUnit._referencedPackages[libraryIdentifier] = {}
					designUnit._referencedContexts[libraryIdentifier] = {}

					dependency = designUnit._dependencyVertex.EdgeToVertex(referencedLibrary._dependencyVertex)
					dependency["kind"] = DependencyGraphEdgeKind.LibraryClause

				workingLibrary: Library = designUnit.Library
				libraryIdentifier = workingLibrary.NormalizedIdentifier
				if libraryIdentifier not in DEFAULT_LIBRARIES:
					designUnit._referencedLibraries[libraryIdentifier] = workingLibrary
					designUnit._referencedPackages[libraryIdentifier] =  {}
					designUnit._referencedContexts[libraryIdentifier] =  {}

					dependency =         designUnit._dependencyVertex.EdgeToVertex(workingLibrary._dependencyVertex)
					dependency["kind"] = DependencyGraphEdgeKind.LibraryClause

			# All secondary units inherit referenced libraries from their primary units.
			else:
				if isinstance(designUnit, Architecture):
					referencedLibraries = designUnit.Entity.Entity._referencedLibraries
				elif isinstance(designUnit, PackageBody):
					referencedLibraries = designUnit.Package.Package._referencedLibraries
				else:
					ex = UnknownSecondaryUnitKindError(
						f"Secondary unit '{designUnit._identifier}' is neither an architecture nor a package body.",
						secondaryUnit=designUnit
					)
					ex.add_note(f"Got type '{getFullyQualifiedName(designUnit)}'.")
					raise ex

				designUnit._referencedLibraries.update(referencedLibraries)

			for libraryReference in designUnit._libraryReferences:
				# A library clause can have multiple comma-separated references
				for librarySymbol in libraryReference.Symbols:
					libraryIdentifier = librarySymbol.Name.NormalizedIdentifier
					if libraryIdentifier == "work":
						continue

					try:
						library = self._libraries[libraryIdentifier]
					except KeyError as cause:
						ex = LibraryClauseLibraryNotFoundError(
							f"Library '{librarySymbol.Name.Identifier}' referenced by library clause of design unit "
							f"'{designUnit.Identifier}' doesn't exist in design.",
							designUnit=designUnit,
							librarySymbol=librarySymbol
						)
						ex.add_note(f"""Known libraries: '{"', '".join(library for library in self._libraries)}'""")
						raise ex from cause

					librarySymbol.Library = library
					designUnit._referencedLibraries[libraryIdentifier] = library
					designUnit._referencedPackages[libraryIdentifier] = {}
					designUnit._referencedContexts[libraryIdentifier] = {}

					dependency = designUnit._dependencyVertex.EdgeToVertex(library._dependencyVertex, edgeValue=libraryReference)
					dependency["kind"] = DependencyGraphEdgeKind.LibraryClause

	def LinkPackageReferences(self) -> None:
		"""
		Link all package references (use clause) to the matching packages, and import the declarations they make
		potentially visible.

		.. rubric:: Algorithm

		1. Iterate all design units with contexts:

		   * If the design unit is a primary unit:

		     * If primary unit isn't package ``std.standard``:

		       1. Iterate all library, packages tuples in ``DEFAULT_PACKAGES`` (``std``: [``standard``]):

		          * Raise an exception, if library isn't listed in design unit's ``_referencedLibraries``.
		          * For every package in packages:

		            * Get the referenced package by library name and package name from the design.
		            * Add an entry in the design unit's ``_referencedPackages`` dictionary referencing the referenced package.
		            * Add an edge in the dependency graph from design unit to the referenced package.
		            * Import all declarations of the package into the design unit's namespace, as by the implicit
		              ``use std.standard.all;``.

		   * If the design unit is a secondary unit:

		     * If design unit is an architecture, get the corresponding entity's referenced packages.
		     * If design unit is a package body, get the corresponding package's referenced packages.
		     * Otherwise, raise an exception

		     For every referenced package create new dictionary entries in the design unit's ``_referencedPackages``.

		2. Link every use clause of the design unit's context clause into the design unit's namespace. |br|
		   |rarr| :meth:`_LinkUseClause`
		3. Link the uninstantiated package of every interface package in the design unit's generic clause. |br|
		   |rarr| :meth:`_LinkInterfacePackage`
		4. Link every use clause in the declarative part of the design unit and of every declarative region nested in it
		   (e.g. a process, a subprogram or a block) into the namespace of its declarative region. |br|
		   |rarr| :meth:`_LinkUseClause`

		.. seealso::

		   :meth:`LinkLibraryReferences`
		     Link *library clause*.
		   :meth:`LinkContextReferences`
		     Link *context clause*.
		   :meth:`AnalyzeDependencies`
		     Analyze dependencies and link relations.

		:raises LibraryReferenceNotLinkedError:  If a primary unit doesn't reference library ``std``. |br|
		                                         Call :meth:`LinkLibraryReferences` before.
		:raises PackageNotFoundError:            If library ``std`` doesn't contain package ``standard``. |br|
		                                         Call :meth:`LoadStdLibrary` before.
		:raises UnknownSecondaryUnitKindError:   If a secondary unit is neither an architecture nor a package body.
		:raises UseClauseLibraryNotVisibleError: If a use clause references a library, whose name isn't visible
		                                         (:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`).
		:raises PackageNotFoundError:            If a use clause references a package, which doesn't exist in its library.
		:raises UnhandledCriticalWarningError:   If a use clause names a package member, which the package doesn't declare,
		                                         a primary unit, which the library doesn't contain, a prefix, which isn't a
		                                         visible package or a linked interface package, or an uninstantiated
		                                         generic package, or if the uninstantiated package of an interface package
		                                         isn't found or isn't a generic package, and no
		                                         :class:`~pyTooling.Warning.WarningCollector` collects the
		                                         :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		"""
		DEFAULT_PACKAGES = (
			("std", ("standard",)),
		)

		for designUnit in self.IterateDesignUnits(DesignUnitKind.WithContext):
			# All primary units supporting a context, have at least one package implicitly referenced
			if isinstance(designUnit, PrimaryUnit):
				if not (designUnit.Library.NormalizedIdentifier == "std" and designUnit.NormalizedIdentifier == "standard"):
					for lib, packages in DEFAULT_PACKAGES:
						if lib not in designUnit._referencedLibraries:
							ex = LibraryReferenceNotLinkedError(
								f"Design unit '{designUnit._identifier}' doesn't reference library '{lib}'.",
								designUnit=designUnit,
								libraryName=lib
							)
							ex.add_note(f"Every primary unit references library '{lib}' implicitly.")
							ex.add_note("Call 'LinkLibraryReferences()' before 'LinkPackageReferences()'.")
							raise ex

						for package in packages:
							try:
								referencedPackage = self._libraries[lib]._packages[package]
							except KeyError as cause:
								ex = PackageNotFoundError(
									f"Package '{package}' not found in library '{lib}'.",
									packageName=package,
									libraryName=lib
								)
								ex.add_note("Call 'LoadStdLibrary()' before analyzing a design.")
								raise ex from cause

							designUnit._referencedPackages[lib][package] = referencedPackage

							dependency = designUnit._dependencyVertex.EdgeToVertex(referencedPackage._dependencyVertex)
							dependency["kind"] = DependencyGraphEdgeKind.UseClause

							designUnit._namespace.AddImports(referencedPackage.IterateDeclarations(), None)

			# All secondary units inherit referenced packages from their primary units.
			else:
				if isinstance(designUnit, Architecture):
					referencedPackages = designUnit.Entity.Entity._referencedPackages
				elif isinstance(designUnit, PackageBody):
					referencedPackages = designUnit.Package.Package._referencedPackages
				else:
					ex = UnknownSecondaryUnitKindError(
						f"Secondary unit '{designUnit._identifier}' is neither an architecture nor a package body.",
						secondaryUnit=designUnit
					)
					ex.add_note(f"Got type '{getFullyQualifiedName(designUnit)}'.")
					raise ex

				for packageIdentifier, package in referencedPackages.items():
					designUnit._referencedPackages[packageIdentifier] = package

			for packageReference in designUnit._packageReferences:
				self._LinkUseClause(designUnit, designUnit._namespace, packageReference, True)

			if isinstance(designUnit, WithGenericsMixin):
				for genericItem in designUnit._genericItems:
					if isinstance(genericItem, InterfacePackage) and genericItem._packageReference is not None:
						self._LinkInterfacePackage(designUnit, genericItem)

			if isinstance(designUnit, DeclarativeRegionMixin):
				for region in designUnit.IterateDeclarationRegions():
					for item in region._Declarations():
						if isinstance(item, UseClause):
							self._LinkUseClause(designUnit, region._namespace, item, False)

	def _LinkInterfacePackage(self, designUnit: DesignUnit, interfacePackage: InterfacePackage) -> None:
		"""
		Link the uninstantiated package of an interface package in the generic clause of a design unit.

		.. rubric:: Algorithm

		1. Resolve the package name: with a library name, lookup the package in that library (``work`` is the design unit's
		   library; another library name must be visible, :meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`);
		   without, lookup the directly visible package in the design unit's namespace.
		2. If the package is an uninstantiated generic package, update the package symbol's reference with it and add an
		   edge in the dependency graph from the design unit to the package.

		Otherwise raise an :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.

		:param designUnit:                     The design unit, whose generic clause declares the interface package.
		:param interfacePackage:               The interface package.
		:raises UnhandledCriticalWarningError: If the library name isn't visible, the package isn't found or isn't an
		                                       uninstantiated generic package, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		"""
		packageSymbol =     interfacePackage._packageReference
		packageName =       packageSymbol._name
		packageIdentifier = packageName._normalizedIdentifier
		libraryName =       packageName._prefix
		if libraryName is None:
			result =   designUnit._namespace.Lookup(packageIdentifier, interfacePackage)
			packages = [declaration for declaration in result._declarations if isinstance(declaration, Package)]
			if len(packages) == 0:
				WarningCollector.Raise(UnresolvedNameWarning(
					f"Package '{packageName._identifier}' of interface package '{interfacePackage._identifier}' isn't visible.",
					symbol=packageSymbol,
					place=interfacePackage,
					namespaces=result._searchedNamespaces,
					conflicts=result._conflicts
				))
				return

			package = packages[0]
		else:
			libraryIdentifier = libraryName._normalizedIdentifier
			if libraryIdentifier == "work":
				library = designUnit._parent
			elif designUnit.IsLibraryVisible(libraryIdentifier):
				library = self._libraries[libraryIdentifier]
			else:
				WarningCollector.Raise(UnresolvedNameWarning(
					f"Library '{libraryName._identifier}' of interface package '{interfacePackage._identifier}' isn't visible.",
					symbol=packageSymbol,
					place=interfacePackage,
					namespaces=()
				))
				return

			if (package := library._packages.get(packageIdentifier)) is None:
				WarningCollector.Raise(UnresolvedNameWarning(
					f"Library '{library._identifier}' has no package '{packageName._identifier}' for interface package "
					f"'{interfacePackage._identifier}'.",
					symbol=packageSymbol,
					place=interfacePackage,
					namespaces=()
				))
				return

		if len(package._genericItems) == 0 or isinstance(package, PackageInstantiation):
			WarningCollector.Raise(UnresolvedNameWarning(
				f"Package '{package._identifier}' of interface package '{interfacePackage._identifier}' isn't an "
				"uninstantiated generic package.",
				symbol=packageSymbol,
				place=interfacePackage,
				namespaces=(package._namespace, )
			))
			return

		packageSymbol._reference = package

		dependency = designUnit._dependencyVertex.EdgeToVertex(
			package._dependencyVertex,
			edgeValue=interfacePackage
		)
		dependency["kind"] = DependencyGraphEdgeKind.PackageInstantiation

	def _LinkUseClause(
		self,
		designUnit:    DesignUnit,
		namespace:     Namespace,
		useClause:     UseClause,
		isContextItem: bool
	) -> None:
		"""
		Link the symbols of a use clause and import the declarations they make potentially visible into a namespace.

		.. rubric:: Algorithm

		Iterate every package symbol within the use clause (a use clause can have multiple comma-separated symbols):

		1. Get the package name from the symbol: the symbol's name for a ``PackageReferenceSymbol`` (``use lib.pkg;``), else
		   its prefix (``use lib.pkg.all;``, ``use lib.pkg.item;``). Get the library name, the prefix of the package name.
		   If the symbol is neither of the three package symbol types, raise an exception. A ``PackageReferenceSymbol``
		   ``x.y``, whose prefix ``x`` is neither ``work`` nor a visible library, but a visible package or interface package
		   (:meth:`~pyVHDLModel.Namespace.Namespace.Lookup`), names the member ``y`` of package ``x`` (``use pkg.item;``,
		   IEEE Std 1076-2008, 12.4).
		2. If the use clause names a library (``use work.all;``, ``use lib.unit;``, the prefix is ``work`` or the visible
		   name of a library (:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`), and ``unit`` isn't a package
		   of it):

		   * ``.all``: import all primary units of the library (entities, packages, configurations, contexts).
		   * ``.unit``: import the primary unit of that name; if there is none, raise an
		     :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.

		   Continue with the next symbol.
		3. Resolve the package:

		   * Without a library name (``use pkg.all;``): lookup the directly visible package at the use clause
		     (:meth:`~pyVHDLModel.Namespace.Namespace.Lookup`), e.g. made visible by ``use lib.pkg;`` or declared in an
		     enclosing region. If there is none, raise an :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning` and continue
		     with the next symbol.
		   * With a library name: if library name is ``work``, get the library of the design unit; if library name isn't
		     visible (:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`), raise an exception; otherwise lookup
		     the library by name in the design.
		     Lookup the package by name in the library; if it doesn't exist, raise an exception.

		4. Update the design unit:

		   * Update the package symbol's reference with the package.
		   * If the package was named with its library and the use clause is an item of the design unit's context clause,
		     add an entry in the design unit's ``_referencedPackages`` dictionary.
		   * If the package was named with its library, add an edge in the dependency graph from design unit to the package.

		5. If the package is an uninstantiated generic package, raise an
		   :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning` and continue with the next symbol.
		6. Import the public package members into the namespace (:meth:`~pyVHDLModel.Namespace.Namespace.AddImport`), each
		   with the use clause as origin:

		   * ``AllPackageMembersReferenceSymbol`` (``use lib.pkg.all;``): every declaration of the package, incl. the
		     enumeration literals and physical units of its types
		     (:meth:`~pyVHDLModel.DesignUnit.Package.IterateDeclarations`,
		     :meth:`~pyVHDLModel.Namespace.Namespace.AddImports`).
		   * ``PackageMemberReferenceSymbol`` (``use lib.pkg.item;``): every declaration of the package with the identifier
		     ``item``, e.g. all overloads of a subprogram
		     (:meth:`~pyVHDLModel.DesignUnit.Package.IterateMemberDeclarations`), and the enumeration literals and physical
		     units of a type or of a subtype's base type
		     (:meth:`~pyVHDLModel.DesignUnit.Package.IterateMemberImplicitDeclarations`). If there is none, raise an
		     :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		   * ``PackageReferenceSymbol`` (``use lib.pkg;``): the package itself.

		:param designUnit:                          The design unit containing the use clause.
		:param namespace:                           The namespace of the declarative region or of the context declaration
		                                            containing the use clause.
		:param useClause:                           The use clause.
		:param isContextItem:                       ``True``, if the use clause is an item of the design unit's context
		                                            clause.
		:raises UseClauseLibraryNotVisibleError:    If a use clause references a library, whose name isn't visible
		                                            (:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`).
		:raises PackageNotFoundError:               If a use clause references a package, which doesn't exist in its
		                                            library.
		:raises UnknownSymbolKindError:             If the type of a symbol in the use clause is unknown.
		:raises PackageInstantiationNotLinkedError: If a package instantiation isn't linked to its generic package.
		:raises UnhandledCriticalWarningError:      If a use clause names a package member, which the package doesn't
		                                            declare, a primary unit, which the library doesn't contain, a prefix,
		                                            which isn't a visible package, or an uninstantiated generic package, and
		                                            no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                            :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		"""
		# A use clause can have multiple comma-separated references
		for packageMemberSymbol in useClause._symbols:
			symbolTypes = (PackageReferenceSymbol, AllPackageMembersReferenceSymbol, PackageMemberReferenceSymbol)
			if not isinstance(packageMemberSymbol, symbolTypes):
				ex = UnknownSymbolKindError(
					f"Unknown package reference symbol type in design unit '{designUnit._identifier}'.",
					symbol=packageMemberSymbol,
					designUnit=designUnit
				)
				ex.add_note(f"Got type '{getFullyQualifiedName(packageMemberSymbol)}'.")
				raise ex

			name =  packageMemberSymbol._name
			isAll = isinstance(name, AllName)
			if isinstance(packageMemberSymbol, PackageReferenceSymbol) and not isAll:
				packageName = name
			else:
				packageName = name._prefix

			packageIdentifier = packageName._normalizedIdentifier
			libraryName =       packageName._prefix

			# 'use lib.all;' or 'use lib.unit;' with a primary unit, which isn't a package: the prefix denotes a library.
			library =          None
			unitIdentifier =   None
			interfacePackage = None
			isPackageMember =  isinstance(packageMemberSymbol, PackageMemberReferenceSymbol)
			if libraryName is None:
				if packageIdentifier == "work":
					library = designUnit._parent
				elif designUnit.IsLibraryVisible(packageIdentifier):
					library = self._libraries[packageIdentifier]

				if not isAll:
					unitIdentifier = name._normalizedIdentifier
			elif isinstance(packageMemberSymbol, PackageReferenceSymbol) and libraryName._prefix is None:
				libraryIdentifier = libraryName._normalizedIdentifier
				if libraryIdentifier == "work":
					library = designUnit._parent
				elif designUnit.IsLibraryVisible(libraryIdentifier):
					library = self._libraries[libraryIdentifier]

				if library is not None and packageIdentifier in library._packages:
					library = None
				elif library is not None:
					unitIdentifier = packageIdentifier
				elif any(
					isinstance(declaration, (Package, InterfacePackage))
					for declaration in namespace.Lookup(libraryIdentifier, useClause)._declarations
				):
					# 'use pkg.item;': the prefix denotes a visible package, e.g. a local or an interface package (12.4).
					isPackageMember =   True
					packageName =       libraryName
					packageIdentifier = libraryIdentifier
					libraryName =       None

			if library is not None:
				primaryUnitTables = (library._packages, library._entities, library._configurations, library._contexts)
				if unitIdentifier is None:
					for primaryUnits in primaryUnitTables:
						for normalizedIdentifier, primaryUnit in primaryUnits.items():
							namespace.AddImport(normalizedIdentifier, primaryUnit, useClause)
				else:
					for primaryUnits in primaryUnitTables:
						if (primaryUnit := primaryUnits.get(unitIdentifier)) is not None:
							namespace.AddImport(unitIdentifier, primaryUnit, useClause)
							break
					else:
						WarningCollector.Raise(UnresolvedNameWarning(
							f"Library '{library._identifier}' has no primary unit '{name._identifier}'.",
							symbol=packageMemberSymbol,
							place=useClause,
							namespaces=()
						))

				continue

			if libraryName is None:

				# 'use pkg.all;': the prefix denotes a visible package, e.g. made visible by 'use lib.pkg;', or an interface
				# package of a generic clause.
				result =   namespace.Lookup(packageIdentifier, useClause)
				packages = [
					declaration for declaration in result._declarations if isinstance(declaration, (Package, InterfacePackage))
				]
				if len(packages) == 0:
					WarningCollector.Raise(UnresolvedNameWarning(
						f"Prefix '{packageName._identifier}' of use clause '{name!s}' isn't a visible package.",
						symbol=packageMemberSymbol,
						place=useClause,
						namespaces=result._searchedNamespaces,
						conflicts=result._conflicts
					))
					continue

				package = packages[0]
				if isinstance(package, InterfacePackage):
					interfacePackage = package
					if interfacePackage._packageReference is None or interfacePackage._packageReference._reference is None:
						WarningCollector.Raise(UnresolvedNameWarning(
							f"Interface package '{interfacePackage._identifier}' of use clause '{name!s}' isn't linked to an "
							"uninstantiated package.",
							symbol=packageMemberSymbol,
							place=useClause,
							namespaces=result._searchedNamespaces
						))
						continue

					package = interfacePackage._packageReference._reference
			else:
				libraryIdentifier = libraryName._normalizedIdentifier

				# In case work is used, resolve to the real library name.
				if libraryIdentifier == "work":
					library: Library = designUnit.Library
					libraryIdentifier = library.NormalizedIdentifier
				elif not designUnit.IsLibraryVisible(libraryIdentifier):
					ex = UseClauseLibraryNotVisibleError(
						f"Use clause references library '{libraryName._identifier}', which was not referenced by a library clause.",
						libraryName=libraryName._identifier,
						designUnit=designUnit
					)
					ex.add_note(f"Add a library clause like: 'library {libraryName._identifier};'.")
					raise ex
				else:
					library = self._libraries[libraryIdentifier]

				try:
					package = library._packages[packageIdentifier]
				except KeyError as cause:
					ex = PackageNotFoundError(
						f"Package '{packageName._identifier}' not found in "
						f"{'working ' if libraryName._normalizedIdentifier == 'work' else ''}library '{library._identifier}'.",
						packageName=packageName._identifier,
						libraryName=library._identifier
					)
					ex.add_note(f"Caused in design unit '{designUnit}' in file '{designUnit.Document}'.")
					raise ex from cause

				if isContextItem:
					if (referencedPackages := designUnit._referencedPackages.get(libraryIdentifier)) is None:
						designUnit._referencedPackages[libraryIdentifier] = {packageIdentifier: package}
					else:
						referencedPackages[packageIdentifier] = package

				dependency =         designUnit._dependencyVertex.EdgeToVertex(package._dependencyVertex, edgeValue=useClause)
				dependency["kind"] = DependencyGraphEdgeKind.UseClause

			if interfacePackage is not None:
				packageMemberSymbol._reference = interfacePackage
			else:
				packageMemberSymbol._reference = package

			if interfacePackage is None and len(package._genericItems) > 0 and not isinstance(package, PackageInstantiation):
				WarningCollector.Raise(UnresolvedNameWarning(
					f"Use clause '{name!s}' names the uninstantiated generic package '{package._identifier}'.",
					symbol=packageMemberSymbol,
					place=useClause,
					namespaces=(package._namespace, )
				))
				continue

			if isAll:
				namespace.AddImports(package.IterateDeclarations(), useClause)

			elif not isPackageMember:
				namespace.AddImport(packageIdentifier, packageMemberSymbol._reference, useClause)

			else:
				memberIdentifier = packageMemberSymbol._name._normalizedIdentifier
				members =          tuple(package.IterateMemberDeclarations(memberIdentifier))
				if len(members) == 0:
					WarningCollector.Raise(UnresolvedNameWarning(
						f"Package '{package._identifier}' has no declaration '{packageMemberSymbol._name._identifier}'.",
						symbol=packageMemberSymbol,
						place=useClause,
						namespaces=(package._namespace, )
					))

				for member in members:
					namespace.AddImport(memberIdentifier, member, useClause)
					for implicitDeclaration in package.IterateMemberImplicitDeclarations(member):
						namespace.AddImport(implicitDeclaration.NormalizedDesignator, implicitDeclaration, useClause)

	def LinkContextReferences(self) -> None:
		"""
		Link all context references (context clause) to the matching context.

		.. rubric:: Algorithm

		1. Iterate all design units:

		   * Iterate all context references in the design unit:

		     * Iterate each context symbol within the context reference.

		       1. Get the library identifier from the symbol.
		       2. Get the context identifier from the symbol.
		       3. Resolve library:

		          * If library name is ``work``, get library from design unit.
		          * If library name isn't visible (:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`), raise an
		            exception.
		          * Otherwise, lookup library by name in design.

		       4. Resolve context:

		          * Lookup context by name in library.

		       5. Update design unit:

		          * Update the context symbol's target with the referenced context.
		          * Add an entry in the design unit's ``_referencedContexts`` dictionary referencing the referenced context.
		          * Add an edge in the dependency graph from design unit to the referenced context.

		2. Iterate all contexts, a context after the contexts it references
		   (:meth:`~pyTooling.Graph.BaseGraph.IterateStronglyConnectedComponents`, so contexts may reference each other in a
		   cycle):

		   * Iterate all predecessor vertices (design unit vertices) of the context's vertex:

		     1. Get the design unit from design unit vertex.
		     2. Iterate referenced libraries of the context:

		        * Add an entry in the design unit's ``_referencedLibraries`` dictionary referencing the referenced library.
		        * Add an empty dictionary in the design unit's ``_referencedPackages`` dictionary.

		     3. Iterate referenced packages of the context:

		        * Add an entry in the design unit's ``_referencedPackages`` dictionary referencing the referenced package.

		3. Iterate all design units with a namespace, the contexts they reference and, transitively, the contexts these
		   reference: import the declarations, which :meth:`LinkContexts` imported into the namespace of a context, into the
		   design unit's namespace.

		.. seealso::

		   :meth:`LinkLibraryReferences`
		     Link *library clause*.
		   :meth:`LinkPackageReferences`
		     Link *use clause*.
		   :meth:`AnalyzeDependencies`
		     Analyze dependencies and link relations.

		:raises ContextReferenceLibraryNotVisibleError: If a context reference references a library, whose name isn't
		                                                visible
		                                                (:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`).
		:raises ContextNotFoundError:                   If a context reference references a context, which doesn't exist in
		                                                its library.
		:raises UseClauseNotLinkedError:                If a use clause of a referenced context isn't linked. |br|
		                                                Call :meth:`LinkContexts` before.
		"""
		for designUnit in self.IterateDesignUnits():
			for contextReference in designUnit._contextReferences:
				# A context reference can have multiple comma-separated references
				for contextSymbol in contextReference.Symbols:
					libraryName = contextSymbol.Name.Prefix

					libraryIdentifier = libraryName.NormalizedIdentifier
					contextIdentifier = contextSymbol.Name.NormalizedIdentifier

					# In case work is used, resolve to the real library name.
					if libraryIdentifier == "work":
						referencedLibrary = designUnit.Library
						libraryIdentifier = referencedLibrary.NormalizedIdentifier
					elif not designUnit.IsLibraryVisible(libraryIdentifier):
						ex = ContextReferenceLibraryNotVisibleError(
							f"Context reference references library '{libraryName.Identifier}', which was not referenced by a library "
							"clause.",
							libraryName=libraryName.Identifier,
							designUnit=designUnit
						)
						ex.add_note(f"Add a library clause like: 'library {libraryName.Identifier};'.")
						raise ex
					else:
						referencedLibrary = self._libraries[libraryIdentifier]

					try:
						referencedContext = referencedLibrary._contexts[contextIdentifier]
					except KeyError as cause:
						raise ContextNotFoundError(
							f"Context '{contextSymbol.Name.Identifier}' not found in "
							f"{'working ' if libraryName.NormalizedIdentifier == 'work' else ''}library "
							f"'{referencedLibrary.Identifier}'.",
							contextName=contextSymbol.Name.Identifier,
							libraryName=referencedLibrary.Identifier
						) from cause

					contextSymbol.Context = referencedContext

					if (referencedContexts := designUnit._referencedContexts.get(libraryIdentifier)) is None:
						designUnit._referencedContexts[libraryIdentifier] = {contextIdentifier: referencedContext}
					else:
						referencedContexts[contextIdentifier] = referencedContext

					dependency = designUnit._dependencyVertex.EdgeToVertex(referencedContext._dependencyVertex, edgeValue=contextReference)
					dependency["kind"] = DependencyGraphEdgeKind.ContextReference

		components = self._dependencyGraph.IterateStronglyConnectedComponents(
			vertexPredicate=lambda v: v["kind"] is DependencyGraphVertexKind.Context,
			edgePredicate=lambda e: e["kind"] is DependencyGraphEdgeKind.ContextReference
		)
		for component in components:
			for vertex in component:
				context: Context = vertex.Value
				for designUnitVertex in vertex.IteratePredecessorVertices():
					designUnit: DesignUnit = designUnitVertex.Value
					for libraryIdentifier, library in context._referencedLibraries.items():
						# if libraryIdentifier in designUnit._referencedLibraries:
						# 	raise VHDLModelException(f"Referenced library '{library.Identifier}' already exists in references for design unit '{designUnit.Identifier}'.")

						designUnit._referencedLibraries[libraryIdentifier] = library
						if libraryIdentifier not in designUnit._referencedPackages:
							designUnit._referencedPackages[libraryIdentifier] = {}

					for libraryIdentifier, packages in context._referencedPackages.items():
						for packageIdentifier, package in packages.items():
							designUnit._referencedPackages[libraryIdentifier][packageIdentifier] = package

		for designUnit in self.IterateDesignUnits(DesignUnitKind.WithContext):
			# Walk the referenced contexts and the contexts they reference.
			contexts = [
				symbol._reference for contextReference in designUnit._contextReferences for symbol in contextReference._symbols
			]
			for context in contexts:
				for contextReference in context._contextReferences:
					for symbol in contextReference._symbols:
						if symbol._reference not in contexts:
							contexts.append(symbol._reference)

				if len(context._packageReferences) > 0 and len(context._referencedLibraries) == 0:
					symbol = context._packageReferences[0]._symbols[0]
					ex = UseClauseNotLinkedError(
						f"Use clause '{symbol._name!s}' of context '{context._identifier}' isn't linked.",
						symbol=symbol,
						context=context
					)
					ex.add_note("Call 'LinkContexts()' before 'LinkContextReferences()'.")
					raise ex

				for normalizedIdentifier, imports in context._namespace._imports.items():
					for imported in imports:
						designUnit._namespace.AddImport(normalizedIdentifier, imported._element, imported._useClause)

	def LinkComponents(self) -> None:
		"""
		Add a vertex per component declaration to the dependency graph and link each component to the entity of the
		same name in the library of the design unit declaring it.

		The default binding indication (IEEE Std 1076-2008, 7.3.3) binds a component instance to the entity of the
		component's name in the library of the design unit declaring the component (rule c). The entities directly visible
		at a component instantiation (rules a and b) aren't considered.

		.. rubric:: Algorithm

		1. Iterate all component declarations of packages and architectures, also the ones declared in block and generate
		   statements nested in an architecture: |br|
		   |rarr| :meth:`_IterateComponents`

		   * Create a vertex for that component and reference the component by the vertex' value field. Its ID is the ID
		     of the declaring design unit's vertex, the labels of the nested regions and the component's identifier,
		     separated by ``:``. A branch of an if-generate statement and an alternative of a case-generate statement are
		     named by the generate statement's label, followed by the alternative label in parenthesis, or the position
		     of the alternative (starting at 1) if it has no alternative label. |br|
		     In return, set the component's :attr:`~pyVHDLModel.DesignUnit.Component._dependencyVertex` field to
		     reference the created vertex.
		   * Add an edge from the component to the declaring design unit, of kind
		     :attr:`~pyVHDLModel.DependencyGraphEdgeKind.DeclaringPackage` for a package (also a package instantiation)
		     or :attr:`~pyVHDLModel.DependencyGraphEdgeKind.DeclaringArchitecture` for an architecture.
		   * Look up an entity of the component's name in the library of the declaring design unit:

		     * If found, set the component's entity to that entity and add an edge of kind
		       :attr:`~pyVHDLModel.DependencyGraphEdgeKind.EntityBinding` from the component to the entity.
		     * Otherwise, if the component allows blackboxes (:attr:`~pyVHDLModel.Common.AllowBlackboxMixin.AllowBlackbox`,
		       set on it or inherited, e.g. from its design unit, library or design), mark the component as a blackbox:
		       it has no binding edge, and :meth:`LinkInstantiations` reports each of its instantiations as
		       :exc:`~pyVHDLModel.Warning.BlackboxWarning`. Else raise an exception, also for a component, which isn't
		       instantiated.

		:raises ComponentEntityNotFoundError: If no entity is found for a component, which doesn't allow blackboxes.

		.. seealso::

		   :meth:`LinkInstantiations`
		     Link instantiations to components and entities.
		   :meth:`AnalyzeDependencies`
		     Analyze dependencies in a design (calls this method).
		"""
		for designUnit, regionPath, component in self._IterateComponents():
			library =         designUnit._parent
			declaringVertex = designUnit._dependencyVertex

			dependencyVertex = Vertex(
				vertexID=f"{declaringVertex.ID}{regionPath}:{component._normalizedIdentifier}",
				value=component,
				graph=self._dependencyGraph
			)
			dependencyVertex["kind"] =       DependencyGraphVertexKind.Component
			dependencyVertex["predefined"] = declaringVertex["predefined"]
			component._dependencyVertex =    dependencyVertex

			declaration = dependencyVertex.EdgeToVertex(declaringVertex)
			if isinstance(designUnit, Package):
				declaration["kind"] = DependencyGraphEdgeKind.DeclaringPackage
			else:
				declaration["kind"] = DependencyGraphEdgeKind.DeclaringArchitecture

			try:
				entity = library._entities[component.NormalizedIdentifier]
			except KeyError:
				if component.AllowBlackbox:
					component._isBlackbox = True
					continue
				else:
					raise ComponentEntityNotFoundError(
						f"Entity '{component.Identifier}' not found for component '{component.Identifier}' in library "
						f"'{library.Identifier}'.",
						component=component,
						libraryName=library.Identifier
					)

			component.Entity = entity

			binding =         dependencyVertex.EdgeToVertex(entity._dependencyVertex)
			binding["kind"] = DependencyGraphEdgeKind.EntityBinding

	def _IterateComponents(self) -> Generator[tuple[DesignUnit, str, Component], None, None]:
		"""
		Iterate all components of packages and architectures, including the components declared in blocks and generate
		statements nested in architectures.

		A component of a package instantiation, which isn't a copy, is a component of the generic package: it's iterated
		once, with the generic package.

		The region path names the regions nested in the design unit, which enclose the component, e.g. ``:gen(2):blk``
		for a block statement ``blk`` in the second branch of an if-generate statement ``gen``; it's empty for a
		component declared in the design unit itself.

		:returns: A generator to iterate the components, each as a 3-tuple of the declaring design unit, the region path and
		          the component.
		"""
		def iterateStatements(
			concurrent: ConcurrentStatementsMixin,
			regionPath: str
		) -> Generator[tuple[str, Component], None, None]:
			"""
			Nested function for recursion.

			:param concurrent: The language construct containing concurrent statements.
			:param regionPath: The region path of the language construct.
			:returns:          A generator to iterate the components declared in the nested statements, each as a 2-tuple of
			                   its region path and the component.
			"""
			for statement in concurrent._statements:
				if isinstance(statement, IfGenerateStatement):
					branches = [statement._ifBranch, *statement._elsifBranches]
					if statement._elseBranch is not None:
						branches.append(statement._elseBranch)

					for position, branch in enumerate(branches, start=1):
						if (specification := branch._normalizedAlternativeLabel) is None:
							specification = position

						branchPath = f"{regionPath}:{statement._normalizedLabel}({specification})"
						yield from iterateDeclaredItems(branch, branchPath)
						yield from iterateStatements(branch, branchPath)
				elif isinstance(statement, CaseGenerateStatement):
					for position, case in enumerate(statement._cases, start=1):
						if (specification := case._normalizedLabel) is None:
							specification = position

						casePath = f"{regionPath}:{statement._normalizedLabel}({specification})"
						yield from iterateDeclaredItems(case, casePath)
						yield from iterateStatements(case, casePath)
				elif isinstance(statement, (ForGenerateStatement, ConcurrentBlockStatement)):
					statementPath = f"{regionPath}:{statement._normalizedLabel}"
					yield from iterateDeclaredItems(statement, statementPath)
					yield from iterateStatements(statement, statementPath)

		def iterateDeclaredItems(
			declarationRegion: ConcurrentDeclarationRegionMixin,
			regionPath: str
		) -> Generator[tuple[str, Component], None, None]:
			"""
			Nested function iterating the components declared in a declaration region.

			:param declarationRegion: The declaration region.
			:param regionPath:        The region path of the declaration region.
			:returns:                 A generator to iterate the declared components, each as a 2-tuple of the region path and
			                          the component.
			"""
			for item in declarationRegion._declaredItems:
				if isinstance(item, Component):
					yield regionPath, item

		for designUnit in self.IterateDesignUnits(DesignUnitKind.Package | DesignUnitKind.Architecture):  # type: Union[Package, Architecture]
			for component in designUnit._components.values():
				if component._parent is designUnit:
					yield designUnit, "", component

			if isinstance(designUnit, Architecture):
				for regionPath, component in iterateStatements(designUnit, ""):
					yield designUnit, regionPath, component

	def LinkInstantiations(self) -> None:
		"""
		Link the instantiations in all architectures to the instantiated entities and components.

		.. rubric:: Algorithm

		1. Iterate all architectures and their instantiations. |br|
		   |rarr| :meth:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.IterateInstantiations`
		2. Link each instantiation:

		   * Entity instantiation without library prefix: look up the entity name in the namespace of the
		     instantiation's parent, where the entity must be directly visible, e.g. by ``use work.all;``, set the
		     entity symbol's reference and add an edge of kind
		     :attr:`~pyVHDLModel.DependencyGraphEdgeKind.EntityInstantiation` from the architecture to the entity in the
		     dependency graph. A name, which isn't visible or doesn't denote an entity, is reported as
		     :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		   * Entity instantiation with library prefix: resolve the library prefix of the entity name (``work`` is the
		     architecture's library, another library must be visible), look up the entity in that library, set the entity
		     symbol's reference and add an edge of kind :attr:`~pyVHDLModel.DependencyGraphEdgeKind.EntityInstantiation`
		     from the architecture to the entity in the dependency graph.
		   * Component instantiation: look up the component in the namespace of the instantiation's parent, set the
		     component symbol's reference and add an edge of kind
		     :attr:`~pyVHDLModel.DependencyGraphEdgeKind.ComponentInstantiation` from the architecture to the component.
		     The instantiation of a blackbox is reported as :exc:`~pyVHDLModel.Warning.BlackboxWarning`.
		   * Configuration instantiation: not supported yet, reported as
		     :exc:`~pyVHDLModel.Warning.NotImplementedWarning`.

		:raises UnhandledCriticalWarningError:             If the entity name of an entity instantiation without library
		                                                   prefix isn't visible or doesn't denote an entity, and no
		                                                   :class:`~pyTooling.Warning.WarningCollector` collects the
		                                                   :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises EntityInstantiationLibraryNotVisibleError: If the library of an instantiated entity isn't visible in the
		                                                   architecture.
		:raises EntityInstantiationLibraryNotFoundError:   If the library of an instantiated entity isn't in the design.
		:raises InstantiatedEntityNotFoundError:           If the instantiated entity isn't in its library.
		:raises ExtendedKeyError:                          If no declaration of an instantiated component's name is
		                                                   directly visible.
		:raises TypeError:                                 If the directly visible declaration of an instantiated
		                                                   component's name isn't a component.
		"""
		for architecture in self.IterateDesignUnits(DesignUnitKind.Architecture):  # type: Architecture
			for instance in architecture.IterateInstantiations():
				if isinstance(instance, EntityInstantiation) and instance._entity._name._prefix is None:
					# The entity is directly visible, e.g. by 'use work.all;' or 'use lib.e;' (IEEE Std 1076-2008, 12.4).
					entitySymbol = instance._entity
					entityName =   entitySymbol._name
					region =       instance._parent
					if len(declarations := region.LookupName(instance, entitySymbol, entityName, UnresolvedNameWarning)) == 0:
						continue

					entity = declarations[0]
					if not isinstance(entity, Entity):
						WarningCollector.Raise(UnresolvedNameWarning(
							f"Name '{entityName!s}' of direct entity instantiation '{instance._label}' doesn't denote an entity "
							f"(found: {entity.__class__.__name__}).",
							symbol=entitySymbol,
							place=instance,
							namespaces=(region._namespace, )
						))
						continue

					entitySymbol._reference = entity

					dependency =         architecture._dependencyVertex.EdgeToVertex(entity._dependencyVertex, edgeValue=instance)
					dependency["kind"] = DependencyGraphEdgeKind.EntityInstantiation

				elif isinstance(instance, EntityInstantiation):
					entityName =  instance.Entity.Name
					libraryName = entityName.Prefix

					libraryIdentifier = libraryName.Identifier
					normalizedLibraryIdentifier = libraryName.NormalizedIdentifier
					if normalizedLibraryIdentifier == "work":
						libraryIdentifier = architecture.Library.Identifier
						normalizedLibraryIdentifier = architecture.Library.NormalizedIdentifier
					elif not architecture.IsLibraryVisible(normalizedLibraryIdentifier):
						ex = EntityInstantiationLibraryNotVisibleError(
							f"Referenced library '{libraryIdentifier}' in direct entity instantiation '{instance.Label}: "
							f"entity {libraryName.Identifier}.{entityName.Identifier}' not found in architecture '{architecture!r}'.",
							instantiation=instance,
							architecture=architecture
						)
						ex.add_note(f"Add a library reference to the architecture or entity using a library clause like: 'library {libraryIdentifier};'.")
						raise ex

					try:
						library = self._libraries[normalizedLibraryIdentifier]
					except KeyError as cause:
						ex = EntityInstantiationLibraryNotFoundError(
							f"Referenced library '{libraryIdentifier}' in direct entity instantiation '{instance.Label}: "
							f"entity {libraryName.Identifier}.{entityName.Identifier}' not found in design.",
							instantiation=instance
						)
						ex.add_note(f"No design units were parsed into library '{libraryIdentifier}'. Thus it doesn't exist in design.")
						raise ex from cause

					try:
						entity = library._entities[instance.Entity.Name.NormalizedIdentifier]
					except KeyError as cause:
						ex = InstantiatedEntityNotFoundError(
							f"Referenced entity '{entityName.Identifier}' in direct entity instantiation '{instance.Label}: "
							f"entity {libraryName.Identifier}.{entityName.Identifier}' not found in "
							f"{'working ' if libraryName.NormalizedIdentifier == 'work' else ''}library '{libraryIdentifier}'.",
							instantiation=instance,
							libraryName=libraryIdentifier
						)
						libs = [library.Identifier for library in self._libraries.values() for entityIdentifier in library._entities.keys() if entityIdentifier == instance.Entity.Name.NormalizedIdentifier]
						if libs:
							ex.add_note(f"Found entity '{instance.Entity!s}' in other libraries: {', '.join(libs)}")
						raise ex from cause

					instance.Entity.Entity = entity

					dependency = architecture._dependencyVertex.EdgeToVertex(entity._dependencyVertex, edgeValue=instance)
					dependency["kind"] = DependencyGraphEdgeKind.EntityInstantiation

				elif isinstance(instance, ComponentInstantiation):
					component = instance._parent._namespace.FindComponent(instance.Component)

					instance.Component.Component = component

					dependency = architecture._dependencyVertex.EdgeToVertex(
						component._dependencyVertex,
						edgeValue=instance
					)
					dependency["kind"] = DependencyGraphEdgeKind.ComponentInstantiation
					if component.IsBlackbox:
						WarningCollector.Raise(BlackboxWarning(
							f"Blackbox caused by '{instance.Label}: {instance.Component.Name}'.",
							instance=instance,
							component=component
						))

				elif isinstance(instance, ConfigurationInstantiation):
					WarningCollector.Raise(NotImplementedWarning(
						f"Configuration instantiation of '{instance.Label}: {instance.Configuration}'.",
						item=instance
					))

	def IndexPackages(self) -> None:
		"""
		Index all declared items in all packages in all libraries.

		.. rubric:: Algorithm

		1. Iterate all libraries:

		   1. Iterate all packages |br|
		      |rarr| :meth:`pyVHDLModel.Library.IndexPackages`

		      * Index all declared items in that package. |br|
		        |rarr| :meth:`pyVHDLModel.DesignUnit.Package.IndexDeclaredItems`

		.. seealso::

		   :meth:`IndexPackageBodies`
		     Index all declared items in all package bodies in all libraries.
		   :meth:`IndexEntities`
		     Index all declared items in all entities in all libraries.
		   :meth:`IndexArchitectures`
		     Index all declared items in all architectures in all libraries.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		for library in self._libraries.values():
			library.IndexPackages()

	def IndexPackageBodies(self) -> None:
		"""
		Index all declared items in all package bodies in all libraries.

		.. rubric:: Algorithm

		1. Iterate all libraries:

		   1. Iterate all package bodies |br|
		      |rarr| :meth:`pyVHDLModel.Library.IndexPackageBodies`

		      * Index all declared items in that package body. |br|
		        |rarr| :meth:`pyVHDLModel.DesignUnit.PackageBody.IndexDeclaredItems`

		.. seealso::

		   :meth:`IndexPackages`
		     Index all declared items in all packages in all libraries.
		   :meth:`IndexEntities`
		     Index all declared items in all entities in all libraries.
		   :meth:`IndexArchitectures`
		     Index all declared items in all architectures in all libraries.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		for library in self._libraries.values():
			library.IndexPackageBodies()

	def LinkDeferredConstants(self) -> None:
		"""
		Link the deferred constants of all packages in all libraries to their full declarations.

		.. rubric:: Algorithm

		1. Iterate all libraries:

		   1. Iterate all packages declaring deferred constants |br|
		      |rarr| :meth:`pyVHDLModel.Library.LinkDeferredConstants`

		      * Report a :exc:`~pyVHDLModel.Warning.DeferredConstantWarning` per deferred constant, if the package has no
		        package body.
		      * Link the deferred constants to the constant declarations of the package body. |br|
		        |rarr| :meth:`pyVHDLModel.DesignUnit.PackageBody.LinkDeclaredItemsToPackage`

		:raises UnhandledCriticalWarningError: If a deferred constant has no full declaration and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DeferredConstantWarning`.
		"""
		for library in self._libraries.values():
			library.LinkDeferredConstants()

	def IndexEntities(self) -> None:
		"""
		Index all declared items in all entities in all libraries.

		.. rubric:: Algorithm

		1. Iterate all libraries:

		   1. Iterate all entities |br|
		      |rarr| :meth:`pyVHDLModel.Library.IndexEntities`

		      * Index all declared items in that entity. |br|
		        |rarr| :meth:`pyVHDLModel.DesignUnit.Entity.IndexDeclaredItems`

		.. seealso::

		   :meth:`IndexPackages`
		     Index all declared items in all packages in all libraries.
		   :meth:`IndexPackageBodies`
		     Index all declared items in all package bodies in all libraries.
		   :meth:`IndexArchitectures`
		     Index all declared items in all architectures in all libraries.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		for library in self._libraries.values():
			library.IndexEntities()

	def IndexArchitectures(self) -> None:
		"""
		Index all declared items in all architectures in all libraries.

		.. rubric:: Algorithm

		1. Iterate all libraries:

		   1. Iterate all architectures |br|
		      |rarr| :meth:`pyVHDLModel.Library.IndexArchitectures`

		      * Index all declared items in that architecture. |br|
		        |rarr| :meth:`pyVHDLModel.DesignUnit.Architecture.IndexDeclaredItems`

		.. seealso::

		   :meth:`IndexPackages`
		     Index all declared items in all packages in all libraries.
		   :meth:`IndexPackageBodies`
		     Index all declared items in all package bodies in all libraries.
		   :meth:`IndexEntities`
		     Index all declared items in all entities in all libraries.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		for library in self._libraries.values():
			library.IndexArchitectures()

	def CreateHierarchyGraph(self) -> None:
		"""
		Create the hierarchy graph from dependency graph.

		.. rubric:: Algorithm

		1. Iterate all vertices corresponding to entities and architectures in the dependency graph:

		   * Copy these vertices to the hierarchy graph and create a bidirectional linking. |br|
		     In addition, set the referenced design unit's :attr:`~pyVHDLModel.DesignUnit.DesignUnit._hierarchyVertex`
		     field to reference the copied vertex.

		     * Add a key-value-pair called ``hierarchyVertex`` to the dependency graph's vertex.
		     * Add a key-value-pair called ``dependencyVertex`` to the hierarchy graph's vertex.

		2. Iterate all architecture vertices of the hierarchy graph and the outbound edges of their dependency vertices:

		   * Copy an implementation edge in reverse direction: from the entity to the architecture.
		   * Copy an entity or component instantiation edge in the same direction, from the architecture to the
		     instantiated entity; a component instantiation leads to the entities the component is bound to
		     (:attr:`~pyVHDLModel.DependencyGraphEdgeKind.EntityBinding`), a blackbox component to none. An edge to an
		     entity, which the architecture already has, isn't copied.

		   The copied edge has the key-value-pair ``kind`` of the dependency edge.
		"""
		# Copy all entity and architecture vertices from dependency graph to hierarchy graph and double-link them
		entityArchitectureFilter = lambda v: v["kind"] in DependencyGraphVertexKind.Entity | DependencyGraphVertexKind.Architecture
		for vertex in self._dependencyGraph.IterateVertices(predicate=entityArchitectureFilter):
			hierarchyVertex = vertex.Copy(self._hierarchyGraph, copyDict=True, linkingKeyToOriginalVertex="dependencyVertex", linkingKeyFromOriginalVertex="hierarchyVertex")
			vertex.Value._hierarchyVertex = hierarchyVertex

		bindingFilter = lambda e: e["kind"] is DependencyGraphEdgeKind.EntityBinding

		# Copy implementation edges from
		for hierarchyArchitectureVertex in self._hierarchyGraph.IterateVertices(predicate=lambda v: v["kind"] is DependencyGraphVertexKind.Architecture):
			for dependencyEdge in hierarchyArchitectureVertex["dependencyVertex"].IterateOutboundEdges():
				kind: DependencyGraphEdgeKind = dependencyEdge["kind"]
				if DependencyGraphEdgeKind.Implementation in kind:
					hierarchyDestinationVertex = dependencyEdge.Destination["hierarchyVertex"]
					newEdge =                    hierarchyArchitectureVertex.EdgeFromVertex(hierarchyDestinationVertex)
					newEdge["kind"] =            kind
				elif DependencyGraphEdgeKind.Instantiation in kind and DependencyGraphEdgeKind.Package not in kind:
					if kind is DependencyGraphEdgeKind.ComponentInstantiation:
						entityVertices = dependencyEdge.Destination.IterateSuccessorVertices(predicate=bindingFilter)
					else:
						entityVertices = (dependencyEdge.Destination, )

					for entityVertex in entityVertices:
						hierarchyDestinationVertex = entityVertex["hierarchyVertex"]

						# FIXME: avoid parallel edges, to graph can be converted to a tree until "real" hierarchy is computed
						#        (unrole generics and blocks)
						if hierarchyArchitectureVertex.HasEdgeToDestination(hierarchyDestinationVertex):
							continue

						newEdge =         hierarchyArchitectureVertex.EdgeToVertex(hierarchyDestinationVertex)
						newEdge["kind"] = kind

	def ComputeCompileOrder(self) -> None:
		"""
		Compute the compile order of the design's documents and the order of analysis of their design units from the
		dependency graph.

		.. rubric:: Algorithm

		1. Iterate the edges of the dependency graph, which make a design unit depend on another one: an implementation,
		   an instantiation, a use clause or a context reference. The destination of a component instantiation is the
		   design unit declaring the component, not the entity the component is bound to.
		2. Skip the edge, if the destination is part of a predefined library built by pyVHDLModel
		   (:attr:`Library.IsPredefined`): such a design unit has no document to compile. A library ``std`` or ``ieee``
		   read from source files is ordered like any other library, although its vertices are ``predefined``.
		3. Add an edge from the document of the source design unit to the document of the destination design unit in the
		   compile-order graph (:data:`CompileOrderGraph`), unless both are the same document or the edge exists.
		4. Add the same edge, of kind :data:`DependencyGraphEdgeKind.CompileOrder`, between the two document vertices of
		   the dependency graph (:data:`DependencyGraph`).
		5. Iterate the strongly connected components of the compile-order graph
		   (:meth:`~pyTooling.Graph.BaseGraph.IterateStronglyConnectedComponents`): documents depending on each other in a
		   cycle are one component. Store the cycles as key-value-pair ``cycles`` of the compile-order graph, each a tuple
		   of documents in the order of the design.
		6. Iterate the strongly connected components of the design units in the dependency graph: a component follows the
		   components it depends on. The design units of a cycle are sorted in the order of their documents. The design
		   units with declared items are the order of analysis of the object analysis (:meth:`AnalyzeObjects`).
		7. Mark the compile-order graph as computed (key-value-pair ``computed``). Documents without dependencies between
		   them have no edges; they may be compiled in any order.
		8. Report each cycle of documents as :exc:`~pyVHDLModel.Warning.CompileOrderCycleWarning`, each cycle of design
		   units as :exc:`~pyVHDLModel.Warning.DesignUnitCycleWarning`.
		9. Report each design unit referencing primary units declared after it in the same document as
		   :exc:`~pyVHDLModel.Warning.DesignUnitOrderWarning`, unless they depend on each other in a cycle.

		:raises UnhandledCriticalWarningError: If documents depend on each other in a cycle, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.CompileOrderCycleWarning`.
		:raises UnhandledCriticalWarningError: If design units depend on each other in a cycle, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DesignUnitCycleWarning`.
		:raises UnhandledCriticalWarningError: If a design unit references a primary unit declared after it in the same
		                                       document, and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DesignUnitOrderWarning`.
		"""
		def predicate(edge: Edge) -> bool:
			"""
			Select the dependency edges, which make a design unit depend on another design unit.

			:param edge: The edge of the dependency graph.
			:returns:    ``True``, if the edge is an implementation, an instantiation, a use clause or a context reference.
			"""
			return (
				DependencyGraphEdgeKind.Implementation in edge["kind"] or
				DependencyGraphEdgeKind.Instantiation in edge["kind"] or
				DependencyGraphEdgeKind.UseClause in edge["kind"] or
				DependencyGraphEdgeKind.ContextReference in edge["kind"]
			)

		sameDocument = []
		for edge in self._dependencyGraph.IterateEdges(predicate=predicate):
			sourceUnit =      edge.Source.Value
			destinationUnit = edge.Destination.Value
			if isinstance(destinationUnit, Component):
				destinationUnit = destinationUnit.GetAncestor(DesignUnit)

			if destinationUnit._parent.IsPredefined:
				continue

			sourceDocument:      Document = sourceUnit.Document
			destinationDocument: Document = destinationUnit.Document

			sourceVertex =      sourceDocument._compileOrderVertex
			destinationVertex = destinationDocument._compileOrderVertex

			# Don't add self-edges
			if sourceVertex is destinationVertex:
				if isinstance(destinationUnit, PrimaryUnit):
					sameDocument.append((sourceUnit, destinationUnit))

				continue
			# Don't add parallel edges
			elif sourceVertex.HasEdgeToDestination(destinationVertex):
				continue

			e = sourceVertex.EdgeToVertex(destinationVertex)
			e["kind"] = DependencyGraphEdgeKind.CompileOrder

			e = sourceVertex["dependencyVertex"].EdgeToVertex(destinationVertex["dependencyVertex"])
			e["kind"] = DependencyGraphEdgeKind.CompileOrder

		documentCycles = tuple(
			tuple(vertex.Value for vertex in component)
			for component in self._compileOrderGraph.IterateStronglyConnectedComponents() if len(component) > 1
		)

		def isAnalyzed(vertex: Vertex) -> bool:
			"""
			Select the design units to analyze, which aren't in a predefined library, and the components connecting them.

			:param vertex: The vertex of the dependency graph.
			:returns:      ``True``, if the vertex is such a design unit or a component.
			"""
			value = vertex.Value
			return isinstance(value, Component) or (isinstance(value, DesignUnit) and not value._parent.IsPredefined)

		# An instantiated component leads to the design unit declaring it.
		components = self._dependencyGraph.IterateStronglyConnectedComponents(
			vertexPredicate=isAnalyzed,
			edgePredicate=lambda e: predicate(e) or DependencyGraphEdgeKind.DeclaredIn in e["kind"]
		)
		designUnitCycles =    []
		self._analysisOrder = analysisOrder = []
		for component in components:
			designUnits = [vertex.Value for vertex in component if isinstance(vertex.Value, DesignUnit)]
			if len(designUnits) > 1:
				designUnits.sort(key=lambda u: (self._documents.index(u._document), u._document._designUnits.index(u)))
				designUnitCycles.append(tuple(designUnits))

			for designUnit in designUnits:
				if isinstance(designUnit, (Package, PackageBody, Entity, Architecture)):
					analysisOrder.append(designUnit)

		self._compileOrderGraph["cycles"] =   documentCycles
		self._compileOrderGraph["computed"] = True

		for documents in documentCycles:
			names = ", ".join(f"'{document._path}'" for document in documents)
			warning = CompileOrderCycleWarning(
				f"Documents {names} depend on each other in a cycle: they have no compile order.",
				documents=documents
			)
			warning.add_note("Move design units between the documents, so they don't depend on each other.")
			WarningCollector.Raise(warning)

		for cycle in designUnitCycles:
			names = ", ".join(f"'{designUnit!r}'" for designUnit in cycle)
			warning = DesignUnitCycleWarning(
				f"Design units {names} depend on each other in a cycle: they have no order of analysis.",
				designUnits=cycle
			)
			warning.add_note("A design unit is analyzed after the primary units it references (IEEE Std 1076-2008, 13.5).")
			WarningCollector.Raise(warning)

		cycleIndices = {designUnit: index for index, cycle in enumerate(designUnitCycles) for designUnit in cycle}
		positions =    {}
		for document in self._documents:
			for designUnit in document._designUnits:
				positions[designUnit] = len(positions)

		laterUnits = {}
		for designUnit, primaryUnit in sameDocument:
			if positions[primaryUnit] <= positions[designUnit]:
				continue
			elif designUnit in cycleIndices and cycleIndices[designUnit] == cycleIndices.get(primaryUnit):
				continue

			laterUnits.setdefault(designUnit, set()).add(primaryUnit)

		for designUnit in sorted(laterUnits, key=positions.__getitem__):
			primaryUnits = tuple(sorted(laterUnits[designUnit], key=positions.__getitem__))
			names =        ", ".join(f"{getTypeName(unit)} '{unit._identifier}'" for unit in primaryUnits)
			warning =      DesignUnitOrderWarning(
				f"{getTypeName(designUnit)} '{designUnit._identifier}' references {names} declared after it in document "
				f"'{designUnit._document._path}'.",
				designUnit=designUnit,
				primaryUnits=primaryUnits
			)
			warning.add_note("Design units are analyzed in the order of their declaration (IEEE Std 1076-2008, 13.1, 13.5).")
			warning.add_note("Declare the design unit after the design units it references.")
			WarningCollector.Raise(warning)

	def AnalyzeObjects(self) -> None:
		"""
		Analyze the types and objects of the design.

		It runs after the dependency analysis (:meth:`AnalyzeDependencies`), which links the use clauses and computes the
		compile order.

		.. rubric:: Algorithm

		1. Resolve the type marks of all declarations and the generic maps of the package instantiations. |br|
		   |rarr| :meth:`ResolveTypeMarks`
		2. Create the implicit operations of all full types and index them in the namespaces. |br|
		   |rarr| :meth:`IndexImplicitOperations`
		3. Resolve the names of the aliases with a signature to the selected overloads. |br|
		   |rarr| :meth:`ResolveAliasSignatures`
		4. Resolve the resolution function names of the subtype indications. |br|
		   |rarr| :meth:`ResolveResolutionFunctions`

		.. todo::

		   * Resolve the names in expressions, e.g. constants and generics in ranges and constraints, or signal attributes.
		   * Build the type and object graph (:attr:`ObjectGraph`) from these references.
		   * Wire the signals into a netlist.

		:raises UnhandledCriticalWarningError: If a type mark can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the name of an alias can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If an incomplete type has no full type declaration, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.IncompleteTypeWarning`.
		:raises UnhandledCriticalWarningError: If no overload matches the signature of an alias, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If a resolution function name or a record element of a record resolution
		                                       can't be resolved, and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects the :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If the generic map aspect of a package instantiation doesn't fit the generics
		                                       of its uninstantiated package, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.GenericMapWarning`.
		"""
		self.ResolveTypeMarks()
		self.IndexImplicitOperations()
		self.ResolveAliasSignatures()
		self.ResolveResolutionFunctions()

	def ResolveTypeMarks(self) -> None:
		"""
		Resolve the type marks of all declarations in the design.

		It's the first step of :meth:`AnalyzeObjects`, after the use clauses are linked. Each type mark is looked up at its
		place (:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.LookupName`), so the visibility rules apply: e.g. a type
		declared after the place isn't visible, and conflicting use clauses make a type mark ambiguous. A resolved type mark
		references the type, the subtype or the generic type (:attr:`~pyVHDLModel.Symbol.Symbol.Reference`); a type mark
		denoting an alias of a type references the type. Resolving again yields the same references, as long as the design
		isn't changed; after a change, :meth:`Analyze` links the use clauses again.

		.. rubric:: Algorithm

		1. Iterate the design units of the predefined libraries (:attr:`Library.IsPredefined`), then the design units of all
		   documents in their order of analysis (:meth:`ComputeCompileOrder`), so a package is resolved before its users.
		2. Resolve the references of each design unit itself (:meth:`~pyVHDLModel.Base.ModelEntity.ResolveReferences`):
		   a package instantiation associates the generics of its uninstantiated package with their actuals and resolves
		   the references of its copies (:meth:`PackageInstantiation.ResolveReferences
		   <pyVHDLModel.Instantiation.PackageInstantiation.ResolveReferences>`), before the design units using it resolve
		   their type marks.
		3. Iterate the declarative regions of each design unit, the outermost first
		   (:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.IterateDeclarationRegions`):

		   1. Index the declared items of a region not indexed yet, e.g. a process or a subprogram.
		   2. Iterate the region's declarations in declaration order; each resolves its references
		      (:meth:`~pyVHDLModel.Base.ModelEntity.ResolveReferences`):

		      * Every declaration resolves its type marks (:meth:`~pyVHDLModel.Base.ModelEntity.IterateTypeMarks`) by the
		        region looking them up (:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveTypeMark`).
		      * An incomplete type reports, if no full type declaration follows in its region
		        (:meth:`~pyVHDLModel.Type.AnonymousType.ResolveReferences`).
		      * An alias without a subtype indication resolves its name
		        (:meth:`~pyVHDLModel.Declaration.Alias.ResolveReferences`).
		      * A subtype sets its base type (:attr:`~pyVHDLModel.Type.Subtype.BaseType`): the resolved type, or the base
		        type of the resolved subtype.

		.. seealso::

		   :meth:`ResetAnalysis`
		     Reset everything an analysis derived, including the references of type marks.

		:raises UnhandledCriticalWarningError: If a type mark can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the name of an alias can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If an incomplete type has no full type declaration, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.IncompleteTypeWarning`.
		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		:raises UnhandledCriticalWarningError: If the generic map aspect of a package instantiation doesn't fit the generics
		                                       of its uninstantiated package, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.GenericMapWarning`.
		"""
		for designUnit in self._DesignUnitsInAnalysisOrder():
			designUnit.ResolveReferences(designUnit, designUnit)
			for region in designUnit.IterateDeclarationRegions():
				if not region._areDeclaredItemsIndexed:
					region.IndexDeclaredItems()

				for item in region._Declarations():
					item.ResolveReferences(designUnit, region)

	def _DesignUnitsInAnalysisOrder(self) -> list[DesignUnit]:
		"""
		Return the design units with declared items in the order the object analysis visits them: the design units of the
		predefined libraries (:attr:`Library.IsPredefined`), then those of all documents in the order of analysis computed
		by :meth:`ComputeCompileOrder`.

		:returns: List of design units.
		"""
		designUnits = []
		for library in self._libraries.values():
			if library.IsPredefined:
				designUnits.extend(library.IterateDesignUnits(DesignUnitKind.WithDeclaredItems))

		designUnits.extend(self._analysisOrder)
		return designUnits

	def IndexImplicitOperations(self) -> None:
		"""
		Create the implicit operations of all full types (:attr:`~pyVHDLModel.Type.FullType.ImplicitOperations`) and index
		them in the namespaces.

		It's the second step of :meth:`AnalyzeObjects`, after the type marks are resolved (:meth:`ResolveTypeMarks`): the
		operations an array type declares depend on its element type.

		.. rubric:: Algorithm

		1. Resolve the type marks of the implicit operations of the anonymous types of ``std.standard``
		   (:attr:`Standard.AnonymousTypes <pyVHDLModel.STD.StandardPkg.Standard.AnonymousTypes>`) and add the operations
		   to its namespace. A use clause imports them as declarations of the package
		   (:meth:`Standard.IterateDeclarations <pyVHDLModel.STD.StandardPkg.Standard.IterateDeclarations>`).
		2. Iterate the design units in the order of :meth:`ResolveTypeMarks` and their declarative regions: resolve the
		   type marks of the implicit operations of each full type declared in a region, which name a type of
		   ``std.standard`` (:meth:`~pyVHDLModel.Type.FullType.ResolveImplicitOperationTypeMarks`), and add the operations
		   to the region's namespace (:meth:`~pyVHDLModel.Namespace.Namespace.AddImplicitOperations`). A scalar type
		   resolves the type marks of its range record too (:data:`~pyVHDLModel.Type.ScalarType.RangeRecord`), whose
		   operations are added with those of the type. A package instantiation resolves those of its copied full types
		   (:attr:`PackageInstantiation.Copies <pyVHDLModel.Instantiation.PackageInstantiation.Copies>`); a use clause
		   imports their implicit operations.
		3. Index the implicit operations of the full types declared in each package instantiation
		   (:meth:`~pyVHDLModel.Instantiation.PackageInstantiation.IndexImplicitOperations`), so an expanded name like
		   ``work.p."="`` denotes them.
		4. Iterate them again: import the implicit operations of the full types imported into each region's namespace by
		   a use clause (:meth:`~pyVHDLModel.Namespace.Namespace.ImportImplicitOperations`), those of a scalar type's range
		   record with the type.

		.. seealso::

		   :meth:`ResetAnalysis`
		     Reset everything an analysis derived, including the implicit operations in the namespaces.

		:raises LibraryNotFoundError:          If the design has no library ``std``. |br|
		                                       Call :meth:`LoadStdLibrary` before.
		:raises UnhandledCriticalWarningError: If a range record names ``DIRECTION``, which ``std.standard`` of
		                                       VHDL-2008 doesn't declare, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		"""
		if (std := self._libraries.get("std")) is None:
			ex = LibraryNotFoundError("Library 'std' not found in design.", libraryName="std")
			ex.add_note("Call 'LoadStdLibrary()' before analyzing a design.")
			raise ex

		standard = std._packages["standard"]
		for anonymousType in standard._anonymousTypes.values():
			anonymousType.ResolveImplicitOperationTypeMarks(standard)
			standard._namespace.AddImplicitOperations(anonymousType)

		designUnits = self._DesignUnitsInAnalysisOrder()
		for designUnit in designUnits:
			if isinstance(designUnit, PackageInstantiation):
				for copy in designUnit._copies.values():
					if isinstance(copy, FullType):
						copy.ResolveImplicitOperationTypeMarks(standard)

			for region in designUnit.IterateDeclarationRegions():
				for item in region._Declarations():
					if isinstance(item, FullType):
						item.ResolveImplicitOperationTypeMarks(standard)
						region._namespace.AddImplicitOperations(item)

		for designUnit in designUnits:
			if isinstance(designUnit, PackageInstantiation):
				designUnit.IndexImplicitOperations()

		for designUnit in designUnits:
			for region in designUnit.IterateDeclarationRegions():
				region._namespace.ImportImplicitOperations()

	def ResolveAliasSignatures(self) -> None:
		"""
		Resolve the names of all aliases with a signature to the overload of the same parameter and result type profile.

		It's the third step of :meth:`AnalyzeObjects`, after the type marks are resolved (:meth:`ResolveTypeMarks`) and the
		implicit operations are indexed (:meth:`IndexImplicitOperations`): the type profiles of all overloads are known
		then, the implicit operations' too.

		.. rubric:: Algorithm

		1. Iterate the design units in the order of :meth:`ResolveTypeMarks`:

		   * A package instantiation resolves the references of its copies again (:meth:`PackageInstantiation.ResolveCopies
		     <pyVHDLModel.Instantiation.PackageInstantiation.ResolveCopies>`): the uninstantiated package precedes it, so
		     the names of its aliases with a signature are resolved.
		   * Iterate the declarative regions of the design unit: resolve the name of each alias declared in a region
		     (:meth:`~pyVHDLModel.Declaration.Alias.ResolveSignature`).

		:raises UnhandledCriticalWarningError: If the name of an alias can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If no overload matches the signature of an alias, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		"""
		for designUnit in self._DesignUnitsInAnalysisOrder():
			if isinstance(designUnit, PackageInstantiation):
				designUnit.ResolveCopies()

			for region in designUnit.IterateDeclarationRegions():
				for item in region._Declarations():
					if isinstance(item, Alias):
						item.ResolveSignature(region)

	def ResolveResolutionFunctions(self) -> None:
		"""
		Resolve the resolution function names of all subtype indications to the functions resolving their types (IEEE Std
		1076-2008, 4.6).

		It's the fourth step of :meth:`AnalyzeObjects`, after the type marks are resolved (:meth:`ResolveTypeMarks`), the
		implicit operations are indexed (:meth:`IndexImplicitOperations`) and the aliases with a signature are resolved
		(:meth:`ResolveAliasSignatures`): the base types of the subtype indications and of the functions' parameters and
		results are known then, an implicit operation can be a resolution function (e.g. ``maximum`` of
		``integer_vector``), and so can an alias of a function.

		.. rubric:: Algorithm

		1. Iterate the design units in the order of :meth:`ResolveTypeMarks`, their declarative regions and the regions'
		   declarations; resolve the resolution indication of each type mark of a declaration
		   (:meth:`~pyVHDLModel.Base.ModelEntity.IterateTypeMarks`,
		   :meth:`SubtypeSymbol.ResolveResolutionFunctions <pyVHDLModel.Symbol.SubtypeSymbol.ResolveResolutionFunctions>`):

		   * A resolution function name resolves the base type of its subtype indication: it references the first function
		     of its name visible at the declaration, which resolves the type
		     (:meth:`Function.IsResolutionFunctionOf <pyVHDLModel.Subprogram.Function.IsResolutionFunctionOf>`).
		   * An array element resolution resolves the element type of an array type.
		   * A record resolution resolves each named record element's type; the record element symbol references the
		     record element.

		.. seealso::

		   :meth:`ResetAnalysis`
		     Reset everything an analysis derived, including the references of resolution function names.

		:raises UnhandledCriticalWarningError: If a resolution function name or a record element of a record resolution
		                                       can't be resolved, and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects the :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		"""
		for designUnit in self._DesignUnitsInAnalysisOrder():
			for region in designUnit.IterateDeclarationRegions():
				for item in region._Declarations():
					for typeMarkRegion, place, typeMark in item.IterateTypeMarks(region):
						typeMark.ResolveResolutionFunctions(typeMarkRegion, place)

	def AnalyzeStatements(self) -> None:
		"""
		Analyze the statements of the design.

		It runs after the analysis of the types and objects (:meth:`AnalyzeObjects`).

		.. rubric:: Algorithm

		1. Link the next and exit statements to the loop statements they control. |br|
		   |rarr| :meth:`LinkLoopControlStatements`

		.. todo::

		   * Resolve the names in the expressions of statements.

		:raises UnhandledCriticalWarningError: If the loop label of a next or exit statement doesn't denote an enclosing
		                                       loop statement, or a next or exit statement without loop label isn't
		                                       inside a loop statement, and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects the :exc:`~pyVHDLModel.Warning.LoopControlWarning`.
		"""
		self.LinkLoopControlStatements()

	def LinkLoopControlStatements(self) -> None:
		"""
		Link the next and exit statements of all processes and subprograms to the loop statements they control (IEEE Std
		1076-2008, 10.11 and 10.12).

		It's the first step of :meth:`AnalyzeStatements`. A loop label is a label of the process or subprogram containing
		the statement, so the link needs no other design unit.

		.. rubric:: Algorithm

		1. Iterate the design units having declared items, their declarative regions and the next and exit statements of
		   the processes and subprograms among them
		   (:meth:`~pyVHDLModel.Sequential.SequentialStatementsMixin.IterateLoopControlStatements`); link each statement
		   to its loop statement
		   (:meth:`LoopControlStatement.LinkLoop <pyVHDLModel.Sequential.LoopControlStatement.LinkLoop>`):

		   * A statement with a loop label references the enclosing loop statement of that label
		     (:data:`LoopSymbol.Loop <pyVHDLModel.Symbol.LoopSymbol.Loop>`).
		   * A statement without loop label controls the innermost enclosing loop statement.

		.. seealso::

		   :meth:`ResetAnalysis`
		     Reset everything an analysis derived, including the links of next and exit statements.

		:raises UnhandledCriticalWarningError: If the loop label of a next or exit statement doesn't denote an enclosing
		                                       loop statement, or a next or exit statement without loop label isn't
		                                       inside a loop statement, and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects the :exc:`~pyVHDLModel.Warning.LoopControlWarning`.
		"""
		for designUnit in self.IterateDesignUnits(DesignUnitKind.WithDeclaredItems):
			for region in designUnit.IterateDeclarationRegions():
				if isinstance(region, SequentialStatementsMixin):
					for statement in region.IterateLoopControlStatements():
						statement.LinkLoop()

	def IterateDocumentsInCompileOrder(self) -> Generator[Document, None, None]:
		"""
		Iterate all document in compile-order.

		.. rubric:: Algorithm

		* Check if the compile order was computed (:meth:`ComputeCompileOrder`) and has no cycle (key-value-pair
		  ``cycles`` of the compile-order graph).

		1. Iterate compile-order graph in topological order. |br|
		   :meth:`pyTooling.Graph.Graph.IterateTopologically`

		   * yield the compiler-order vertex' referenced document.

		:returns:                             A generator to iterate all documents in compile-order in the design.
		:raises CompileOrderNotComputedError: If compile-order was not computed. |br|
		                                      Call :meth:`Analyze` or :meth:`AnalyzeDependencies` before.
		:raises CompileOrderCycleError:       If documents depend on each other in a cycle, so no compile order exists.

		.. seealso::

		   .. todo:: missing text

		      :meth:`pyVHDLModel.Design.ComputeCompileOrder`
		"""
		if "computed" not in self._compileOrderGraph:
			ex = CompileOrderNotComputedError("Compile order is not yet computed from dependency graph.")
			ex.add_note("Call 'Analyze()' or 'AnalyzeDependencies()' before 'IterateDocumentsInCompileOrder()'.")
			raise ex
		elif len(cycles := self._compileOrderGraph["cycles"]) > 0:
			ex = CompileOrderCycleError(
				f"Compile order has {len(cycles)} cycle(s): documents depend on each other.",
				cycles=cycles
			)
			for documents in cycles:
				ex.add_note(f"Cycle: {', '.join(str(document._path) for document in documents)}")
			raise ex

		for compileOrderNode in self._compileOrderGraph.IterateTopologically():
			yield compileOrderNode.Value

	def GetUnusedDesignUnits(self) -> list[DesignUnit]:
		"""
		Compute the design units, which no other design unit uses.

		.. attention::

		   Not implemented yet: it reports a :exc:`~pyVHDLModel.Warning.NotImplementedWarning` and returns ``None``.

		:returns: ``None``, not implemented yet.
		"""
		WarningCollector.Raise(NotImplementedWarning("Compute unused design units."))

	def __repr__(self) -> str:
		"""
		Formats a representation of the design.

		**Format:** ``Document: 'my_design'``

		:returns: String representation of the design.
		"""
		return f"Design: {self._name}"

	__str__ = __repr__


@export
class Library(ModelEntity, NamedEntityMixin, DocumentedEntityMixin, AllowBlackboxMixin):
	"""
	A ``Library`` represents a VHDL library. It contains all *primary* and *secondary* design units.

	.. seealso::

	   * :class:`Predefined library <pyVHDLModel.Predefined.PredefinedLibrary>`
	"""

	_contexts:       dict[str, Context]                  #: Dictionary of all contexts defined in a library.
	_configurations: dict[str, Configuration]            #: Dictionary of all configurations defined in a library.
	_entities:       dict[str, Entity]                   #: Dictionary of all entities defined in a library.
	_architectures:  dict[str, dict[str, Architecture]]  #: Dictionary of all architectures defined in a library.
	_packages:       dict[str, Package]                  #: Dictionary of all packages defined in a library.
	_packageBodies:  dict[str, PackageBody]              #: Dictionary of all package bodies defined in a library.

	_dependencyVertex: Vertex  #: Reference to the vertex in the dependency graph representing the library. |br| This reference is set by :meth:`~pyVHDLModel.Design.CreateDependencyGraph`.

	def __init__(
		self,
		identifier:    str,
		documentation: Nullable[str] = None,
		allowBlackbox: Nullable[bool] = None,
		parent:        Nullable[ModelEntity] = None
	) -> None:
		"""
		Initialize a VHDL library.

		:param identifier:    Name of the VHDL library.
		:param documentation: Optional, documentation of this VHDL library, if the caller has one to supply.
		                      Default: ``None``, no documentation.
		:param allowBlackbox: Optional, specify if blackboxes are allowed in this design.
		                      Default: ``None``, inherited from the parent.
		:param parent:        Optional, the parent model entity (design) of this VHDL library. Default: ``None``, no parent.
		"""
		super().__init__(parent)
		NamedEntityMixin.__init__(self, identifier)
		DocumentedEntityMixin.__init__(self, documentation)
		AllowBlackboxMixin.__init__(self, allowBlackbox)

		self._contexts =        {}
		self._configurations =  {}
		self._entities =        {}
		self._architectures =   {}
		self._packages =        {}
		self._packageBodies =   {}

		self._dependencyVertex = None

	@property
	def Documentation(self) -> Nullable[str]:
		"""
		Property to access the library's documentation (:attr:`_documentation`).

		.. hint::

		   Unlike every other documented entity, a library's documentation cannot come from VHDL source:
		   the language has no library declaration to attach a comment to. It is therefore settable, so a
		   caller can supply one from elsewhere - a compile-order file, a project description, ...

		:returns: Associated documentation of this VHDL library.
		"""
		return self._documentation

	@Documentation.setter
	def Documentation(self, documentation: Nullable[str]) -> None:
		self._documentation = documentation

	@readonly
	def Contexts(self) -> dict[str, Context]:
		"""
		Read-only property to access the dictionary of all context declarations in this library (:attr:`_contexts`).

		:returns: Dictionary of all contexts, indexed by normalized identifier.
		"""
		return self._contexts

	@readonly
	def Configurations(self) -> dict[str, Configuration]:
		"""
		Read-only property to access the dictionary of all configuration declarations in this library (:attr:`_configurations`).

		:returns: Dictionary of all configurations, indexed by normalized identifier.
		"""
		return self._configurations

	@readonly
	def Entities(self) -> dict[str, Entity]:
		"""
		Read-only property to access the dictionary of all entity declarations in this library (:attr:`_entities`).

		:returns: Dictionary of all entities, indexed by normalized identifier.
		"""
		return self._entities

	@readonly
	def Architectures(self) -> dict[str, dict[str, Architecture]]:
		"""
		Read-only property to access the dictionary of all architecture declarations in this library (:attr:`_architectures`).

		:returns: Dictionary of all architectures, indexed by normalized entity identifier, then by normalized
		          architecture identifier.
		"""
		return self._architectures

	@readonly
	def Packages(self) -> dict[str, Package]:
		"""
		Read-only property to access the dictionary of all package declarations in this library (:attr:`_packages`).

		:returns: Dictionary of all packages, indexed by normalized identifier.
		"""
		return self._packages

	@readonly
	def PackageBodies(self) -> dict[str, PackageBody]:
		"""
		Read-only property to access the dictionary of all package body declarations in this library (:attr:`_packageBodies`).

		:returns: Dictionary of all package bodies, indexed by normalized identifier.
		"""
		return self._packageBodies

	@readonly
	def IsPredefined(self) -> bool:
		"""
		Check if the library is a predefined library built by pyVHDLModel.

		A predefined library is a :class:`~pyVHDLModel.Predefined.PredefinedLibrary`, e.g. ``std``.

		Its declarations are complete when constructed, e.g. a subtype has its base type, so an analysis neither resolves
		nor resets them. A library ``std`` or ``ieee`` read from VHDL source files isn't predefined in this sense.

		:returns: ``False``
		"""
		return False

	@readonly
	def DependencyVertex(self) -> Vertex:
		"""
		Read-only property to access the corresponding dependency vertex (:attr:`_dependencyVertex`).

		The dependency vertex references this library by its value field.

		:returns: The corresponding dependency vertex.
		"""
		return self._dependencyVertex

	def IterateDesignUnits(self, filter: DesignUnitKind = DesignUnitKind.All) -> Generator[DesignUnit, None, None]:
		"""
		Iterate all design units in the library.

		A union of :class:`~pyVHDLModel.DesignUnitKind` values can be given to filter the returned result for suitable
		design units.

		.. rubric:: Algorithm

		1. Iterate all contexts in that library.
		2. Iterate all packages in that library.
		3. Iterate all package bodies in that library.
		4. Iterate all entities in that library.
		5. Iterate all architectures in that library.
		6. Iterate all configurations in that library.

		:param filter: Optional, an enumeration with possibly multiple flags to filter the returned design units.
		               Default: ``DesignUnitKind.All``.
		:returns:      A generator to iterate all matched design units in the library.

		.. seealso::

		   :meth:`pyVHDLModel.Design.IterateDesignUnits`
		     Iterate all design units in the design.
		   :meth:`pyVHDLModel.Document.IterateDesignUnits`
		     Iterate all design units in the document.
		"""
		if DesignUnitKind.Context in filter:
			for context in self._contexts.values():
				yield context

		if DesignUnitKind.Package in filter:
			for package in self._packages.values():
				yield package

		if DesignUnitKind.PackageBody in filter:
			for packageBody in self._packageBodies.values():
				yield packageBody

		if DesignUnitKind.Entity in filter:
			for entity in self._entities.values():
				yield entity

		if DesignUnitKind.Architecture in filter:
			for architectures in self._architectures.values():
				for architecture in architectures.values():
					yield architecture

		if DesignUnitKind.Configuration in filter:
			for configuration in self._configurations.values():
				yield configuration

		# for verificationProperty in self._verificationUnits.values():
		# 	yield verificationProperty
		# for verificationUnit in self._verificationProperties.values():
		# 	yield entity
		# for verificationMode in self._verificationModes.values():
		# 	yield verificationMode

	def LinkArchitectures(self) -> None:
		"""
		Link all architectures to corresponding entities.

		.. rubric:: Algorithm

		1. Iterate all architecture groups (grouped per entity symbol's name).

		   * Check if entity symbol's name exists as an entity in this library.

		   1. For each architecture in the same architecture group:

		      * Add architecture to entities architecture dictionary :attr:`pyVHDLModel.DesignUnit.Entity._architectures`.
		      * Assign found entity to architecture's entity symbol :attr:`pyVHDLModel.DesignUnit.Architecture._entity`
		      * Set parent namespace of architecture's namespace to the entitie's namespace.
		      * Add an edge in the dependency graph from the architecture's corresponding dependency vertex to the entity's corresponding dependency vertex.

		:raises ArchitectureEntityNotFoundError:  If entity name doesn't exist.
		:raises ArchitectureExistsInLibraryError: If architecture name already exists for entity.

		.. seealso::

		   :meth:`LinkPackageBodies`
		     Link all package bodies to corresponding packages.
		   :meth:`LinkPackageInstances`
		     Link all package instances to corresponding generic packages.
		"""
		for entityName, architecturesPerEntity in self._architectures.items():
			if entityName not in self._entities:
				architectureNames = tuple(architecturesPerEntity.keys())
				raise ArchitectureEntityNotFoundError(
					f"""Entity '{entityName}' referenced by architecture(s) '{"', '".join(architectureNames)}' doesn't """
					f"exist in library '{self._identifier}'.",
					entityName=entityName,
					architectureNames=architectureNames,
					libraryName=self._identifier
				)
			# TODO: add code position

			entity = self._entities[entityName]
			for architecture in architecturesPerEntity.values():
				if architecture._normalizedIdentifier in entity._architectures:
					raise ArchitectureExistsInLibraryError(
						f"Architecture '{architecture._identifier}' already exists for entity '{entity._identifier}'.",
						architecture=architecture,
						library=self
					)
				# TODO: add code position of existing and current

				entity._architectures[architecture._normalizedIdentifier] = architecture
				architecture._entity.Entity = entity
				architecture._namespace.ParentNamespace = entity._namespace

				# add "architecture -> entity" relation in dependency graph
				dependency = architecture._dependencyVertex.EdgeToVertex(entity._dependencyVertex)
				dependency["kind"] = DependencyGraphEdgeKind.EntityImplementation

	def LinkPackageBodies(self) -> None:
		"""
		Link all package bodies to corresponding packages.

		.. rubric:: Algorithm

		1. Iterate all package bodies.

		   * Check if package body symbol's name exists as a package in this library.
		   * Report a :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`, if the package has another package body.
		   * Add package body to package :attr:`pyVHDLModel.DesignUnit.Package._packageBody`.
		   * Assign found package to package body's package symbol :attr:`pyVHDLModel.DesignUnit.PackageBody._package`
		   * Set parent namespace of package body's namespace to the package's namespace.
		   * Add an edge in the dependency graph from the package body's corresponding dependency vertex to the package's corresponding dependency vertex.

		:raises PackageBodyPackageNotFoundError: If package name doesn't exist.
		:raises UnhandledCriticalWarningError:   If a package has another package body, which is replaced, and no
		                                         :class:`~pyTooling.Warning.WarningCollector` collects the
		                                         :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.

		.. seealso::

		   :meth:`LinkArchitectures`
		     Link all architectures to corresponding entities.
		   :meth:`LinkPackageInstances`
		     Link all package instances to corresponding generic packages.
		"""
		for packageBodyName, packageBody in self._packageBodies.items():
			if packageBodyName not in self._packages:
				raise PackageBodyPackageNotFoundError(
					f"Package body '{packageBodyName}' has no package in library '{self._identifier}'.",
					packageName=packageBodyName,
					libraryName=self._identifier
				)

			package = self._packages[packageBodyName]
			if (existing := package._packageBody) is not None and existing is not packageBody:
				WarningCollector.Raise(DuplicateDeclarationWarning(
					f"Package '{package._identifier}' in library '{self._identifier}' already has a package body, which is "
					"replaced.",
					identifier=package._identifier,
					element=packageBody,
					existing=existing
				))

			package._packageBody =                   packageBody
			packageBody._package.Package =           package
			packageBody._namespace.ParentNamespace = package._namespace

			# add "package body -> package" relation in dependency graph
			dependency = packageBody._dependencyVertex.EdgeToVertex(package._dependencyVertex)
			dependency["kind"] = DependencyGraphEdgeKind.PackageImplementation

	def LinkPackageInstances(self) -> None:
		"""
		Link all package instances to corresponding generic packages.

		.. rubric:: Algorithm

		1. Iterate all package instances, which are library units, and all package instances declared in a declarative
		   part of a design unit, e.g. of an architecture, a block statement, a generate statement, a process or a
		   subprogram. For a declared one, the library clauses of the enclosing design unit apply, and the enclosing
		   design unit depends on the generic package.

		   * Find the generic package the package instance's name ``lib.pkg`` denotes (``work`` is this library).
		   * Assign the generic package to the package instance's package symbol
		     :attr:`pyVHDLModel.Instantiation.PackageInstantiation._packageReference`.
		   * Add an edge in the dependency graph from the package instance's dependency vertex (a declared one: the
		     enclosing design unit's) to the generic package's dependency vertex, and, if the generic package has a
		     package body, to the package body's dependency vertex: the package body is analyzed before the package
		     instance.
		   * Copy the declarations depending on a generic into the package instance.
		     |rarr| :meth:`pyVHDLModel.Instantiation.PackageInstantiation.Instantiate`

		:raises PackageInstantiationLibraryNotFoundError:   If the library of the generic package doesn't exist in the
		                                                    design.
		:raises PackageInstantiationLibraryNotVisibleError: If the name of that library isn't visible
		                                                    (:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`).
		:raises PackageNotFoundError:                       If generic package name doesn't exist.
		:raises NotAGenericPackageError:                    If the package isn't a generic package.

		.. seealso::

		   :meth:`LinkArchitectures`
		     Link all architectures to corresponding entities.
		   :meth:`LinkPackageBodies`
		     Link all package bodies to corresponding packages.
		"""
		packageInstances = [
			(packageInstance, packageInstance)
			for packageInstance in self._packages.values()
			if isinstance(packageInstance, PackageInstantiation)
		]
		for designUnit in self.IterateDesignUnits(DesignUnitKind.WithDeclaredItems):
			if not isinstance(designUnit, PackageInstantiation):
				for region in designUnit.IterateDeclarationRegions():
					if isinstance(region, PackageInstantiation):
						packageInstances.append((region, designUnit))

		for packageInstance, designUnit in packageInstances:
			packageSymbol = packageInstance._packageReference
			packageName =   packageSymbol.Name
			libraryName =   packageName.Prefix

			libraryIdentifier = libraryName.NormalizedIdentifier
			packageIdentifier = packageName.NormalizedIdentifier

			# In case work is used, resolve to the real library name.
			if libraryIdentifier == "work":
				library: Library = self
				libraryIdentifier = library.NormalizedIdentifier
			elif libraryIdentifier not in self._parent._libraries:
				raise PackageInstantiationLibraryNotFoundError(
					f"Package instantiation of '{packageInstance._identifier}' references library '{libraryName.Identifier}', "
					"which cannot be found in design.",
					libraryName=libraryName.Identifier,
					packageInstantiation=packageInstance
				)
			elif not designUnit.IsLibraryVisible(libraryIdentifier):
				ex = PackageInstantiationLibraryNotVisibleError(
					f"Package instantiation of '{packageInstance._identifier}' references library '{libraryName.Identifier}', "
					"which was not referenced by a library clause.",
					libraryName=libraryName.Identifier,
					packageInstantiation=packageInstance
				)
				ex.add_note(f"Add a library clause like: 'library {libraryName.Identifier};'.")
				raise ex
			else:
				library = self._parent._libraries[libraryIdentifier]

			try:
				package = library._packages[packageIdentifier]
			except KeyError as cause:
				ex = PackageNotFoundError(
					f"Package '{packageName.Identifier}' not found in "
					f"{'working ' if libraryName.NormalizedIdentifier == 'work' else ''}library '{library.Identifier}'.",
					packageName=packageName.Identifier,
					libraryName=library.Identifier
				)
				ex.add_note(f"Caused in library '{self}' in file '{packageInstance.Document}'.")
				raise ex from cause

			if package.GenericCount == 0:
				raise NotAGenericPackageError(
					f"Package '{libraryName.Identifier}.{packageName.Identifier}' referenced by "
					f"'{self._identifier}.{packageInstance._identifier}' is not a generic package.",
					packageInstantiation=packageInstance,
					package=package
				)

			packageSymbol.Package = package

			dependency =         designUnit._dependencyVertex.EdgeToVertex(package._dependencyVertex)  # , edgeValue=packageReference)
			dependency["kind"] = DependencyGraphEdgeKind.PackageInstantiation

			# add "package instance -> package body" relation in dependency graph
			if (packageBody := package._packageBody) is not None:
				dependency =         designUnit._dependencyVertex.EdgeToVertex(packageBody._dependencyVertex)
				dependency["kind"] = DependencyGraphEdgeKind.PackageInstantiation

			packageInstance.Instantiate()

	def IndexPackages(self) -> None:
		"""
		Index declared items in all packages.

		.. rubric:: Algorithm

		1. Iterate all packages:

		   * Index all declared items. |br|
		     |rarr| :meth:`pyVHDLModel.DesignUnit.Package.IndexDeclaredItems`

		.. seealso::

		   :meth:`IndexPackageBodies`
		     Index all declared items in a package body.
		   :meth:`IndexEntities`
		     Index all declared items in an entity.
		   :meth:`IndexArchitectures`
		     Index all declared items in an architecture.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		for package in self._packages.values():
			if isinstance(package, Package):
				package.IndexDeclaredItems()

	def IndexPackageBodies(self) -> None:
		"""
		Index declared items in all package bodies.

		.. rubric:: Algorithm

		1. Iterate all package bodies:

		   * Index all declared items. |br|
		     |rarr| :meth:`pyVHDLModel.DesignUnit.PackageBody.IndexDeclaredItems`

		.. seealso::

		   :meth:`IndexPackages`
		     Index all declared items in a package.
		   :meth:`IndexEntities`
		     Index all declared items in an entity.
		   :meth:`IndexArchitectures`
		     Index all declared items in an architecture.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		for packageBody in self._packageBodies.values():
			packageBody.IndexDeclaredItems()

	def LinkDeferredConstants(self) -> None:
		"""
		Link the deferred constants of all packages to their full declarations.

		.. rubric:: Algorithm

		1. Iterate all packages declaring deferred constants:

		   * Report a :exc:`~pyVHDLModel.Warning.DeferredConstantWarning` per deferred constant, if the package has no
		     package body (IEEE Std 1076-2008, 4.8).
		   * Link the deferred constants to the constant declarations of the package body. |br|
		     |rarr| :meth:`pyVHDLModel.DesignUnit.PackageBody.LinkDeclaredItemsToPackage`

		:raises UnhandledCriticalWarningError: If a deferred constant has no full declaration and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DeferredConstantWarning`.
		"""
		for package in self._packages.values():
			if len(package._deferredConstants) == 0:
				continue
			elif (packageBody := package._packageBody) is not None:
				packageBody.LinkDeclaredItemsToPackage()
				continue

			for deferredConstant in dict.fromkeys(package._deferredConstants.values()):
				for identifier in deferredConstant._identifiers:
					WarningCollector.Raise(DeferredConstantWarning(
						f"Deferred constant '{identifier}' of package '{package._identifier}' has no full declaration: the "
						"package has no package body.",
						deferredConstant=deferredConstant,
						identifier=identifier
					))

	def IndexEntities(self) -> None:
		"""
		Index declared items in all entities.

		.. rubric:: Algorithm

		1. Iterate all entities:

		   * Index all declared items. |br|
		     |rarr| :meth:`pyVHDLModel.DesignUnit.Entity.IndexDeclaredItems`

		.. seealso::

		   :meth:`IndexPackages`
		     Index all declared items in a package.
		   :meth:`IndexPackageBodies`
		     Index all declared items in a package body.
		   :meth:`IndexArchitectures`
		     Index all declared items in an architecture.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		for entity in self._entities.values():
			entity.IndexDeclaredItems()

	def IndexArchitectures(self) -> None:
		"""
		Index declared items in all architectures.

		.. rubric:: Algorithm

		1. Iterate all architectures:

		   * Index all declared items. |br|
		     |rarr| :meth:`pyVHDLModel.DesignUnit.Architecture.IndexDeclaredItems`
		   * Index all statements. |br|
		     |rarr| :meth:`pyVHDLModel.Concurrent.ConcurrentStatementsMixin.IndexStatements`
		   * Index the declared items of all declarative regions nested in the architecture, e.g. of block statements,
		     generate statements, processes and subprograms, so :meth:`~pyVHDLModel.Design.LinkComponents` and
		     :meth:`~pyVHDLModel.Design.LinkInstantiations` find a component declared in a generate statement or a
		     block statement. |br|
		     |rarr| :meth:`pyVHDLModel.Regions.DeclarativeRegionMixin.IterateDeclarationRegions`

		.. seealso::

		   :meth:`IndexPackages`
		     Index all declared items in a package.
		   :meth:`IndexPackageBodies`
		     Index all declared items in a package body.
		   :meth:`IndexEntities`
		     Index all declared items in an entity.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		for architectures in self._architectures.values():
			for architecture in architectures.values():
				architecture.IndexDeclaredItems()
				architecture.IndexStatements()

				for region in architecture.IterateDeclarationRegions():
					if not region._areDeclaredItemsIndexed:
						region.IndexDeclaredItems()

	def __repr__(self) -> str:
		"""
		Formats a representation of the library.

		**Format:** ``Library: 'my_library'``

		:returns: String representation of the library.
		"""
		return f"Library: '{self._identifier}'"

	__str__ = __repr__


@export
class Document(ModelEntity, DocumentedEntityMixin):
	"""A ``Document`` represents a sourcefile. It contains *primary* and *secondary* design units."""

	_path:                   Path                                #: Path to the document.
	_vhdlVersion:            VHDLVersion                         #: VHDL version used for analyzing this source file.
	_library:                Library                             #: VHDL library used for analyzing the source file's content into.
	_designUnits:            list[DesignUnit]                    #: List of all design units defined in a document.
	_contexts:               dict[str, Context]                  #: Dictionary of all contexts defined in a document.
	_configurations:         dict[str, Configuration]            #: Dictionary of all configurations defined in a document.
	_entities:               dict[str, Entity]                   #: Dictionary of all entities defined in a document.
	_architectures:          dict[str, dict[str, Architecture]]  #: Dictionary of all architectures defined in a document.
	_packages:               dict[str, Package]                  #: Dictionary of all packages defined in a document.
	_packageBodies:          dict[str, PackageBody]              #: Dictionary of all package bodies defined in a document.
	_verificationUnits:      dict[str, VerificationUnit]         #: Dictionary of all PSL verification units defined in a document.
	_verificationProperties: dict[str, VerificationProperty]     #: Dictionary of all PSL verification properties defined in a document.
	_verificationModes:      dict[str, VerificationMode]         #: Dictionary of all PSL verification modes defined in a document.

	_dependencyVertex:       Vertex  #: Reference to the vertex in the dependency graph representing the document. |br| This reference is set by :meth:`~pyVHDLModel.Design.CreateCompileOrderGraph`.
	_compileOrderVertex:     Vertex  #: Reference to the vertex in the compile-order graph representing the document. |br| This reference is set by :meth:`~pyVHDLModel.Design.CreateCompileOrderGraph`.

	def __init__(
		self,
		path:          Path,
		documentation: Nullable[str] = None,
		vhdlVersion:   VHDLVersion = VHDLVersion.VHDL2008,
		library:       Nullable[Library] = None,
		parent:        Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a VHDL document.

		:param path:          Path to the document.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param vhdlVersion:   Optional, VHDL version used for analyzing this source file. Default: ``VHDLVersion.VHDL2008``.
		:param library:       Optional, VHDL library used for analyzing the source file's content into.
		                      Default: ``None``, assigned by :meth:`~pyVHDLModel.Design.AddDocument`.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError:   If parameter 'path' is None.
		:raises TypeError:    If parameter 'path' is not of type :class:`~pathlib.Path`.
		"""
		super().__init__(parent)
		DocumentedEntityMixin.__init__(self, documentation)

		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		self._path =                   path
		self._vhdlVersion =            vhdlVersion
		self._library =                library
		self._designUnits =            []
		self._contexts =               {}
		self._configurations =         {}
		self._entities =               {}
		self._architectures =          {}
		self._packages =               {}
		self._packageBodies =          {}
		self._verificationUnits =      {}
		self._verificationProperties = {}
		self._verificationModes =      {}

		self._dependencyVertex =   None
		self._compileOrderVertex = None

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this document and its design units with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitDocument(self)
		for designUnit in self._designUnits:
			designUnit.Visit(visitor)

		visitor.DepartDocument(self)

	def _AddEntity(self, item: Entity) -> None:
		"""
		Add an entity to the document's lists of design units.

		:param item:                      Entity object to be added to the document.
		:raises TypeError:                If parameter 'item' is not of type :class:`~pyVHDLModel.DesignUnit.Entity`.
		:raises DuplicateDesignUnitError: If entity name already exists in document.
		"""
		if not isinstance(item, Entity):
			ex = TypeError("Parameter 'item' is not of type 'Entity'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		identifier = item._normalizedIdentifier
		if identifier in self._entities:
			raise DuplicateDesignUnitError(
				f"An entity '{item._identifier}' already exists in this document.",
				identifier=item._identifier,
				parent=self,
				element=item,
				existing=self._entities[identifier]
			)

		self._entities[identifier] = item
		self._designUnits.append(item)
		item._document = self

		# TODO: add entity to _library and vice versa

	def _AddArchitecture(self, item: Architecture) -> None:
		"""
		Add an architecture to the document's lists of design units.

		:param item:                      Architecture object to be added to the document.
		:raises TypeError:                If parameter 'item' is not of type :class:`~pyVHDLModel.DesignUnit.Architecture`.
		:raises DuplicateDesignUnitError: If architecture name already exists for the referenced entity name in document.
		"""
		if not isinstance(item, Architecture):
			ex = TypeError("Parameter 'item' is not of type 'Architecture'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		entity =           item._entity.Name
		entityIdentifier = entity._normalizedIdentifier
		identifier =       item._normalizedIdentifier
		try:
			architectures = self._architectures[entityIdentifier]
			if identifier in architectures:
				# FIXME: this is allowed and should be a warning or a strict mode.
				raise DuplicateDesignUnitError(
					f"An architecture '{item._identifier}' for entity '{entity._identifier}' already exists in this document.",
					identifier=item._identifier,
					parent=self,
					element=item,
					existing=architectures[identifier]
				)

			architectures[identifier] = item
		except KeyError:
			self._architectures[entityIdentifier] = {identifier: item}

		self._designUnits.append(item)
		item._document = self

		# TODO: add architecture to _library and vice versa

	def _AddPackage(self, item: Package) -> None:
		"""
		Add a package to the document's lists of design units.

		:param item:                      Package object to be added to the document.
		:raises TypeError:                If parameter 'item' is not of type :class:`~pyVHDLModel.DesignUnit.Package`.
		:raises DuplicateDesignUnitError: If package name already exists in document.
		"""
		if not isinstance(item, (Package, PackageInstantiation)):
			ex = TypeError("Parameter 'item' is not of type 'Package' or 'PackageInstantiation'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		identifier = item._normalizedIdentifier
		if identifier in self._packages:
			raise DuplicateDesignUnitError(
				f"A package '{item._identifier}' already exists in this document.",
				identifier=item._identifier,
				parent=self,
				element=item,
				existing=self._packages[identifier]
			)

		self._packages[identifier] = item
		self._designUnits.append(item)
		item._document = self

		# TODO: add package to _library and vice versa

	def _AddPackageBody(self, item: PackageBody) -> None:
		"""
		Add a package body to the document's lists of design units.

		:param item:                      Package body object to be added to the document.
		:raises TypeError:                If parameter 'item' is not of type :class:`~pyVHDLModel.DesignUnit.PackageBody`.
		:raises DuplicateDesignUnitError: If package body name already exists in document.
		"""
		if not isinstance(item, PackageBody):
			ex = TypeError("Parameter 'item' is not of type 'PackageBody'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		identifier = item._normalizedIdentifier
		if identifier in self._packageBodies:
			raise DuplicateDesignUnitError(
				f"A package body '{item._identifier}' already exists in this document.",
				identifier=item._identifier,
				parent=self,
				element=item,
				existing=self._packageBodies[identifier]
			)

		self._packageBodies[identifier] = item
		self._designUnits.append(item)
		item._document = self

		# TODO: add packagebody to _library and vice versa

	def _AddContext(self, item: Context) -> None:
		"""
		Add a context to the document's lists of design units.

		:param item:                      Context object to be added to the document.
		:raises TypeError:                If parameter 'item' is not of type :class:`~pyVHDLModel.DesignUnit.Context`.
		:raises DuplicateDesignUnitError: If context name already exists in document.
		"""
		if not isinstance(item, Context):
			ex = TypeError("Parameter 'item' is not of type 'Context'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		identifier = item._normalizedIdentifier
		if identifier in self._contexts:
			raise DuplicateDesignUnitError(
				f"A context '{item._identifier}' already exists in this document.",
				identifier=item._identifier,
				parent=self,
				element=item,
				existing=self._contexts[identifier]
			)

		self._contexts[identifier] = item
		self._designUnits.append(item)
		item._document = self

		# TODO: add context to _library and vice versa

	def _AddConfiguration(self, item: Configuration) -> None:
		"""
		Add a configuration to the document's lists of design units.

		:param item:                      Configuration object to be added to the document.
		:raises TypeError:                If parameter 'item' is not of type :class:`~pyVHDLModel.DesignUnit.Configuration`.
		:raises DuplicateDesignUnitError: If configuration name already exists in document.
		"""
		if not isinstance(item, Configuration):
			ex = TypeError("Parameter 'item' is not of type 'Configuration'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		identifier = item._normalizedIdentifier
		if identifier in self._configurations:
			raise DuplicateDesignUnitError(
				f"A configuration '{item._identifier}' already exists in this document.",
				identifier=item._identifier,
				parent=self,
				element=item,
				existing=self._configurations[identifier]
			)

		self._configurations[identifier] = item
		self._designUnits.append(item)
		item._document = self

		# TODO: add configuration to _library and vice versa

	def _AddVerificationUnit(self, item: VerificationUnit) -> None:
		"""
		Add a PSL verification unit to the document's lists of design units.

		:param item:        Verification unit to be added to the document.
		:raises TypeError:  If parameter 'item' is not of type :class:`~pyVHDLModel.PSLModel.VerificationUnit`.
		:raises ValueError: If verification unit name already exists in document.
		"""
		if not isinstance(item, VerificationUnit):
			ex = TypeError("Parameter 'item' is not of type 'VerificationUnit'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		identifier = item._normalizedIdentifier
		if identifier in self._verificationUnits:
			raise ValueError(f"A verification unit '{item._identifier}' already exists in this document.")

		self._verificationUnits[identifier] = item
		self._designUnits.append(item)
		item._document = self

		# TODO: add vunit to _library and vice versa

	def _AddVerificationProperty(self, item: VerificationProperty) -> None:
		"""
		Add a PSL verification property to the document's lists of design units.

		:param item:        Verification property to be added to the document.
		:raises TypeError:  If parameter 'item' is not of type :class:`~pyVHDLModel.PSLModel.VerificationProperty`.
		:raises ValueError: If verification property name already exists in document.
		"""
		if not isinstance(item, VerificationProperty):
			ex = TypeError("Parameter 'item' is not of type 'VerificationProperty'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		identifier = item.NormalizedIdentifier
		if identifier in self._verificationProperties:
			raise ValueError(f"A verification property '{item.Identifier}' already exists in this document.")

		self._verificationProperties[identifier] = item
		self._designUnits.append(item)
		item._document = self

		# TODO: add vprop to _library and vice versa

	def _AddVerificationMode(self, item: VerificationMode) -> None:
		"""
		Add a PSL verification mode to the document's lists of design units.

		:param item:        Verification mode to be added to the document.
		:raises TypeError:  If parameter 'item' is not of type :class:`~pyVHDLModel.PSLModel.VerificationMode`.
		:raises ValueError: If verification mode name already exists in document.
		"""
		if not isinstance(item, VerificationMode):
			ex = TypeError("Parameter 'item' is not of type 'VerificationMode'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		identifier = item.NormalizedIdentifier
		if identifier in self._verificationModes:
			raise ValueError(f"A verification mode '{item.Identifier}' already exists in this document.")

		self._verificationModes[identifier] = item
		self._designUnits.append(item)
		item._document = self

		# TODO: add vmode to _library and vice versa

	def _AddDesignUnit(self, item: DesignUnit) -> None:
		"""
		Add a design unit to the document's lists of design units.

		:param item:                      Design unit to be added to the document.
		:raises TypeError:                If parameter 'item' is not of type :class:`~pyVHDLModel.DesignUnit.DesignUnit`.
		:raises ValueError:               If parameter 'item' is an unknown :class:`~pyVHDLModel.DesignUnit.DesignUnit`.
		:raises DuplicateDesignUnitError: If the document contains a design unit of the same kind and identifier.
		"""
		if not isinstance(item, DesignUnit):
			ex = TypeError("Parameter 'item' is not of type 'DesignUnit'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

		if isinstance(item, Entity):
			self._AddEntity(item)
		elif isinstance(item, Architecture):
			self._AddArchitecture(item)
		elif isinstance(item, Package):
			self._AddPackage(item)
		elif isinstance(item, PackageBody):
			self._AddPackageBody(item)
		elif isinstance(item, Context):
			self._AddContext(item)
		elif isinstance(item, Configuration):
			self._AddConfiguration(item)
		elif isinstance(item, VerificationUnit):
			self._AddVerificationUnit(item)
		elif isinstance(item, VerificationProperty):
			self._AddVerificationProperty(item)
		elif isinstance(item, VerificationMode):
			self._AddVerificationMode(item)
		else:
			ex = ValueError("Parameter 'item' is an unknown 'DesignUnit'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
			raise ex

	def AddDesignUnit(self, designUnit: DesignUnit) -> None:
		"""
		Add a design unit at the end of the document.

		The design unit's document is set to this document. If the document is registered in a design
		(:meth:`Design.AddDocument`), the design unit enters the document's library too.

		:param designUnit:                         The design unit to add.
		:raises ValueError:                        If parameter 'designUnit' is ``None``.
		:raises TypeError:                         If parameter 'designUnit' is not of type
		                                           :class:`~pyVHDLModel.DesignUnit.DesignUnit`.
		:raises AlreadyInDesignError:              If parameter 'designUnit' is already a design unit of a document.
		:raises DuplicateDesignUnitError:          If the document contains a design unit of the same kind and identifier.
		:raises EntityExistsInLibraryError:        If the library already contains an entity of the same identifier.
		:raises ArchitectureExistsInLibraryError:  If the library already contains an architecture of the same identifier
		                                           for the same entity.
		:raises PackageExistsInLibraryError:       If the library already contains a package of the same identifier.
		:raises PackageBodyExistsError:            If the library already contains a package body of the same identifier.
		:raises ConfigurationExistsInLibraryError: If the library already contains a configuration of the same identifier.
		:raises ContextExistsInLibraryError:       If the library already contains a context of the same identifier.

		.. seealso::

		   :meth:`InsertDesignUnit`
		      |rarr| Insert a design unit at a position of the document.
		   :meth:`RemoveDesignUnit`
		      |rarr| Remove a design unit from the document.
		"""
		self.InsertDesignUnit(len(self._designUnits), designUnit)

	def InsertDesignUnit(self, index: int, designUnit: DesignUnit) -> None:
		"""
		Insert a design unit at a position of the document.

		The design units of a document are in source order. The design unit's document is set to this document. If the
		document is registered in a design (:meth:`Design.AddDocument`), the design unit enters the document's library too:
		the library becomes its parent. PSL verification units, properties and modes enter no library.

		:param index:                              Position, from ``0`` (first) to the number of design units (append).
		                                           A negative index counts from the end, as for :meth:`list.insert`.
		:param designUnit:                         The design unit to insert.
		:raises ValueError:                        If parameter 'index' is ``None``.
		:raises TypeError:                         If parameter 'index' is not of type :class:`int`.
		:raises ValueError:                        If parameter 'index' is out of range.
		:raises ValueError:                        If parameter 'designUnit' is ``None``.
		:raises TypeError:                         If parameter 'designUnit' is not of type
		                                           :class:`~pyVHDLModel.DesignUnit.DesignUnit`.
		:raises AlreadyInDesignError:              If parameter 'designUnit' is already a design unit of a document.
		:raises DuplicateDesignUnitError:          If the document contains a design unit of the same kind and identifier.
		:raises EntityExistsInLibraryError:        If the library already contains an entity of the same identifier.
		:raises ArchitectureExistsInLibraryError:  If the library already contains an architecture of the same identifier
		                                           for the same entity.
		:raises PackageExistsInLibraryError:       If the library already contains a package of the same identifier.
		:raises PackageBodyExistsError:            If the library already contains a package body of the same identifier.
		:raises ConfigurationExistsInLibraryError: If the library already contains a configuration of the same identifier.
		:raises ContextExistsInLibraryError:       If the library already contains a context of the same identifier.

		.. seealso::

		   :meth:`AddDesignUnit`
		      |rarr| Add a design unit at the end of the document.
		   :meth:`RemoveDesignUnit`
		      |rarr| Remove a design unit from the document.
		"""
		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not (-len(self._designUnits) <= index <= len(self._designUnits)):
			ex = ValueError(f"Parameter 'index' is out of range {-len(self._designUnits)}..{len(self._designUnits)}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if designUnit is None:
			raise ValueError("Parameter 'designUnit' is None.")
		elif not isinstance(designUnit, DesignUnit):
			ex = TypeError("Parameter 'designUnit' is not of type 'DesignUnit'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(designUnit)}'.")
			raise ex
		elif designUnit._document is not None:
			ex = AlreadyInDesignError(
				f"{getTypeName(designUnit)} '{designUnit._identifier}' is already a design unit of a document.",
				element=designUnit,
				parent=designUnit._document
			)
			ex.add_note(f"Remove it from document '{designUnit._document._path}' first.")
			raise ex

		inDesign =   isinstance(self._parent, Design) and self._parent._documentsByPath.get(self._path) is self
		library =    self._library if inDesign else None
		identifier = designUnit._normalizedIdentifier
		libraryUnits: Nullable[dict[str, DesignUnit]] = None
		if isinstance(designUnit, Entity):
			documentUnits = self._entities
			if library is not None:
				libraryUnits = library._entities
		elif isinstance(designUnit, Architecture):
			entityIdentifier = designUnit._entity.Name._normalizedIdentifier
			documentUnits = self._architectures.get(entityIdentifier, {})
			if library is not None:
				libraryUnits = library._architectures.get(entityIdentifier, {})
		elif isinstance(designUnit, Package):
			documentUnits = self._packages
			if library is not None:
				libraryUnits = library._packages
		elif isinstance(designUnit, PackageBody):
			documentUnits = self._packageBodies
			if library is not None:
				libraryUnits = library._packageBodies
		elif isinstance(designUnit, Context):
			documentUnits = self._contexts
			if library is not None:
				libraryUnits = library._contexts
		elif isinstance(designUnit, Configuration):
			documentUnits = self._configurations
			if library is not None:
				libraryUnits = library._configurations
		elif isinstance(designUnit, VerificationUnit):
			documentUnits = self._verificationUnits
		elif isinstance(designUnit, VerificationProperty):
			documentUnits = self._verificationProperties
		elif isinstance(designUnit, VerificationMode):
			documentUnits = self._verificationModes
		else:
			ex = TypeError("Parameter 'designUnit' is not of a known type of design unit.")
			ex.add_note(f"Got type '{getFullyQualifiedName(designUnit)}'.")
			raise ex

		if (existing := documentUnits.get(identifier)) is not None:
			ex = DuplicateDesignUnitError(
				f"Document '{self._path}' already contains {getTypeName(existing)} '{existing._identifier}'.",
				identifier=designUnit._identifier,
				parent=self,
				element=designUnit,
				existing=existing
			)
			ex.add_note(f"Existing design unit is of type '{getFullyQualifiedName(existing)}'.")
			raise ex

		if libraryUnits is not None and identifier in libraryUnits:
			if isinstance(designUnit, Entity):
				raise EntityExistsInLibraryError(
					f"Entity '{designUnit._identifier}' already exists in library '{library._identifier}'.",
					entity=designUnit,
					library=library
				)
			elif isinstance(designUnit, Architecture):
				raise ArchitectureExistsInLibraryError(
					f"Architecture '{designUnit._identifier}' for entity '{designUnit._entity._name._identifier}' already "
					f"exists in library '{library._identifier}'.",
					architecture=designUnit,
					library=library
				)
			elif isinstance(designUnit, Package):
				raise PackageExistsInLibraryError(
					f"Package '{designUnit._identifier}' already exists in library '{library._identifier}'.",
					package=designUnit,
					library=library
				)
			elif isinstance(designUnit, PackageBody):
				raise PackageBodyExistsError(
					f"Package body '{designUnit._identifier}' already exists in library '{library._identifier}'.",
					packageBody=designUnit,
					library=library
				)
			elif isinstance(designUnit, Context):
				raise ContextExistsInLibraryError(
					f"Context '{designUnit._identifier}' already exists in library '{library._identifier}'.",
					context=designUnit,
					library=library
				)
			else:
				raise ConfigurationExistsInLibraryError(
					f"Configuration '{designUnit._identifier}' already exists in library '{library._identifier}'.",
					configuration=designUnit,
					library=library
				)

		self._designUnits.insert(index, designUnit)
		designUnit._document = self
		if isinstance(designUnit, Architecture):
			if (architectures := self._architectures.get(entityIdentifier)) is None:
				self._architectures[entityIdentifier] = {identifier: designUnit}
			else:
				architectures[identifier] = designUnit

			if library is not None:
				if (architectures := library._architectures.get(entityIdentifier)) is None:
					library._architectures[entityIdentifier] = {identifier: designUnit}
				else:
					architectures[identifier] = designUnit
		else:
			documentUnits[identifier] = designUnit
			if libraryUnits is not None:
				libraryUnits[identifier] = designUnit

		if libraryUnits is not None:
			designUnit._parent = library

	def RemoveDesignUnit(self, designUnit: DesignUnit) -> None:
		"""
		Remove a design unit from the document.

		The design unit is detached: its document is cleared. If the document is registered in a design
		(:meth:`Design.AddDocument`), the design unit leaves the document's library too, and its parent is cleared. The
		design unit itself is unchanged and can be added to another document, or inserted at another position.

		:param designUnit:      The design unit to remove.
		:raises ValueError:     If parameter 'designUnit' is ``None``.
		:raises TypeError:      If parameter 'designUnit' is not of type :class:`~pyVHDLModel.DesignUnit.DesignUnit`.
		:raises NotAChildError: If parameter 'designUnit' is not a design unit of this document.

		.. seealso::

		   :meth:`AddDesignUnit`
		      |rarr| Add a design unit at the end of the document.
		   :meth:`InsertDesignUnit`
		      |rarr| Insert a design unit at a position of the document.
		"""
		if designUnit is None:
			raise ValueError("Parameter 'designUnit' is None.")
		elif not isinstance(designUnit, DesignUnit):
			ex = TypeError("Parameter 'designUnit' is not of type 'DesignUnit'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(designUnit)}'.")
			raise ex

		for index, item in enumerate(self._designUnits):
			if item is designUnit:
				break
		else:
			raise NotAChildError(
				f"{getTypeName(designUnit)} '{designUnit._identifier}' is not a design unit of document '{self._path}'.",
				element=designUnit,
				parent=self
			)

		inDesign =   isinstance(self._parent, Design) and self._parent._documentsByPath.get(self._path) is self
		library =    self._library if inDesign else None
		identifier = designUnit._normalizedIdentifier
		libraryUnits: Nullable[dict[str, DesignUnit]] = None
		if isinstance(designUnit, Entity):
			documentUnits = self._entities
			if library is not None:
				libraryUnits = library._entities
		elif isinstance(designUnit, Architecture):
			entityIdentifier = designUnit._entity.Name._normalizedIdentifier
			documentUnits = self._architectures[entityIdentifier]
			if library is not None:
				libraryUnits = library._architectures[entityIdentifier]
		elif isinstance(designUnit, Package):
			documentUnits = self._packages
			if library is not None:
				libraryUnits = library._packages
		elif isinstance(designUnit, PackageBody):
			documentUnits = self._packageBodies
			if library is not None:
				libraryUnits = library._packageBodies
		elif isinstance(designUnit, Context):
			documentUnits = self._contexts
			if library is not None:
				libraryUnits = library._contexts
		elif isinstance(designUnit, Configuration):
			documentUnits = self._configurations
			if library is not None:
				libraryUnits = library._configurations
		elif isinstance(designUnit, VerificationUnit):
			documentUnits = self._verificationUnits
		elif isinstance(designUnit, VerificationProperty):
			documentUnits = self._verificationProperties
		else:
			documentUnits = self._verificationModes

		del self._designUnits[index]
		del documentUnits[identifier]
		designUnit._document = None
		if libraryUnits is not None:
			del libraryUnits[identifier]
			designUnit._parent = None

		if isinstance(designUnit, Architecture):
			if len(documentUnits) == 0:
				del self._architectures[entityIdentifier]

			if libraryUnits is not None and len(libraryUnits) == 0:
				del library._architectures[entityIdentifier]

	@readonly
	def Path(self) -> Path:
		"""
		Read-only property to access the document's path (:attr:`_path`).

		:returns: The path of this document.
		"""
		return self._path

	@readonly
	def VHDLVersion(self) -> VHDLVersion:
		"""
		Read-only property to access the document's VHDL version (:attr:`_vhdlVersion`).

		:returns: VHDL version used to analyze this VHDL file.
		"""
		return self._vhdlVersion

	@readonly
	def Library(self) -> Library:
		"""
		Read-only property to access the document's VHDL library (:attr:`_library`).

		:returns: VHDL library used to analyze the VHDL file's design units into.
		"""
		return self._library

	@readonly
	def DesignUnits(self) -> list[DesignUnit]:
		"""
		Read-only property to access a list of all design units declarations found in this document (:attr:`_designUnits`).

		:returns: List of all design units.
		"""
		return self._designUnits

	@readonly
	def Contexts(self) -> dict[str, Context]:
		"""
		Read-only property to access the dictionary of all context declarations in this document (:attr:`_contexts`).

		:returns: Dictionary of all contexts, indexed by normalized identifier.
		"""
		return self._contexts

	@readonly
	def Configurations(self) -> dict[str, Configuration]:
		"""
		Read-only property to access the dictionary of all configuration declarations in this document (:attr:`_configurations`).

		:returns: Dictionary of all configurations, indexed by normalized identifier.
		"""
		return self._configurations

	@readonly
	def Entities(self) -> dict[str, Entity]:
		"""
		Read-only property to access the dictionary of all entity declarations in this document (:attr:`_entities`).

		:returns: Dictionary of all entities, indexed by normalized identifier.
		"""
		return self._entities

	@readonly
	def Architectures(self) -> dict[str, dict[str, Architecture]]:
		"""
		Read-only property to access the dictionary of all architecture declarations in this document (:attr:`_architectures`).

		:returns: Dictionary of all architectures, indexed by normalized entity identifier, then by normalized
		          architecture identifier.
		"""
		return self._architectures

	@readonly
	def Packages(self) -> dict[str, Package]:
		"""
		Read-only property to access the dictionary of all package declarations in this document (:attr:`_packages`).

		:returns: Dictionary of all packages, indexed by normalized identifier.
		"""
		return self._packages

	@readonly
	def PackageBodies(self) -> dict[str, PackageBody]:
		"""
		Read-only property to access the dictionary of all package body declarations in this document (:attr:`_packageBodies`).

		:returns: Dictionary of all package bodies, indexed by normalized identifier.
		"""
		return self._packageBodies

	@readonly
	def VerificationUnits(self) -> dict[str, VerificationUnit]:
		"""
		Read-only property to access the dictionary of all verification unit declarations in this document (:attr:`_verificationUnits`).

		:returns: Dictionary of all verification units, indexed by normalized identifier.
		"""
		return self._verificationUnits

	@readonly
	def VerificationProperties(self) -> dict[str, VerificationProperty]:
		"""
		Read-only property to access the dictionary of all verification property declarations in this document (:attr:`_verificationProperties`).

		:returns: Dictionary of all verification properties, indexed by normalized identifier.
		"""
		return self._verificationProperties

	@readonly
	def VerificationModes(self) -> dict[str, VerificationMode]:
		"""
		Read-only property to access the dictionary of all verification mode declarations in this document (:attr:`_verificationModes`).

		:returns: Dictionary of all verification mode declarations, indexed by normalized identifier.
		"""
		return self._verificationModes

	@readonly
	def DependencyVertex(self) -> Nullable[Vertex]:
		"""
		Read-only property to access the corresponding dependency vertex (:attr:`_dependencyVertex`).

		The dependency vertex references this document by its value field.

		:returns: The vertex in the dependency graph, or ``None`` if the compile-order graph wasn't created yet.
		"""
		return self._dependencyVertex

	@readonly
	def CompileOrderVertex(self) -> Vertex:
		"""
		Read-only property to access the corresponding compile-order vertex (:attr:`_compileOrderVertex`).

		The compile-order vertex references this document by its value field.

		:returns: The corresponding compile-order vertex.
		"""
		return self._compileOrderVertex

	def IterateDesignUnits(self, filter: DesignUnitKind = DesignUnitKind.All) -> Generator[DesignUnit, None, None]:
		"""
		Iterate all design units in the document.

		A union of :class:`~pyVHDLModel.DesignUnitKind` values can be given to filter the returned result for suitable
		design units.

		.. rubric:: Algorithm

		* If contexts are selected in the filter:

		  1. Iterate all contexts in that library.

		* If packages are selected in the filter:

		  1. Iterate all packages in that library.

		* If package bodies are selected in the filter:

		  1. Iterate all package bodies in that library.

		* If entites are selected in the filter:

		  1. Iterate all entites in that library.

		* If architectures are selected in the filter:

		  1. Iterate all architectures in that library.

		* If configurations are selected in the filter:

		  1. Iterate all configurations in that library.

		:param filter: Optional, an enumeration with possibly multiple flags to filter the returned design units.
		               Default: ``DesignUnitKind.All``.
		:returns:      A generator to iterate all matched design units in the document.

		.. seealso::

		   :meth:`pyVHDLModel.Design.IterateDesignUnits`
		     Iterate all design units in the design.
		   :meth:`pyVHDLModel.Library.IterateDesignUnits`
		     Iterate all design units in the library.
		"""
		if DesignUnitKind.Context in filter:
			for context in self._contexts.values():
				yield context

		if DesignUnitKind.Package in filter:
			for package in self._packages.values():
				yield package

		if DesignUnitKind.PackageBody in filter:
			for packageBody in self._packageBodies.values():
				yield packageBody

		if DesignUnitKind.Entity in filter:
			for entity in self._entities.values():
				yield entity

		if DesignUnitKind.Architecture in filter:
			for architectures in self._architectures.values():
				for architecture in architectures.values():
					yield architecture

		if DesignUnitKind.Configuration in filter:
			for configuration in self._configurations.values():
				yield configuration

		# for verificationProperty in self._verificationUnits.values():
		# 	yield verificationProperty
		# for verificationUnit in self._verificationProperties.values():
		# 	yield entity
		# for verificationMode in self._verificationModes.values():
		# 	yield verificationMode

	def __repr__(self) -> str:
		"""
		Formats a representation of the document.

		**Format:** ``Document: 'path/to/file.vhdl'``

		:returns: String representation of the document.
		"""
		return f"Document: '{self._path}'"

	__str__ = __repr__
