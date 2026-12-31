.. _ANALYZE:

Analyze
#######

:meth:`Design.Analyze <pyVHDLModel.Design.Analyze>` analyzes a design in five steps:

1. :meth:`~pyVHDLModel.Design.ResetAnalysis` resets a previous analysis.
2. :meth:`~pyVHDLModel.Design.CheckVHDLVersions` checks the VHDL version of each document against the VHDL version of
   the predefined library ``std``. A document of another VHDL version is reported as
   :exc:`~pyVHDLModel.Warning.VHDLVersionWarning`. A design without a predefined library ``std``
   (:attr:`Library.IsPredefined <pyVHDLModel.Library.IsPredefined>`) isn't checked.
3. :meth:`~pyVHDLModel.Design.AnalyzeDependencies` links the design units to each other and builds the dependency,
   hierarchy and compile-order graph (:ref:`ANALYZE/DependencyAnalysis`).
4. :meth:`~pyVHDLModel.Design.AnalyzeObjects` resolves the type marks and names of declarations
   (:ref:`ANALYZE/ObjectAnalysis`).
5. :meth:`~pyVHDLModel.Design.AnalyzeStatements` links statements, e.g. a next statement to its loop statement
   (:ref:`ANALYZE/StatementAnalysis`).

:meth:`Design.Analyze <pyVHDLModel.Design.Analyze>` can be called again, e.g. after documents or design units were added
to or removed from the design: it resets the previous analysis first (:meth:`~pyVHDLModel.Design.ResetAnalysis`). The
reset replaces the graphs and clears everything the analysis derived from the design units, while libraries, documents,
design units and their declarations are kept.

The analysis reports in two ways:

Exceptions
   A design, which can't be analyzed further, raises an exception and the analysis stops, e.g. a library clause naming a
   library, which isn't in the design (:exc:`~pyVHDLModel.Exception.LibraryClauseLibraryNotFoundError`).
Warnings
   A part of the design, which can't be resolved, is reported as a warning and stays unresolved; the analysis continues,
   e.g. a use clause naming a declaration, which the package doesn't declare
   (:exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`). Most warnings are critical warnings: a critical warning, which
   no :class:`~pyTooling.Warning.WarningCollector` collects, raises an
   :exc:`~pyTooling.Warning.UnhandledCriticalWarningError`. A non-critical warning, e.g. a
   :exc:`~pyVHDLModel.Warning.BlackboxWarning`, is dropped without a collector.

.. _ANALYZE/DependencyAnalysis:

Dependency Analysis
*******************

:meth:`Design.AnalyzeDependencies <pyVHDLModel.Design.AnalyzeDependencies>` runs the steps below in this order. Each
step needs the results of the steps before it, e.g. a use clause of a context can name a package instantiation only
after :ref:`ANALYZE/DependencyAnalysis/LinkPackageInstances`. The steps fill three graphs:

* the dependency graph (:attr:`Design.DependencyGraph <pyVHDLModel.Design.DependencyGraph>`,
  :ref:`STRUCT/DependencyGraph`): steps 1, 2 and 15 create its vertices, the linking steps add an edge per
  dependency;
* the compile-order graph (:attr:`Design.CompileOrderGraph <pyVHDLModel.Design.CompileOrderGraph>`,
  :ref:`STRUCT/CompileOrderGraph`): step 2 creates its vertices, step 18 its edges;
* the hierarchy graph (:attr:`Design.HierarchyGraph <pyVHDLModel.Design.HierarchyGraph>`,
  :ref:`STRUCT/HierarchyGraph`): step 17.

An edge of the dependency graph points from the dependent vertex to the vertex it depends on, e.g. from an architecture
to its entity. Its key-value-pair ``kind`` is a :class:`~pyVHDLModel.DependencyGraphEdgeKind`.

.. _ANALYZE/DependencyAnalysis/CreateDependencyGraph:

1. Create Dependency Graph
==========================

:meth:`~pyVHDLModel.Design.CreateDependencyGraph` creates an unconnected vertex in the dependency graph for every
library and every design unit (context, package, package body, entity, architecture, configuration). The vertex' ID is a
unique string made of normalized identifiers:

Libraries
   The library name: ``library``.
Contexts, Packages, Entities, Configurations
   The library and design unit name: ``library.unit``.
Package Bodies
   The library and package name, followed by ``(body)``: ``library.package(body)``.
Architectures
   The library and entity name, followed by the architecture name in parenthesis: ``library.entity(architecture)``.

Documents get their vertices in the next step, components in :ref:`ANALYZE/DependencyAnalysis/LinkComponents`.

The vertex' value references the library or design unit. Each vertex has two key-value-pairs:

``"kind"``
   The vertex kind, a :class:`~pyVHDLModel.DependencyGraphVertexKind`.
``"predefined"``
   ``True``, if the library's name is ``std`` or ``ieee`` (IEEE Std 1076-2008, 16), also if it was read from VHDL source
   files.

In return, the library or design unit references its vertex (:attr:`Library.DependencyVertex
<pyVHDLModel.Library.DependencyVertex>`, :attr:`DesignUnit.DependencyVertex
<pyVHDLModel.DesignUnit.DesignUnit.DependencyVertex>`).

A package ``p`` with its package body in :file:`p.vhdl`, an entity ``e`` using it with its architecture ``rtl`` in
:file:`e.vhdl`, both analyzed into the library ``lib``:

.. code-block:: vhdl

   -- p.vhdl
   package p is
   end package;

   package body p is
   end package body;

   -- e.vhdl
   use work.p.all;

   entity e is
   end entity;

   architecture rtl of e is
   begin
   end architecture;

The same as pyVHDLModel instances; the loop prints the vertices of the library ``lib``:

.. code-block:: python

   from pathlib                import Path

   from pyTooling.Warning      import WarningCollector

   from pyVHDLModel            import Design, Document
   from pyVHDLModel.DesignUnit import Architecture, Entity, Package, PackageBody, UseClause
   from pyVHDLModel.Name       import AllName, SelectedName, SimpleName
   from pyVHDLModel.Symbol     import AllPackageMembersReferenceSymbol, EntitySymbol, PackageSymbol

   packageDocument = Document(Path("p.vhdl"))
   packageDocument.AddDesignUnit(Package("p"))
   packageDocument.AddDesignUnit(PackageBody(PackageSymbol(SimpleName("p"))))
   entityDocument = Document(Path("e.vhdl"))
   entityDocument.AddDesignUnit(Entity("e", contextItems=[
     UseClause([AllPackageMembersReferenceSymbol(AllName(SelectedName("p", SimpleName("work"))))])
   ]))
   entityDocument.AddDesignUnit(Architecture("rtl", EntitySymbol(SimpleName("e"))))

   design =  Design("design")
   design.LoadStdLibrary()
   library = design.GetLibrary("lib")
   design.AddDocument(entityDocument, library)
   design.AddDocument(packageDocument, library)

   with WarningCollector() as collector:
     design.Analyze()

   print(len(collector.Warnings))  # 0
   for vertex in design.DependencyGraph.IterateVertices():
     if vertex.ID.startswith("lib"):
       print(f"{vertex.ID:11} {vertex['kind'].name:12} {vertex['predefined']}")

   # lib         Library      False
   # lib.p       Package      False
   # lib.p(body) PackageBody  False
   # lib.e       Entity       False
   # lib.e(rtl)  Architecture False

.. _ANALYZE/DependencyAnalysis/CreateCompileOrderGraph:

2. Create Compile Order Graph
=============================

:meth:`~pyVHDLModel.Design.CreateCompileOrderGraph` creates a vertex in the dependency graph for every document. Its ID
is the document's path, its value references the document, its key-value-pair ``"kind"`` is
:data:`DependencyGraphVertexKind.Document <pyVHDLModel.DependencyGraphVertexKind.Document>`; it has no ``"predefined"``.
Each document vertex is copied into the compile-order graph. The two vertices reference each other by the
key-value-pairs ``"compileOrderVertex"`` (in the dependency graph) and ``"dependencyVertex"`` (in the compile-order
graph); the document references both (:attr:`Document.CompileOrderVertex <pyVHDLModel.Document.CompileOrderVertex>`).

For every design unit of a document, an edge of kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.SourceFile` points from
the design unit's vertex to the document's vertex. In the example above, the document vertices have the IDs ``e.vhdl``
and ``p.vhdl``. The compile-order graph has no edges yet
(:ref:`ANALYZE/DependencyAnalysis/ComputeCompileOrder`).

.. _ANALYZE/DependencyAnalysis/IndexPackages:

3. Index Packages
=================

:meth:`~pyVHDLModel.Design.IndexPackages` indexes the declared items of every package (:meth:`Package.IndexDeclaredItems
<pyVHDLModel.DesignUnit.Package.IndexDeclaredItems>`): the generics and every declared item enter the package's
namespace, and each declared item is added to the lookup table of its kind, e.g. a type to
:attr:`~pyVHDLModel.Regions.ConcurrentDeclarationRegionMixin.Types`, a deferred constant to
:attr:`Package.DeferredConstants <pyVHDLModel.DesignUnit.Package.DeferredConstants>`. A protected type body isn't added
to the namespace: it completes its protected type. Indexing clears the lookup tables first, so indexing again yields the
same lookup tables. An identifier declared twice in the package is reported as
:exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.

.. _ANALYZE/DependencyAnalysis/IndexEntities:

4. Index Entities
=================

:meth:`~pyVHDLModel.Design.IndexEntities` indexes every entity the same way
(:meth:`Entity.IndexDeclaredItems <pyVHDLModel.DesignUnit.Entity.IndexDeclaredItems>`): its generics, ports and
declared items share one declarative region. An identifier declared twice is reported as
:exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.

.. _ANALYZE/DependencyAnalysis/LinkArchitectures:

5. Link Architectures
=====================

:meth:`~pyVHDLModel.Design.LinkArchitectures` links every architecture to its entity in the same library
(:meth:`Library.LinkArchitectures <pyVHDLModel.Library.LinkArchitectures>`):

* The entity lists the architecture (:attr:`Entity.Architectures <pyVHDLModel.DesignUnit.Entity.Architectures>`), the
  architecture's entity symbol references the entity (:attr:`Architecture.Entity
  <pyVHDLModel.DesignUnit.Architecture.Entity>`).
* The architecture's namespace continues in the entity's namespace: an entity and its architecture form one declarative
  region (IEEE Std 1076-2008, 12.1).
* An edge of kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.EntityImplementation` points from the architecture to the
  entity.

An architecture of an entity, which isn't in the library, raises an
:exc:`~pyVHDLModel.Exception.ArchitectureEntityNotFoundError`; a second architecture of the same name raises an
:exc:`~pyVHDLModel.Exception.ArchitectureExistsInLibraryError`.

.. _ANALYZE/DependencyAnalysis/IndexArchitectures:

6. Index Architectures
======================

:meth:`~pyVHDLModel.Design.IndexArchitectures` indexes every architecture (:meth:`Library.IndexArchitectures
<pyVHDLModel.Library.IndexArchitectures>`):

* its declared items (:meth:`Architecture.IndexDeclaredItems
  <pyVHDLModel.DesignUnit.Architecture.IndexDeclaredItems>`),
* its instantiations, block and generate statements, also the nested ones
  (:meth:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.IndexStatements`), which
  :ref:`ANALYZE/DependencyAnalysis/LinkInstantiations` iterates,
* the declared items of every declarative region nested in it, e.g. a block statement, a generate statement, a process
  or a subprogram (:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.IterateDeclarationRegions`), so a component
  declared in a generate statement is found.

The architecture is linked to its entity before: a declaration in the architecture, whose identifier the entity already
declares, is reported as :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`:

.. code-block:: vhdl

   entity e is
     constant c : integer := 1;
   end entity;

   architecture rtl of e is
     constant c : integer := 2;   -- 'c' is already declared in entity 'e'
   begin
   end architecture;

The same as pyVHDLModel instances:

.. code-block:: python

   from pathlib                import Path

   from pyTooling.Warning      import WarningCollector

   from pyVHDLModel            import Design, Document
   from pyVHDLModel.DesignUnit import Architecture, Entity
   from pyVHDLModel.Expression import IntegerLiteral
   from pyVHDLModel.Name       import SimpleName
   from pyVHDLModel.Object     import Constant
   from pyVHDLModel.Symbol     import EntitySymbol, SimpleSubtypeSymbol

   document = Document(Path("e.vhdl"))
   document.AddDesignUnit(Entity("e", declaredItems=[
     Constant(["c"], SimpleSubtypeSymbol(SimpleName("integer")), IntegerLiteral(1))
   ]))
   document.AddDesignUnit(Architecture("rtl", EntitySymbol(SimpleName("e")), declaredItems=[
     Constant(["c"], SimpleSubtypeSymbol(SimpleName("integer")), IntegerLiteral(2))
   ]))

   design = Design("design")
   design.LoadStdLibrary()
   design.AddDocument(document, design.GetLibrary("lib"))

   with WarningCollector() as collector:
     design.Analyze()

   warning = collector.Warnings[0]
   print(len(collector.Warnings))        # 1
   print(warning.__class__.__name__)     # DuplicateDeclarationWarning
   print(warning)                        # Identifier 'c' is already used for a declaration in 'e'.

.. _ANALYZE/DependencyAnalysis/LinkPackageBodies:

7. Link Package Bodies
======================

:meth:`~pyVHDLModel.Design.LinkPackageBodies` links every package body to its package in the same library
(:meth:`Library.LinkPackageBodies <pyVHDLModel.Library.LinkPackageBodies>`):

* The package references the package body (:attr:`Package.PackageBody <pyVHDLModel.DesignUnit.Package.PackageBody>`),
  the package body's package symbol references the package (:attr:`PackageBody.Package
  <pyVHDLModel.DesignUnit.PackageBody.Package>`).
* The package body's namespace continues in the package's namespace: they form one declarative region.
* An edge of kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.PackageImplementation` points from the package body to the
  package.

A package body of a package, which isn't in the library, raises a
:exc:`~pyVHDLModel.Exception.PackageBodyPackageNotFoundError`. A second package body of a package replaces the first one
and is reported as :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.

.. _ANALYZE/DependencyAnalysis/IndexPackageBodies:

8. Index Package Bodies
=======================

:meth:`~pyVHDLModel.Design.IndexPackageBodies` indexes the declared items of every package body
(:meth:`PackageBody.IndexDeclaredItems <pyVHDLModel.DesignUnit.PackageBody.IndexDeclaredItems>`). As for an
architecture, the package body is linked before: a declaration, whose identifier the package already declares, is
reported as :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.

.. _ANALYZE/DependencyAnalysis/LinkDeferredConstants:

9. Link Deferred Constants
==========================

:meth:`~pyVHDLModel.Design.LinkDeferredConstants` links the deferred constants of every package to their full
declarations in the package body (IEEE Std 1076-2008, 4.8; :meth:`PackageBody.LinkDeclaredItemsToPackage
<pyVHDLModel.DesignUnit.PackageBody.LinkDeclaredItemsToPackage>`): a deferred constant references the constant
declaration of its identifier (:attr:`DeferredConstant.ConstantReference
<pyVHDLModel.Object.DeferredConstant.ConstantReference>`).

* A deferred constant without full declaration, also one of a package without package body, is reported as
  :exc:`~pyVHDLModel.Warning.DeferredConstantWarning`, once per identifier.
* A deferred constant ``a, b``, whose identifiers are completed by two constant declarations, isn't linked; it's
  reported as :exc:`~pyVHDLModel.Warning.NotImplementedWarning`.

.. _ANALYZE/DependencyAnalysis/LinkPackageInstances:

10. Link Package Instances
==========================

:meth:`~pyVHDLModel.Design.LinkPackageInstances` links every package instantiation to its uninstantiated package
(:meth:`Library.LinkPackageInstances <pyVHDLModel.Library.LinkPackageInstances>`): the package instantiations, which are
library units, and those declared in a declarative region of a design unit, e.g. in an architecture, a process or a
subprogram.

* The name of the uninstantiated package is resolved in the library its prefix names (``work`` is the package
  instantiation's library). The package instantiation's package symbol references the package
  (:attr:`PackageInstantiation.PackageReference <pyVHDLModel.Instantiation.PackageInstantiation.PackageReference>`).
* An edge of kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.PackageInstantiation` points from the package
  instantiation (a declared one: from its design unit) to the uninstantiated package, and a second one to its package
  body, if it has one: the package body is analyzed before the package instantiation.
* The package instantiation copies the declarations depending on a generic
  (:meth:`PackageInstantiation.Instantiate <pyVHDLModel.Instantiation.PackageInstantiation.Instantiate>`,
  :ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericCopies`). The generic map aspect is resolved later
  (:ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericMaps`).

A library, which isn't in the design, raises a :exc:`~pyVHDLModel.Exception.PackageInstantiationLibraryNotFoundError`; a
library name, which isn't visible, a :exc:`~pyVHDLModel.Exception.PackageInstantiationLibraryNotVisibleError`; a
package, which isn't in the library, a :exc:`~pyVHDLModel.Exception.PackageNotFoundError`; a package without generics a
:exc:`~pyVHDLModel.Exception.NotAGenericPackageError`.

.. _ANALYZE/DependencyAnalysis/LinkContexts:

11. Link Contexts
=================

:meth:`~pyVHDLModel.Design.LinkContexts` links the context clauses of every context declaration (IEEE Std 1076-2008,
13.3) in two passes:

1. The library clauses of all contexts: a library symbol references its library, the context lists it in its referenced
   libraries (:attr:`DesignUnit.ReferencedLibraries <pyVHDLModel.DesignUnit.DesignUnit.ReferencedLibraries>`, the
   context's own library too), and an edge of kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.LibraryClause` points
   from the context to the library. A library, which isn't in the design, raises a
   :exc:`~pyVHDLModel.Exception.ReferencedLibraryNotExistingError`.
2. The use clauses of all contexts, linked as described in :ref:`ANALYZE/DependencyAnalysis/LinkPackageReferences`: the
   declarations they make potentially visible are imported into the context's namespace. The design units referencing
   the context import them from there (:ref:`ANALYZE/DependencyAnalysis/LinkContextReferences`).

.. _ANALYZE/DependencyAnalysis/LinkLibraryReferences:

12. Link Library References
===========================

:meth:`~pyVHDLModel.Design.LinkLibraryReferences` links the library clauses of every design unit with a context clause
(all design units except contexts) and fills its referenced libraries (:attr:`DesignUnit.ReferencedLibraries
<pyVHDLModel.DesignUnit.DesignUnit.ReferencedLibraries>`):

* A primary unit references the library ``std`` and its own library implicitly (IEEE Std 1076-2008, 13.2), each with an
  edge of kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.LibraryClause`. A design without library ``std`` raises a
  :exc:`~pyVHDLModel.Exception.LibraryNotFoundError`.
* A secondary unit inherits the referenced libraries of its primary unit, without edges.
* Each library symbol of a library clause references its library, with an edge of kind
  :data:`~pyVHDLModel.DependencyGraphEdgeKind.LibraryClause` (its value: the library clause); ``library work;`` is
  skipped. A library, which isn't in the design, raises a
  :exc:`~pyVHDLModel.Exception.LibraryClauseLibraryNotFoundError`.

.. _ANALYZE/DependencyAnalysis/LinkPackageReferences:

13. Link Package References
===========================

:meth:`~pyVHDLModel.Design.LinkPackageReferences` links the use clauses of every design unit with a context clause and
imports the declarations they make potentially visible (IEEE Std 1076-2008, 12.4):

1. A primary unit uses ``std.standard.all`` implicitly (13.2): it references the package, an edge of kind
   :data:`~pyVHDLModel.DependencyGraphEdgeKind.UseClause` points to it, and all its declarations are imported into the
   design unit's namespace. A secondary unit inherits the referenced packages of its primary unit
   (:attr:`DesignUnit.ReferencedPackages <pyVHDLModel.DesignUnit.DesignUnit.ReferencedPackages>`).
2. The use clauses of the context clause are imported into the design unit's namespace.
3. The uninstantiated package of every interface package in the design unit's generic clause is linked, with an edge of
   kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.PackageInstantiation`.
4. The use clauses in the declarative part of the design unit and of every declarative region nested in it, e.g. a
   process, a subprogram or a block statement, are imported into the namespace of their region.

Each symbol of a use clause references what it names (:attr:`Symbol.Reference <pyVHDLModel.Symbol.Symbol.Reference>`)
and imports it into the namespace with the use clause as its origin:

``use lib.pkg.all;``
   Every declaration of the package, including the enumeration literals and physical units of its types
   (:meth:`Package.IterateDeclarations <pyVHDLModel.DesignUnit.Package.IterateDeclarations>`).
``use lib.pkg.item;``
   Every declaration of the package named ``item``, e.g. all overloads of a subprogram
   (:meth:`Package.IterateMemberDeclarations <pyVHDLModel.DesignUnit.Package.IterateMemberDeclarations>`), and the
   enumeration literals and physical units of a type.
``use lib.pkg;``
   The package itself; a later ``use pkg.all;`` names the directly visible package.
``use work.all;``, ``use lib.unit;``
   The primary units of the library, or the primary unit ``unit``, which isn't a package.
``use pkg.item;``, ``use pkg.all;``
   With a prefix ``pkg``, which is a visible package or interface package, not a library: its declarations.

A package named with its library adds an edge of kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.UseClause` (its value:
the use clause) from the design unit to the package. A library name, which isn't visible
(:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`), raises a
:exc:`~pyVHDLModel.Exception.UseClauseLibraryNotVisibleError`, a package, which isn't in its library, a
:exc:`~pyVHDLModel.Exception.PackageNotFoundError`. A name, which the package or library doesn't declare, a prefix,
which isn't a visible package, an uninstantiated generic package, and an interface package, whose uninstantiated package
isn't found or isn't a generic package, are reported as :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.

.. _ANALYZE/DependencyAnalysis/LinkContextReferences:

14. Link Context References
===========================

:meth:`~pyVHDLModel.Design.LinkContextReferences` links the context references of every design unit, also of a
context referencing another context:

1. Each context symbol references its context, the design unit lists it in its referenced contexts
   (:attr:`DesignUnit.ReferencedContexts <pyVHDLModel.DesignUnit.DesignUnit.ReferencedContexts>`), and an edge of kind
   :data:`~pyVHDLModel.DependencyGraphEdgeKind.ContextReference` (its value: the context reference) points from the
   design unit to the context. A library name, which isn't visible, raises a
   :exc:`~pyVHDLModel.Exception.ContextReferenceLibraryNotVisibleError`, a context, which isn't in its library, a
   :exc:`~pyVHDLModel.Exception.ContextNotFoundError`.
2. The contexts are iterated in the order of their context references, a context after the contexts it references: a
   design unit referencing a context gets the context's referenced libraries and packages.
3. Each design unit imports the declarations, which :ref:`ANALYZE/DependencyAnalysis/LinkContexts` imported into the
   namespaces of its referenced contexts and of the contexts these reference.

.. _ANALYZE/DependencyAnalysis/LinkComponents:

15. Link Components
===================

:meth:`~pyVHDLModel.Design.LinkComponents` adds a vertex to the dependency graph for every component declaration of a
package or an architecture, also one declared in a block or generate statement, and binds the component to an entity:

1. The vertex' value references the component, the component references the vertex
   (:attr:`Component.DependencyVertex <pyVHDLModel.DesignUnit.Component.DependencyVertex>`). Its key-value-pair
   ``"kind"`` is :data:`DependencyGraphVertexKind.Component <pyVHDLModel.DependencyGraphVertexKind.Component>`,
   ``"predefined"`` is the one of the declaring design unit.
2. An edge points from the component to its declaring design unit, of kind
   :data:`~pyVHDLModel.DependencyGraphEdgeKind.DeclaringPackage` for a package (also a package instantiation) or
   :data:`~pyVHDLModel.DependencyGraphEdgeKind.DeclaringArchitecture` for an architecture. A component declared in a
   block or generate statement is declared in the architecture.
3. The entity of the component's name in the library of the declaring design unit is the component's entity
   (:attr:`Component.Entity <pyVHDLModel.DesignUnit.Component.Entity>`), and an edge of kind
   :data:`~pyVHDLModel.DependencyGraphEdgeKind.EntityBinding` points from the component to the entity. A component
   without such an entity depends on :attr:`AllowBlackbox <pyVHDLModel.Common.AllowBlackboxMixin.AllowBlackbox>`, set
   on the component or inherited, e.g. from its design unit, library or design:

   * Blackboxes allowed: the component is a blackbox (:attr:`Component.IsBlackbox
     <pyVHDLModel.DesignUnit.Component.IsBlackbox>`) without a binding edge;
     :ref:`ANALYZE/DependencyAnalysis/LinkInstantiations` reports each of its instantiations as
     :exc:`~pyVHDLModel.Warning.BlackboxWarning`.
   * Blackboxes not allowed: it raises a :exc:`~pyVHDLModel.Exception.ComponentEntityNotFoundError`, also if the
     component isn't instantiated.

The vertex ID is the ID of the declaring design unit's vertex, followed by the labels of the block and generate
statements enclosing the component and by the component's identifier, separated by ``:``:

``lib.pkg:adder``
   Component ``adder`` declared in package ``pkg``.
``lib.top(rtl):adder``
   Component ``adder`` declared in architecture ``rtl`` of entity ``top``.
``lib.top(rtl):blk:adder``
   Component ``adder`` declared in block statement or for-generate statement ``blk``.
``lib.top(rtl):gen(fast):adder``
   Component ``adder`` declared in the branch with alternative label ``fast`` of if-generate statement ``gen``. An
   alternative of a case-generate statement is named in the same way.
``lib.top(rtl):gen(2):adder``
   Component ``adder`` declared in the second branch of if-generate statement ``gen``, which has no alternative label.

A package instantiation copies a component depending on a generic
(:ref:`ANALYZE/DependencyAnalysis/LinkPackageInstances`); the copy has a vertex declared in the package instantiation,
e.g. ``lib.ipkg:adder``. A component, which isn't copied, is the component of the generic package: its only vertex is
declared in the generic package.

.. attention::

   The default binding indication (IEEE Std 1076-2008, 7.3.3) binds a component instance to the first visible entity
   of the component's name: a) an entity directly visible at the instantiation, b) an entity, which would be directly
   visible there without the component declaration, c) the entity in the library of the design unit declaring the
   component. pyVHDLModel binds the component declaration by rule c only. E.g. an architecture of library ``lib``,
   which declares the component ``adder`` and is in the scope of ``use other.all;``, instantiates ``other.adder`` by
   rule b, not ``lib.adder``. Configuration specifications and configurations aren't linked yet.

.. _ANALYZE/DependencyAnalysis/LinkInstantiations:

16. Link Instantiations
=======================

:meth:`~pyVHDLModel.Design.LinkInstantiations` links the instantiations of every architecture, also those nested in
block and generate statements (:meth:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.IterateInstantiations`):

Entity instantiation ``entity lib.e``
   The library prefix is resolved (``work`` is the architecture's library, another library name must be visible), the
   entity symbol references the entity of the library, and an edge of kind
   :data:`~pyVHDLModel.DependencyGraphEdgeKind.EntityInstantiation` (its value: the instantiation) points from the
   architecture to the entity. A library name, which isn't visible, raises an
   :exc:`~pyVHDLModel.Exception.EntityInstantiationLibraryNotVisibleError`, a library, which isn't in the design, an
   :exc:`~pyVHDLModel.Exception.EntityInstantiationLibraryNotFoundError`, an entity, which isn't in the library, an
   :exc:`~pyVHDLModel.Exception.InstantiatedEntityNotFoundError`.
Entity instantiation ``entity e``
   The entity name is looked up at the instantiation, where it must be directly visible, e.g. by ``use work.all;``; the
   entity symbol references the entity, with the same edge. A name, which isn't visible or doesn't denote an entity, is
   reported as :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
Component instantiation
   The component name is looked up in the namespace of the instantiation's region; the component symbol references the
   component. An edge of kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.ComponentInstantiation` (its value: the
   instantiation) points from the architecture to the component; the instantiation of a blackbox is reported as
   :exc:`~pyVHDLModel.Warning.BlackboxWarning`. A name, which isn't directly visible, raises an
   :exc:`~pyVHDLModel.Namespace.ExtendedKeyError`, a name, which doesn't denote a component, a :exc:`TypeError`.
Configuration instantiation
   Not linked yet; reported as :exc:`~pyVHDLModel.Warning.NotImplementedWarning`.

.. _ANALYZE/DependencyAnalysis/CreateHierarchyGraph:

17. Create Hierarchy Graph
==========================

:meth:`~pyVHDLModel.Design.CreateHierarchyGraph` copies the entity and architecture vertices of the dependency graph
into the hierarchy graph. The two vertices reference each other by the key-value-pairs ``"hierarchyVertex"`` (in the
dependency graph) and ``"dependencyVertex"`` (in the hierarchy graph); the design unit references its hierarchy vertex
(:attr:`DesignUnit.HierarchyVertex <pyVHDLModel.DesignUnit.DesignUnit.HierarchyVertex>`). The edges point downwards in
the hierarchy:

* An :data:`~pyVHDLModel.DependencyGraphEdgeKind.EntityImplementation` edge of the dependency graph becomes an edge from
  the entity to the architecture.
* An entity instantiation edge becomes an edge from the architecture to the instantiated entity. A component
  instantiation edge leads through the component's :data:`~pyVHDLModel.DependencyGraphEdgeKind.EntityBinding` edge to
  the entity the component is bound to and becomes an edge from the architecture to that entity; a blackbox has none.
  Several instantiations of the same entity in an architecture become one edge.

The only root of the hierarchy graph is the design's top-level (:attr:`Design.TopLevel <pyVHDLModel.Design.TopLevel>`);
with several roots, the top-level raises an :exc:`~pyVHDLModel.Exception.AmbiguousTopLevelError`.

.. _ANALYZE/DependencyAnalysis/ComputeCompileOrder:

18. Compute Compile Order
=========================

:meth:`~pyVHDLModel.Design.ComputeCompileOrder` adds the edges of the compile-order graph. Every edge of the dependency
graph, which makes a design unit depend on another design unit (an implementation, an instantiation, a use clause or a
context reference), becomes an edge of kind :data:`~pyVHDLModel.DependencyGraphEdgeKind.CompileOrder` from the document
of the dependent design unit to the document of the other one: in the compile-order graph and between the two document
vertices of the dependency graph. The other design unit of a component instantiation is the design unit declaring the
component, not the entity the component is bound to (:ref:`STRUCT/CompileOrderGraph/Edges`). An edge within one document
and a second edge between the same documents are skipped; so is an edge to a design unit of a predefined library built
by pyVHDLModel (:attr:`Library.IsPredefined <pyVHDLModel.Library.IsPredefined>`), which has no document. A library
``std`` or ``ieee`` read from VHDL source files is ordered like any other library.

:meth:`Design.IterateDocumentsInCompileOrder <pyVHDLModel.Design.IterateDocumentsInCompileOrder>` iterates the documents
in compile order; documents without dependencies between them may be compiled in any order. In the example of
:ref:`ANALYZE/DependencyAnalysis/CreateDependencyGraph`, the use clause of ``e`` makes :file:`e.vhdl` depend on
:file:`p.vhdl`, although :file:`e.vhdl` was added first:

.. code-block:: python

   print([document.Path.name for document in design.IterateDocumentsInCompileOrder()])  # ['p.vhdl', 'e.vhdl']

The step orders the design units too: a design unit follows the design units it depends on (IEEE Std 1076-2008, 13.5),
also within one document. The object analysis (:ref:`ANALYZE/ObjectAnalysis`) visits the design units with declared
items in this order of analysis, not document by document.

Both orders are the strongly connected components of a graph
(:meth:`~pyTooling.Graph.BaseGraph.IterateStronglyConnectedComponents`): documents or design units depending on each
other in a cycle are one component.

* Each cycle of documents is reported as :exc:`~pyVHDLModel.Warning.CompileOrderCycleWarning` and kept as key-value
  pair ``"cycles"`` of the compile-order graph. The design units of such documents may still have an order of analysis,
  so the analysis continues; but the documents have no compile order:
  :meth:`~pyVHDLModel.Design.IterateDocumentsInCompileOrder` raises a
  :exc:`~pyVHDLModel.Exception.CompileOrderCycleError` (:ref:`STRUCT/CompileOrderGraph/Cycles`).
* Each cycle of design units, e.g. package ``U`` using ``V``, which uses ``U``, is reported as
  :exc:`~pyVHDLModel.Warning.DesignUnitCycleWarning`. The object analysis visits the design units of a cycle in the
  order of their documents.
* Each design unit referencing primary units declared after it in the same document, e.g. an entity using a package
  declared below the entity, is reported as :exc:`~pyVHDLModel.Warning.DesignUnitOrderWarning`: the order of analysis
  is right, but a tool analyzing the document in textual order (IEEE Std 1076-2008, 13.1) fails
  (:ref:`STRUCT/CompileOrderGraph/DesignUnitOrder`).

These are critical warnings: without a :class:`~pyTooling.Warning.WarningCollector`, the first one raises an
:exc:`~pyTooling.Warning.UnhandledCriticalWarningError`, and the analysis stops after the dependency analysis, as for
the other critical warnings of the analysis. The graphs and the orders are complete then.


.. _ANALYZE/ObjectAnalysis:

Object Analysis
***************

:meth:`Design.AnalyzeObjects <pyVHDLModel.Design.AnalyzeObjects>` runs after the dependency analysis, which linked the
use clauses and computed the compile order. It runs the four steps below in this order. Each step visits the design
units of the predefined libraries (:attr:`Library.IsPredefined <pyVHDLModel.Library.IsPredefined>`) first, then the
design units of all documents in their order of analysis (:ref:`ANALYZE/DependencyAnalysis/ComputeCompileOrder`), so a
package is resolved before its users.

.. _ANALYZE/ObjectAnalysis/ResolveTypeMarks:

1. Resolve Type Marks
=====================

:meth:`Design.ResolveTypeMarks <pyVHDLModel.Design.ResolveTypeMarks>` iterates the design units in order of analysis and
their declarative regions. Each declaration resolves its type marks
(:meth:`ModelEntity.ResolveReferences <pyVHDLModel.Base.ModelEntity.ResolveReferences>`) by the region declaring it
(:meth:`DeclarativeRegionMixin.ResolveTypeMark <pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveTypeMark>`). A
resolved type mark references its type or subtype (:attr:`Symbol.Reference <pyVHDLModel.Symbol.Symbol.Reference>`).

.. _ANALYZE/ObjectAnalysis/ResolveTypeMarks/TypeAttributes:

Type Attributes
---------------

A type mark can be an attribute name denoting a type: ``x'subtype``, ``A'element``, ``T'range'record`` (VHDL-2019), or
``T'base`` as the prefix of another attribute. With VHDL-2019, the parameter of an attribute name
(:attr:`AttributeName.Parameter <pyVHDLModel.Name.AttributeName.Parameter>`) selects a dimension of an array ``A``:
``A'index(2)`` denotes the index subtype of the second dimension, ``A'range(2)'record`` the range record of its base
type; without a parameter, it's the first dimension. Such a name is a chain of names: the attribute name's prefix is a
selected name, whose prefix is a simple name. Each name resolves its prefix first
(:meth:`Name.Denote <pyVHDLModel.Name.Name.Denote>`, a method called on the name instance) and applies itself to the
declaration the prefix references. Only the type mark's symbol keeps a reference; the references of the parts aren't
stored.

.. code-block:: vhdl

   entity e is
   end entity;

   architecture rtl of e is
     type T  is (a, b);
     type AT is array (natural range <>) of T;
     type R  is record
       f : AT;
     end record;
     signal rec : R;
     signal s2  : rec.f'subtype;
   begin
     b: block
       signal s3 : rec.f'subtype;
     begin
     end block;
   end architecture;

The same as pyVHDLModel instances. The walrus operator names every instance the call hierarchy below refers to; the type
mark of ``s2`` is the symbol ``typeMark`` with the name chain ``n1`` (``rec.f'subtype``, an
:class:`~pyVHDLModel.Name.AttributeName`) |rarr| its prefix ``n2`` (``rec.f``, a
:class:`~pyVHDLModel.Name.SelectedName`) |rarr| its prefix ``n3`` (``rec``, a :class:`~pyVHDLModel.Name.SimpleName`);
the type mark of ``s3`` in the block ``b`` is ``typeMark3`` with the chain ``n4`` |rarr| ``n5`` |rarr| ``n6``:

.. code-block:: python

   from pathlib                import Path

   from pyTooling.Warning      import WarningCollector

   from pyVHDLModel            import Design, Document
   from pyVHDLModel.Concurrent import ConcurrentBlockStatement
   from pyVHDLModel.DesignUnit import Architecture, Entity
   from pyVHDLModel.Expression import EnumerationLiteral
   from pyVHDLModel.Name       import AttributeName, SelectedName, SimpleName
   from pyVHDLModel.Object     import Signal
   from pyVHDLModel.Symbol     import EntitySymbol, SimpleSubtypeSymbol
   from pyVHDLModel.Type       import ArrayType, EnumeratedType, RecordType, RecordTypeElement

   entity = Entity("e")

   architecture = Architecture(
     "rtl",
     EntitySymbol(SimpleName("e")),
     declaredItems=[
       (typeT :=     EnumeratedType("T", [EnumerationLiteral("a"), EnumerationLiteral("b")])),
       (typeAT :=    ArrayType(
         "AT", [SimpleSubtypeSymbol(SimpleName("natural"))], SimpleSubtypeSymbol(SimpleName("T"))
       )),
       (typeR :=     RecordType("R", [(elementF := RecordTypeElement(["f"], SimpleSubtypeSymbol(SimpleName("AT"))))])),
       (signalRec := Signal(["rec"], SimpleSubtypeSymbol(SimpleName("R")))),
       (signalS2 :=  Signal(["s2"], (typeMark := SimpleSubtypeSymbol(
         (n1 := AttributeName("subtype", (n2 := SelectedName("f", (n3 := SimpleName("rec"))))))
       ))))
     ],
     statements=[
       (blockB := ConcurrentBlockStatement("b", declaredItems=[
         (signalS3 := Signal(["s3"], (typeMark3 := SimpleSubtypeSymbol(
           (n4 := AttributeName("subtype", (n5 := SelectedName("f", (n6 := SimpleName("rec"))))))
         ))))
       ]))
     ]
   )

   design =   Design("design")
   design.LoadStdLibrary()
   document = Document(Path("e.vhdl"))
   document.AddDesignUnit(entity)
   document.AddDesignUnit(architecture)
   design.AddDocument(document, design.GetLibrary("lib"))

   with WarningCollector() as collector:
     design.Analyze()

   print(len(collector.Warnings))        # 0
   print(typeMark.Reference is typeAT)   # True
   print(typeMark3.Reference is typeAT)  # True

:meth:`~pyVHDLModel.Design.Analyze` calls :meth:`~pyVHDLModel.Design.AnalyzeObjects`, which calls
:meth:`~pyVHDLModel.Design.ResolveTypeMarks`. It iterates the design units and, per design unit, its declarative
regions, the outermost first (the architecture, then the block ``b``, a process, a subprogram, ...). For ``s2``, both
the design unit and the region are the instance ``architecture`` (``rtl``: an architecture is a declarative region
itself). For ``s3``, the design unit is still ``architecture``, the region is ``blockB``. Below the declaration, only
the region is passed; a name, which needs the design unit (the visibility of a library), finds it from the place
(:meth:`~pyVHDLModel.Base.ModelEntity.GetAncestor`). The calls, with the instance each method is called on and its
arguments:

.. code-block:: text

   signalS2.ResolveReferences(designUnit=architecture, region=architecture)
     architecture.ResolveTypeMark(place=signalS2, symbol=typeMark)
       # typeMark.Name is n1, an AttributeName
       n1.Denote(region=architecture, place=signalS2, symbol=typeMark)
         # first resolve the prefix: n1.Prefix is n2
         n2.Denote(region=architecture, place=signalS2, symbol=typeMark)
           # first resolve the prefix: n2.Prefix is n3
           n3.Denote(region=architecture, place=signalS2, symbol=typeMark)
             # signalS2.GetAncestor(DesignUnit) is architecture; 'rec' is no library there: look it up
             architecture.LookupName(place=signalS2, symbol=typeMark, name=n3, warningType=UnresolvedTypeMarkWarning)
               -> (signalRec, )
             signalRec.DenoteBy(name=n3, region=architecture, place=signalS2, symbol=typeMark)
               -> signalRec                       # an object: returns itself
             -> signalRec
           # n2 applies '.f' to signalRec: an Obj, signalRec.Subtype.Reference is typeR (a RecordType)
           # typeR.ElementsByIdentifier["f"]
           -> elementF
         # n1 applies 'subtype (n1.PredefinedAttribute is PredefinedAttribute.Subtype) to elementF, an object:
         # elementF.Subtype.Reference; n1.Kind becomes AttributeKind.Subtype
         -> typeAT
       # architecture.ResolveTypeMark sets typeMark's reference
   typeMark.Reference is typeAT

   signalS3.ResolveReferences(designUnit=architecture, region=blockB)
     blockB.ResolveTypeMark(place=signalS3, symbol=typeMark3)
       n4.Denote(region=blockB, place=signalS3, symbol=typeMark3)
         n5.Denote(region=blockB, place=signalS3, symbol=typeMark3)
           n6.Denote(region=blockB, place=signalS3, symbol=typeMark3)
             # 'rec' is no library name; it isn't declared in the block: blockB's namespace continues in architecture's
             blockB.LookupName(place=signalS3, symbol=typeMark3, name=n6, warningType=UnresolvedTypeMarkWarning)
               -> (signalRec, )
             signalRec.DenoteBy(name=n6, region=blockB, place=signalS3, symbol=typeMark3)
               -> signalRec
             -> signalRec
           -> elementF
         -> typeAT
   typeMark3.Reference is typeAT

A prefix may denote an object without a declaration: an element ``m(0)`` (IEEE Std 1076-2008, 8.4), a slice
``v(3 downto 0)`` (8.5) or the object an access value designates, ``ptr.all`` (8.3). Such a name denotes the subtype of
that object: the element subtype of the array type, the base type of the array type (the type of the slice), the
designated subtype of the access type. The prefix of an indexed, a slice or a selected name dereferences an access value
implicitly (8.1): ``ptr(0)`` is ``ptr.all(0)``. A selected name, whose prefix is neither a library nor a visible
declaration, is an expanded name of an enclosing declarative region, e.g. ``e.x'subtype`` of a port ``x`` of the entity
``e`` or ``proc.v'subtype`` of a variable of the process ``proc``. With VHDL-2019, ``P'designated_subtype`` denotes the
designated subtype of an access or a file type, or of an object of such a type (IEEE Std 1076-2019, 16.2.2).

A part, which can't be resolved, is reported where it fails as an
:exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning` and the type mark stays unresolved, e.g. ``Prefix 'rec' of type
mark 'rec.g'subtype' has no record element 'g'.``

.. _ANALYZE/ObjectAnalysis/ResolveTypeMarks/ModeViews:

Mode Views
----------

With VHDL-2019, a port or a signal parameter may be declared with a mode view, which assigns a mode to each element of
its composite type (IEEE Std 1076-2019, 6.5.2); a composite element of a mode view declaration names a mode view for
the element. The declaration resolves the mode view name together with its type marks (the subtype indication after
``of`` of a port or a parameter, the subtype of a mode view declaration) by the region declaring it
(:meth:`DeclarativeRegionMixin.ResolveModeView <pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveModeView>`): the
mode view symbol references the mode view it denotes (:attr:`ModeViewSymbol.ModeView
<pyVHDLModel.Symbol.ModeViewSymbol.ModeView>`).

The attribute ``'converse`` of a mode view denotes the mode view with the converse modes (16.2.8, :attr:`Mode.Converse
<pyVHDLModel.Base.Mode.Converse>`): ``in`` and ``out`` swap, ``buffer`` becomes ``in``, ``inout`` stays. It is an
implicit, anonymous mode view (:class:`~pyVHDLModel.Interface.ConverseModeView`): the analysis resolves ``V'converse``
to a new converse of ``V`` (:meth:`ModeViewMixin.Converse <pyVHDLModel.Interface.ModeViewMixin.Converse>`), whose
elements are built once; a composite element of the converse references a converse of the element's mode view. The
converse of a converse is a new converse two levels below the mode view declaration (:attr:`ModeViewMixin.Depth
<pyVHDLModel.Interface.ModeViewMixin.Depth>`); it equals the mode view declaration, as mode views are equal by their
mode view declaration and their direction. An alias of a mode view or of its converse references what its name denotes
(:meth:`Alias.ResolveReferences <pyVHDLModel.Declaration.Alias.ResolveReferences>`): the alias of ``V'converse`` gives
the converse a name. A mode view name is followed through aliases, so the mode view symbol references the effective
mode view:

.. code-block:: VHDL

   view MasterView of StreamingIf is
     Valid, Data : out;
     Ack         : in;
   end view;
   alias SlaveView is MasterView'converse;     -- Name.Reference: MasterView.Converse(), depth 1
   alias InView    is SlaveView;               -- Name.Reference: SlaveView

   entity SPE is
     port (
       Input  : view InView;                   -- ModeView: the converse SlaveView references
       Output : view MasterView;               -- ModeView: MasterView
       Echo   : view SlaveView'converse        -- ModeView: its converse, depth 2, equal to MasterView
     );
   end entity;

A port or a parameter without a subtype indication after ``of`` has the subtype of its mode view (6.5.2,
:attr:`Obj.EffectiveSubtype <pyVHDLModel.Object.Obj.EffectiveSubtype>`): ``Output'subtype`` denotes ``StreamingIf``, and
the signature of a subprogram with a parameter ``signal s : view InView`` is ``[StreamingIf]``
(:attr:`Subprogram.Signature <pyVHDLModel.Subprogram.Subprogram.Signature>`). Before the mode view name is resolved, the
type mark in the signature is unknown (``[?]``).

A mode view name, which doesn't denote a mode view or an alias of one, is an
:exc:`~pyVHDLModel.Warning.UnresolvedModeViewWarning`, e.g. ``Mode view 'R' doesn't denote a mode view (found:
RecordType).``

.. _ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericMaps:

Generic Maps
------------

A package instantiation is equivalent to a generic-mapped package: the declarations of the uninstantiated package, whose
names mean what they mean in the uninstantiated package, except that a generic denotes its actual (IEEE Std 1076-2008,
4.9 and 6.5.6.2). The model copies the generics and the declarations depending on a generic into the package
instantiation and shares the others (:ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericCopies`); it keeps the actual
of each generic (:attr:`PackageInstantiation.Actuals <pyVHDLModel.Instantiation.PackageInstantiation.Actuals>`).

When :meth:`~pyVHDLModel.Design.ResolveTypeMarks` reaches a package instantiation, the instantiation associates the
generics with the generic associations of its generic map aspect (:meth:`PackageInstantiation.ResolveReferences
<pyVHDLModel.Instantiation.PackageInstantiation.ResolveReferences>`, 6.5.7.2): a generic constant keeps the associated
expression or its default expression, a generic type the type its subtype indication denotes, and a generic package the
package instantiation its name denotes. A type mark of a declaration of the uninstantiated package references the
generic type; in the package instantiation, it denotes the actual (:meth:`PackageInstantiation.MapToInstance
<pyVHDLModel.Instantiation.PackageInstantiation.MapToInstance>`).

.. code-block:: vhdl

   package gp is
     generic (
       type T;
       constant N : natural := 8
     );
     function f(a : T) return T;
   end package;

   package body gp is
     function f(a : T) return T is
     begin
       return a;
     end function;
   end package body;

   package p is new work.gp generic map (T => integer);

The same as pyVHDLModel instances, without the package body:

.. code-block:: python

   from pathlib                   import Path

   from pyTooling.Warning         import WarningCollector

   from pyVHDLModel               import Design, Document
   from pyVHDLModel.Association   import GenericAssociationItem
   from pyVHDLModel.Base          import Mode
   from pyVHDLModel.DesignUnit    import Package
   from pyVHDLModel.Expression    import IntegerLiteral
   from pyVHDLModel.Instantiation import PackageInstantiation
   from pyVHDLModel.Interface     import GenericConstantInterfaceItem, GenericTypeInterfaceItem, \
                                         ParameterConstantInterfaceItem
   from pyVHDLModel.Name          import SelectedName, SimpleName
   from pyVHDLModel.Subprogram    import FunctionDeclaration
   from pyVHDLModel.Symbol        import PackageReferenceSymbol, SimpleObjectOrFunctionCallSymbol, SimpleSubtypeSymbol

   genericPackage = Package(
     "gp",
     genericItems=[
       (genericT := GenericTypeInterfaceItem("T")),
       (genericN := GenericConstantInterfaceItem(
         ["N"], Mode.In, SimpleSubtypeSymbol(SimpleName("natural")), (default := IntegerLiteral(8))
       ))
     ],
     declaredItems=[
       (functionF := FunctionDeclaration(
         "f",
         (returnType := SimpleSubtypeSymbol(SimpleName("T"))),
         parameterItems=[ParameterConstantInterfaceItem(["a"], Mode.In, SimpleSubtypeSymbol(SimpleName("T")))]
       ))
     ]
   )
   instantiation = PackageInstantiation(
     "p",
     PackageReferenceSymbol(SelectedName("gp", SimpleName("work"))),
     genericAssociationItems=[
       GenericAssociationItem(SimpleName("T"), (actualT := SimpleObjectOrFunctionCallSymbol(SimpleName("integer"))))
     ]
   )

   design =   Design("design")
   design.LoadStdLibrary()
   document = Document(Path("p.vhdl"))
   document.AddDesignUnit(genericPackage)
   document.AddDesignUnit(instantiation)
   design.AddDocument(document, design.GetLibrary("lib"))

   with WarningCollector() as collector:
     design.Analyze()

   integer = design.GetLibrary("std").Packages["standard"].Types["integer"]
   print(len(collector.Warnings))                                                    # 0
   print(instantiation.Actuals == {"t": integer, "n": default})                      # True
   print(actualT.Reference is integer)                                               # True
   print(returnType.Reference is genericT)                                           # True
   print(instantiation.MapToInstance(returnType.Reference) is integer)               # True
   print(instantiation.MapToInstance(genericN) is default)                           # True
   print(instantiation.MapToInstance(functionF) is instantiation.Copies[functionF])  # True
   print(instantiation.MapToInstance(genericPackage) is instantiation)               # True

A generic of the uninstantiated package of a generic package denotes, what it denotes in the actual package
instantiation: ``float_generic_pkg`` declares the generic package ``fixed_pkg``, an instance of ``fixed_generic_pkg``;
``ieee.float_pkg`` associates it with ``ieee.fixed_pkg``. In ``float_pkg``, the generic ``fixed_round_style`` of
``fixed_generic_pkg`` denotes ``IEEE.fixed_float_types.fixed_round``, its actual in ``fixed_pkg``.

A generic map aspect, which doesn't fit the generics, is reported as :exc:`~pyVHDLModel.Warning.GenericMapWarning`,
e.g. ``Generic 'T' of package instantiation 'p' has no actual.``; the generic has no actual then.

.. _ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericCopies:

Generic Copies
--------------

A package instantiation owns copies of the generics of its uninstantiated package, and of the declarations depending on
a generic; every other declaration is shared with the uninstantiated package (IEEE Std 1076-2008, 4.9). GHDL copies all
of them (``Instantiate_Package`` in :file:`vhdl-sem_inst.adb`); the model copies only, what differs between two
instances, e.g. the function ``to_ufixed`` of ``ieee.fixed_pkg``, whose parameter ``round_style`` defaults to the
generic ``fixed_round_style``, but not the type ``unresolved_ufixed`` used as its parameter type.

.. rubric:: Dependency rule

A declared item of the uninstantiated package depends on a generic, if its type marks, subtype indications, constraints,
default expressions or signatures name a generic, or a declared item depending on a generic, which makes the rule
transitive (:meth:`Package.FindDependentDeclarations <pyVHDLModel.DesignUnit.Package.FindDependentDeclarations>`). The
declared items of its package body follow the same rule, a subprogram body with its declared items and statements: the
package instantiation has a generic-mapped package body too (4.9). A dependent declared item of the package body makes
the declarations of the package it completes dependent, e.g. a subprogram body its subprogram declaration, a constant
its deferred constant: a subprogram, whose body names a generic, differs between two instances, even if its declaration
names none.

The rule runs, before the names are resolved: a package instantiation is copied when it's linked to its uninstantiated
package, so use clauses can import the copies. Names in expressions aren't resolved by the model at all. So the rule
compares designators instead of references: every name of an item contributes its identifier, every operator its
operator symbol (:class:`~pyVHDLModel.DesignUnit.DesignatorCollector`). An item is dependent, if one of its designators
is the identifier of a generic or of a dependent item. This is conservative: an identifier, which denotes something else
at its place, e.g. a record element ``r.c`` named like the generic ``c``, or a homograph declared in a subprogram, makes
an item dependent too. An item may be copied, which could be shared; no item is shared, which must be copied:

* Every name naming a generic or a dependent item carries its identifier: a simple name, the suffix of an expanded name
  (``gp.T``), the prefix of an attribute name (``T'high``), a function call in a default expression.
* An operator in an expression carries its operator symbol, so ``a + b`` depends on a generic function ``"+"``.
* An access type naming an incomplete type depends on the full type declaration following it: the items are iterated,
  until no item is added.
* A use clause naming a generic package (``use fixed_pkg.all;`` in ``ieee.float_generic_pkg``) makes the dependent
  designators of the generic package's uninstantiated package potentially visible: its generics and its dependent
  declarations. If the uninstantiated package isn't found by its name, every later item naming anything is dependent.
* Overloads are compared by their designator only: an item naming ``to_ufixed`` depends on every copied overload of
  ``to_ufixed``, and a dependent subprogram body makes every subprogram declaration of its designator dependent.
* The package body's declarations aren't visible to a use clause: a use clause naming a generic package makes only the
  dependent declarations of the uninstantiated package potentially visible.

.. rubric:: Copies

:meth:`PackageInstantiation.Instantiate <pyVHDLModel.Instantiation.PackageInstantiation.Instantiate>` creates the
copies, when :meth:`~pyVHDLModel.Design.LinkPackageInstances` links the package instantiation to its uninstantiated
package, by the ``Copy()`` method of each declaration. A copy's parent is the package instantiation, it points to its
original (:attr:`CopyMixin.Original <pyVHDLModel.Base.CopyMixin.Original>`). The copies are kept in
:attr:`PackageInstantiation.Copies <pyVHDLModel.Instantiation.PackageInstantiation.Copies>`, indexed by the original;
they are no declared items of the package instantiation, which a user or a parser builds, and they aren't indexed in its
namespace, which resolves the actuals of the generic map aspect. Every kind of declared item has
:class:`~pyVHDLModel.Base.CopyMixin` and a ``Copy()``: objects, types and subtypes (protected types and their bodies
too), subprograms, aliases, interface packages, attribute declarations and specifications, components, mode views, use
clauses, local packages, their package bodies and package instantiations, PSL declarations. A copied package
instantiation isn't instantiated itself: its generic map aspect is a copy, which isn't resolved.

The package body of the package instantiation (:attr:`Package.PackageBody <pyVHDLModel.DesignUnit.Package.PackageBody>`)
is the package body of the uninstantiated package: its shared declarations are the declarations of the generic-mapped
package body, the copies of its dependent declarations are kept with the other copies. A declarative part is copied
whole, e.g. a subprogram body with its declared items and statements, a local package with its generics and declared
items: the copies of its declared items are kept with the other copies too, at every nesting level, their parent is the
copied declarative part. A copied component is the component of the package instantiation (:attr:`Package.Components
<pyVHDLModel.DesignUnit.Package.Components>`). The package instantiation depends on the package body in the dependency
graph, as GHDL and nvc analyze the package body before the package instantiation.

A copy is an object of the pyVHDLModel class of its original: the copy of a ``pyGHDL.dom`` object is an object of
the pyVHDLModel class it derives from, without IIR node; a pyVHDLModel class, e.g.
:class:`~pyVHDLModel.Subprogram.OperatorDeclaration`, is kept.

The references of the copies are set, when :meth:`~pyVHDLModel.Design.ResolveTypeMarks` resolves the generic map aspect,
after the uninstantiated package was resolved (:meth:`PackageInstantiation.ResolveCopies
<pyVHDLModel.Instantiation.PackageInstantiation.ResolveCopies>`). A copy isn't looked up again: each of its references
is what the corresponding reference of its original denotes in the package instantiation
(:meth:`PackageInstantiation.MapToInstance <pyVHDLModel.Instantiation.PackageInstantiation.MapToInstance>`): a generic
denotes its actual, a copied declaration its copy, a shared declaration itself. GHDL redirects the references to an
interface type the same way. A subtype sets its base type, the alias of a copied subprogram references the copy (again
after :meth:`~pyVHDLModel.Design.ResolveAliasSignatures`), the implicit operations of a copied type are created from its
copied element type. :meth:`~pyVHDLModel.Design.ResetAnalysis` removes the copies, a new analysis creates new ones.

.. code-block:: vhdl

   package gp is
     generic (
       type T;
       constant C : natural := 3
     );
     type arr  is array (natural range <>) of T;    -- copied: names T
     type bits is array (natural range <>) of bit;  -- shared
     subtype word is bits(0 to C - 1);              -- copied: names C
     constant L : natural := 8;                     -- shared
     function f(a : arr) return T;                  -- copied: names arr and T
     function g(a : bits) return natural;           -- shared
     alias h is f [arr return T];                   -- copied: names f, arr and T
     type node;
     type ptr  is access node;                      -- copied: names node, copied in the next pass
     type node is record                            -- copied: names T
       value : T;
       next  : ptr;
     end record;
   end package;

   package p is new work.gp generic map (T => integer);

In ``p``, the copy of ``f`` has a parameter of the copy of ``arr`` and returns ``integer``; the copy of ``h`` aliases
the copy of ``f``; ``bits``, ``L`` and ``g`` are the declarations of ``gp``:

.. code-block:: python

   copies = instantiation.Copies
   print(copies[functionF].Original is functionF)                                   # True
   print(copies[functionF].ReturnType.Reference is integer)                         # True
   print(copies[functionF].ParameterItems[0].Subtype.Reference is copies[typeArr])  # True
   print(copies[aliasH].Name.Reference is copies[functionF])                        # True
   print(instantiation.MapToInstance(functionF) is copies[functionF])               # True
   print(instantiation.MapToInstance(functionG) is functionG)                       # True

``ieee.fixed_pkg`` copies its 4 generics and 30 of the 465 declared items of ``ieee.fixed_generic_pkg``: the functions
naming a generic, e.g. in the default of a parameter. ``ieee.float_pkg`` copies its 8 generics and 71 of the 275
declared items of ``ieee.float_generic_pkg``: 63 subprograms naming a generic and 8 aliases naming one of them.

.. code-block:: vhdl

   package gb is
     generic (
       type T;
       constant N : natural := 8
     );
     function f(a : T) return T;                   -- copied: names T
     function g return natural;                    -- copied: its body names N
     function h return natural;                    -- shared
     constant C : natural;                         -- copied: its full declaration names N
   end package;

   package body gb is
     function f(a : T) return T is                 -- copied: names T
       type store  is array (0 to N - 1) of T;     -- copied with f
       variable v : store;                         -- copied with f
     begin
       v(0) := a;
       return v(0);
     end function;

     function g return natural is                  -- copied: names N
     begin
       return N;
     end function;

     function h return natural is                  -- shared
     begin
       return 1;
     end function;

     constant C : natural := N + 1;                -- copied: names N
     constant D : natural := 2;                    -- shared
   end package body;

   package p is new work.gb generic map (T => integer, N => 4);

In ``p``, the copy of the body of ``f`` declares the copies of ``store`` and ``v``; the copy of ``v`` has the subtype of
the copy of ``store``, whose element type is ``integer``. The copy of the deferred constant ``C`` references the copy of
its full declaration:

.. code-block:: python

   copies = instantiation.Copies
   print(instantiation.PackageBody is packageBody)                      # True
   print(copies[storeType].Parent is copies[functionFBody])             # True
   print(copies[variableV].Subtype.Reference is copies[storeType])      # True
   print(copies[storeType].ElementType.Reference is integer)            # True
   print(copies[constantC].ConstantReference is copies[constantCFull])  # True
   print(instantiation.MapToInstance(functionHBody) is functionHBody)   # True

.. rubric:: Visibility

A package instantiation provides its declarations to use clauses and expanded names, as GHDL and nvc do
(:meth:`PackageInstantiation.IterateDeclarations <pyVHDLModel.Instantiation.PackageInstantiation.IterateDeclarations>`):
the copies of its generics, then the declarations of the uninstantiated package, each replaced by its copy, if copied.
Each is visible by its own identifier, no special key is needed: with ``package p is new work.gp generic map (T =>
integer, C => 5);``,

* ``use work.p.all;`` makes ``T``, ``C``, ``arr`` (copy) and ``bits`` (shared) visible;
* ``use work.p.T;`` makes the copy of ``T`` visible
  (:meth:`~pyVHDLModel.DesignUnit.Package.IterateMemberDeclarations`);
* an expanded name ``work.p.T`` or ``p.T`` (after ``use work.p;``) denotes the copy of ``T``
  (:meth:`PackageInstantiation.FindMemberDeclarations
  <pyVHDLModel.Instantiation.PackageInstantiation.FindMemberDeclarations>`);
* ``use work.gp.all;`` names the uninstantiated package, which is reported
  (:exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`).

A type mark naming the copy of a generic type denotes the actual
(:meth:`DeclarativeRegionMixin.ResolveTypeMark <pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveTypeMark>`):
``signal s : T;`` after ``use work.p.all;`` has the subtype ``integer``. So GHDL and nvc accept ``s <= i;`` with a
signal ``i`` of type ``integer``, and reject ``s <= 1.5;``. A generic type without actual denotes its copy. The copy of
a generic constant denotes its actual (:meth:`~pyVHDLModel.Instantiation.PackageInstantiation.MapToInstance`), when an
expression naming it is resolved.

A shared declaration is one declaration in all instances of a package: two use clauses importing ``bits`` from two
instances import the same declaration, which is no conflict in the model, while VHDL declares one type per instance.

.. _ANALYZE/ObjectAnalysis/IndexImplicitOperations:

2. Index Implicit Operations
============================

:meth:`Design.IndexImplicitOperations <pyVHDLModel.Design.IndexImplicitOperations>` creates the implicit operations of
every full type (IEEE Std 1076-2008, 5 and 9.2; :attr:`FullType.ImplicitOperations
<pyVHDLModel.Type.FullType.ImplicitOperations>`) and adds them to the namespace of the region declaring the type. It
runs after :ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks`: the operations of an array type depend on its element type.
The implicit operations of a type imported by a use clause are imported with it. A design without library ``std`` raises
a :exc:`~pyVHDLModel.Exception.LibraryNotFoundError`.

.. _ANALYZE/ObjectAnalysis/ResolveAliasSignatures:

3. Resolve Alias Signatures
===========================

:meth:`Design.ResolveAliasSignatures <pyVHDLModel.Design.ResolveAliasSignatures>` resolves the name of every alias with
a signature to the overload of the same parameter and result type profile (:meth:`Alias.ResolveSignature
<pyVHDLModel.Declaration.Alias.ResolveSignature>`). It runs after :ref:`ANALYZE/ObjectAnalysis/IndexImplicitOperations`:
an alias may denote an implicit operation. A name, which can't be resolved, and a signature, which no overload matches,
are reported as :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.

.. _ANALYZE/ObjectAnalysis/ResolveResolutionFunctions:

4. Resolve Resolution Functions
===============================

:meth:`Design.ResolveResolutionFunctions <pyVHDLModel.Design.ResolveResolutionFunctions>` resolves the resolution
indications of all subtype indications (IEEE Std 1076-2008, 4.6;
:meth:`SubtypeSymbol.ResolveResolutionFunctions <pyVHDLModel.Symbol.SubtypeSymbol.ResolveResolutionFunctions>`): a
resolution function name references the first function of its name visible at the declaration, which resolves the
base type of the subtype indication (:meth:`Function.IsResolutionFunctionOf
<pyVHDLModel.Subprogram.Function.IsResolutionFunctionOf>`), e.g. the implicit ``maximum`` of ``integer_vector`` or an
alias of a function; an array element resolution resolves the element type, a record resolution each named record
element's type. A name, which can't be resolved, is reported as :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.


.. _ANALYZE/StatementAnalysis:

Statement Analysis
******************

:meth:`Design.AnalyzeStatements <pyVHDLModel.Design.AnalyzeStatements>` runs last, after the object analysis.

.. _ANALYZE/StatementAnalysis/LinkLoopControlStatements:

1. Link Loop Control Statements
===============================

:meth:`Design.LinkLoopControlStatements <pyVHDLModel.Design.LinkLoopControlStatements>` links each next and exit
statement of a process or subprogram to the loop statement it controls (IEEE Std 1076-2008, 10.11 and 10.12;
:data:`LoopControlStatement.Loop <pyVHDLModel.Sequential.LoopControlStatement.Loop>`):

.. code-block:: VHDL

   outer : for i in 0 to 3 loop
     inner : loop
       next outer when i = 1;  -- controls loop 'outer'
       exit;                   -- controls loop 'inner', the innermost enclosing loop
     end loop;
   end loop;

* A loop label denotes an enclosing loop statement of that label; the loop symbol references it too
  (:data:`LoopSymbol.Loop <pyVHDLModel.Symbol.LoopSymbol.Loop>`). A loop label naming another statement, a loop
  statement not enclosing the next or exit statement, or no statement at all is reported as
  :exc:`~pyVHDLModel.Warning.LoopControlWarning`.
* A statement without loop label controls the innermost enclosing loop statement. Outside of every loop statement, it's
  reported as :exc:`~pyVHDLModel.Warning.LoopControlWarning`.
* The search ends at the process or subprogram containing the statement: a procedure declared in a process can't leave
  a loop of the process.


.. _ANALYZE/OnDemand:

On-Demand Analyses
******************

The package :mod:`pyVHDLModel.Analysis` contains analyses, which :meth:`Design.Analyze <pyVHDLModel.Design.Analyze>`
doesn't run. They are called when their result is needed:

:ref:`Attribute index <ANALYZE/Attributes>`
   Find attribute specifications, and the value of an attribute of a named entity.
:ref:`Execution paths <ANALYZE/Paths>`
   Enumerate the execution paths of a process: their conditions, and the values they assign.
:ref:`State machines <ANALYZE/StateMachines>`
   Extract state machines from processes: states, transitions, actions, clock and reset.

.. toctree::
   :hidden:

   Attributes
   Paths
   StateMachines
