.. _STRUCT/DependencyGraph:

Dependency Graph
################

The dependency graph (:attr:`Design.DependencyGraph <pyVHDLModel.Design.DependencyGraph>`) is a
:class:`pyTooling.Graph.Graph`. Its vertices are the documents (VHDL source files), the VHDL libraries and the design
units and components of a design, its edges are the dependencies between them, e.g. an architecture implementing an
entity or a use clause referencing a package. The :ref:`STRUCT/HierarchyGraph` and the :ref:`STRUCT/CompileOrderGraph`
are derived from it.

The dependency analysis (:ref:`ANALYZE/DependencyAnalysis`, :meth:`Design.AnalyzeDependencies
<pyVHDLModel.Design.AnalyzeDependencies>`, called by :meth:`Design.Analyze <pyVHDLModel.Design.Analyze>`) creates and
fills the graph; before, it's empty:

#. :ref:`ANALYZE/DependencyAnalysis/CreateDependencyGraph` creates a vertex per library and design unit, without edges.
#. :ref:`ANALYZE/DependencyAnalysis/CreateCompileOrderGraph` adds a vertex per document and an edge from each design
   unit to its document.
#. The linking steps, e.g. :ref:`ANALYZE/DependencyAnalysis/LinkArchitectures` or
   :ref:`ANALYZE/DependencyAnalysis/LinkInstantiations`, resolve the references of the design units and add an edge
   per resolved reference (:ref:`STRUCT/DependencyGraph/Edges`).
   :ref:`ANALYZE/DependencyAnalysis/LinkComponents` adds a vertex per component declaration, with an edge to its
   declaring design unit and an edge to the entity it's bound to.
#. :ref:`ANALYZE/DependencyAnalysis/CreateHierarchyGraph` copies the entities, the architectures and their
   implementation and instantiation edges into the hierarchy graph.
#. :ref:`ANALYZE/DependencyAnalysis/ComputeCompileOrder` adds the edges of the compile order between the documents.

A new analysis replaces the graph by a new one (:meth:`~pyVHDLModel.Design.ResetAnalysis`): read it from the design
after each analysis, a reference to the old graph doesn't see the new vertices.


.. _STRUCT/DependencyGraph/Vertices:

Vertices
********

A vertex references its model element by its value (:attr:`Vertex.Value <pyTooling.Graph.Vertex.Value>`), and the
model element references its vertex. The vertex ID is unique in the graph and built from normalized identifiers
(lowercase). The key-value pair ``kind`` is the vertex kind, a member of
:class:`~pyVHDLModel.DependencyGraphVertexKind`.

.. list-table::
   :header-rows: 1

   * - Vertex
     - Vertex ID
     - Reference to the vertex
   * - :class:`~pyVHDLModel.Library`
     - ``lib``
     - :attr:`Library.DependencyVertex <pyVHDLModel.Library.DependencyVertex>`
   * - context, package (also a package instantiation), entity or configuration
     - ``lib.unit``
     - :attr:`DesignUnit.DependencyVertex <pyVHDLModel.DesignUnit.DesignUnit.DependencyVertex>`
   * - :class:`~pyVHDLModel.DesignUnit.PackageBody`
     - ``lib.package(body)``
     - :attr:`DesignUnit.DependencyVertex <pyVHDLModel.DesignUnit.DesignUnit.DependencyVertex>`
   * - :class:`~pyVHDLModel.DesignUnit.Architecture`
     - ``lib.entity(architecture)``
     - :attr:`DesignUnit.DependencyVertex <pyVHDLModel.DesignUnit.DesignUnit.DependencyVertex>`
   * - :class:`~pyVHDLModel.DesignUnit.Component` declared in a package or an architecture
     - ``lib.package:component``, ``lib.entity(architecture):component``
     - :attr:`Component.DependencyVertex <pyVHDLModel.DesignUnit.Component.DependencyVertex>`
   * - :class:`~pyVHDLModel.DesignUnit.Component` declared in a block or generate statement
     - ``lib.entity(architecture):label:component``
     - :attr:`Component.DependencyVertex <pyVHDLModel.DesignUnit.Component.DependencyVertex>`
   * - :class:`~pyVHDLModel.Document`
     - the document's path, e.g. ``counter.vhdl``
     - key-value pair ``dependencyVertex`` of :attr:`Document.CompileOrderVertex
       <pyVHDLModel.Document.CompileOrderVertex>`

A component's vertex ID starts with the ID of the design unit declaring it, followed by the label of each block or
generate statement enclosing the component and the component's identifier, separated by ``:``, e.g.
``lib.toplevel(rtl):gen:counter``. A branch of an if-generate statement and an alternative of a case-generate statement
add the alternative label in parenthesis, e.g. ``gen(fast)``, or the position of the alternative, starting at 1, if it
has no alternative label, e.g. ``gen(2)`` for an else branch. A component, which a package instantiation doesn't copy,
is the component of the generic package: it has one vertex, with the ID of the generic package.

The documents of the predefined libraries built by pyVHDLModel (:attr:`Library.IsPredefined
<pyVHDLModel.Library.IsPredefined>`, e.g. by :meth:`~pyVHDLModel.Design.LoadStdLibrary`) aren't documents of the design:
they have no vertex.

.. _STRUCT/DependencyGraph/Vertices/KeyValuePairs:

Key-Value Pairs
===============

``kind``
   Every vertex: its kind, a member of :class:`~pyVHDLModel.DependencyGraphVertexKind`.
``predefined``
   Libraries, design units and components: ``True``, if the library's name is ``std`` or ``ieee``, also for a library
   read from VHDL source files (unlike :attr:`Library.IsPredefined <pyVHDLModel.Library.IsPredefined>`); a component has
   the value of its declaring design unit. A document vertex has no ``predefined``.
``compileOrderVertex``
   Documents: the document's vertex in the :ref:`STRUCT/CompileOrderGraph`.
``hierarchyVertex``
   Entities and architectures: the design unit's vertex in the :ref:`STRUCT/HierarchyGraph`.


.. _STRUCT/DependencyGraph/Edges:

Edges
*****

An edge points from the dependent vertex (source) to the vertex it depends on (destination), e.g. from an architecture
to its entity, from a design unit to its document, from a component to its declaring design unit and to the entity
it's bound to. The key-value pair ``kind`` is the edge kind, a member of :class:`~pyVHDLModel.DependencyGraphEdgeKind`.

An edge kind combines the kind of the destination with a relation, e.g. ``UseClause`` is ``Package | Reference``,
``EntityInstantiation`` is ``Entity | Instantiation``. A test for one of the parts selects a group of kinds:
``DependencyGraphEdgeKind.Instantiation in edge["kind"]`` is ``True`` for every instantiation, whatever it instantiates.

The edge's value (:attr:`Edge.Value <pyTooling.Graph.Edge.Value>`) references the language construct causing the
dependency, e.g. the use clause or the instantiation. An implicit dependency has none (``None``): a primary unit
references library ``std``, its working library and package ``std.standard`` without a clause; a component is bound to
its entity by the default binding indication (IEEE Std 1076-2008, 7.3.3), without a binding indication. Each reference
is an edge of its own, so two use clauses of the same package are two parallel edges.

.. list-table::
   :header-rows: 1

   * - Edge kind
     - Source |rarr| destination
     - Value
     - Added by
   * - ``SourceFile``
     - design unit |rarr| its document
     - ``None``
     - :meth:`~pyVHDLModel.Design.CreateCompileOrderGraph`
   * - ``LibraryClause``
     - primary unit or context |rarr| library
     - the :class:`~pyVHDLModel.DesignUnit.LibraryClause`, ``None`` if implicit
     - :meth:`~pyVHDLModel.Design.LinkContexts`, :meth:`~pyVHDLModel.Design.LinkLibraryReferences`
   * - ``UseClause``
     - design unit or context |rarr| package
     - the :class:`~pyVHDLModel.DesignUnit.UseClause`, ``None`` if implicit
     - :meth:`~pyVHDLModel.Design.LinkContexts`, :meth:`~pyVHDLModel.Design.LinkPackageReferences`
   * - ``ContextReference``
     - design unit |rarr| context
     - the :class:`~pyVHDLModel.DesignUnit.ContextReference`
     - :meth:`~pyVHDLModel.Design.LinkContextReferences`
   * - ``EntityImplementation``
     - architecture |rarr| entity
     - ``None``
     - :meth:`~pyVHDLModel.Design.LinkArchitectures`
   * - ``PackageImplementation``
     - package body |rarr| package
     - ``None``
     - :meth:`~pyVHDLModel.Design.LinkPackageBodies`
   * - ``PackageInstantiation``
     - package instantiation |rarr| generic package and its body
     - ``None``
     - :meth:`~pyVHDLModel.Design.LinkPackageInstances`
   * - ``PackageInstantiation``
     - design unit with a generic interface package |rarr| generic package
     - the :class:`~pyVHDLModel.Interface.GenericPackageInterfaceItem`
     - :meth:`~pyVHDLModel.Design.LinkPackageReferences`
   * - ``EntityInstantiation``
     - architecture |rarr| instantiated entity
     - the :class:`~pyVHDLModel.Concurrent.EntityInstantiation`
     - :meth:`~pyVHDLModel.Design.LinkInstantiations`
   * - ``DeclaringPackage``
     - component |rarr| the package declaring it (also a package instantiation)
     - ``None``
     - :meth:`~pyVHDLModel.Design.LinkComponents`
   * - ``DeclaringArchitecture``
     - component |rarr| the architecture declaring it
     - ``None``
     - :meth:`~pyVHDLModel.Design.LinkComponents`
   * - ``EntityBinding``
     - component |rarr| the entity it's bound to
     - ``None``
     - :meth:`~pyVHDLModel.Design.LinkComponents`
   * - ``ComponentInstantiation``
     - architecture |rarr| instantiated component
     - the :class:`~pyVHDLModel.Concurrent.ComponentInstantiation`
     - :meth:`~pyVHDLModel.Design.LinkInstantiations`
   * - ``CompileOrder``
     - document |rarr| document to compile before
     - ``None``
     - :meth:`~pyVHDLModel.Design.ComputeCompileOrder`

A secondary unit has no library edges: it inherits the libraries of its primary unit. An instantiation nested in a
block or generate statement is an edge of the architecture; a component declared there is declared in the architecture
(``DeclaringArchitecture``). A component is bound to the entity
of its name in the library of its declaring design unit; a blackbox component has no ``EntityBinding`` edge, its
instantiations are reported as :exc:`~pyVHDLModel.Exception.BlackboxWarning`. ``ConfigurationInstantiation`` isn't
added yet: a configuration instantiation is reported as :exc:`~pyVHDLModel.Exception.NotImplementedWarning`, and a
configuration has no edge to its entity.


.. _STRUCT/DependencyGraph/Reading:

Reading the Graph
*****************

The graph is read with the :mod:`pyTooling.Graph` API, from the graph or from a model element's vertex:

* :meth:`Graph.IterateVertices <pyTooling.Graph.BaseGraph.IterateVertices>` and
  :meth:`Graph.IterateEdges <pyTooling.Graph.BaseGraph.IterateEdges>` iterate all vertices or edges, a predicate
  selects them, e.g. by ``kind``.
* :meth:`Graph.GetVertexByID <pyTooling.Graph.Graph.GetVertexByID>` finds a vertex by its ID, e.g. ``lib.counter``.
* :meth:`Vertex.IterateOutboundEdges <pyTooling.Graph.Vertex.IterateOutboundEdges>` and
  :meth:`Vertex.IterateSuccessorVertices <pyTooling.Graph.Vertex.IterateSuccessorVertices>` iterate what a vertex
  depends on, :meth:`Vertex.IterateInboundEdges <pyTooling.Graph.Vertex.IterateInboundEdges>` and
  :meth:`Vertex.IteratePredecessorVertices <pyTooling.Graph.Vertex.IteratePredecessorVertices>` what depends on it.


.. _STRUCT/DependencyGraph/Example:

Example
*******

The dependency graph of the :ref:`STRUCT/Graphs/ExampleDesign`, without the packages ``std.textio`` and ``std.env``
and their bodies:

.. mermaid::
   :caption: Dependency graph of the example design.

   %%{init: { "flowchart": { "nodeSpacing": 15, "rankSpacing": 30, "curve": "linear", "useMaxWidth": false } } }%%
   graph LR
     std("std"); std_standard("std.standard"); lib("lib")
     utilities("lib.utilities"); utilities_body("lib.utilities(body)"); utilities_counter("lib.utilities:counter")
     counter("lib.counter"); counter_rtl("lib.counter(rtl)")
     toplevel("lib.toplevel"); toplevel_rtl("lib.toplevel(rtl)")
     utilities_vhdl("utilities.vhdl"); counter_vhdl("counter.vhdl"); toplevel_vhdl("toplevel.vhdl")

     utilities -->|SourceFile| utilities_vhdl
     utilities_body -->|SourceFile| utilities_vhdl
     counter -->|SourceFile| counter_vhdl
     counter_rtl -->|SourceFile| counter_vhdl
     toplevel -->|SourceFile| toplevel_vhdl
     toplevel_rtl -->|SourceFile| toplevel_vhdl
     counter_rtl -->|EntityImplementation| counter
     toplevel_rtl -->|EntityImplementation| toplevel
     utilities_body -->|PackageImplementation| utilities
     std_standard -->|LibraryClause| std
     utilities -->|LibraryClause| std
     utilities -->|LibraryClause| lib
     counter -->|LibraryClause| std
     counter -->|LibraryClause| lib
     toplevel -->|LibraryClause| std
     toplevel -->|LibraryClause| lib
     utilities -->|UseClause| std_standard
     counter -->|UseClause| std_standard
     counter -->|UseClause| utilities
     toplevel -->|UseClause| std_standard
     toplevel -->|UseClause| utilities
     utilities_counter -->|DeclaringPackage| utilities
     utilities_counter -->|EntityBinding| counter
     toplevel_rtl -->|ComponentInstantiation| utilities_counter
     counter_vhdl -->|CompileOrder| utilities_vhdl
     toplevel_vhdl -->|CompileOrder| utilities_vhdl

     classDef node fill:#eee,stroke:#777,font-size:smaller;

The architecture ``rtl`` of ``Toplevel`` depends on its document, its entity and the instantiated component
``Counter``. The value of the instantiation edge is the instantiation:

.. code-block:: python

   architecture = library.Architectures["toplevel"]["rtl"]
   for edge in architecture.DependencyVertex.IterateOutboundEdges():
     print(edge.Destination.ID, edge["kind"].name)

   # toplevel.vhdl SourceFile
   # lib.toplevel EntityImplementation
   # lib.utilities:counter ComponentInstantiation

   edge = architecture.DependencyVertex.OutboundEdges[-1]
   print(edge.Value.Label)  # inst

The component ``Counter`` is declared in the package ``Utilities``, bound to the entity ``Counter`` and instantiated by
the architecture ``rtl`` of ``Toplevel``:

.. code-block:: python

   component = library.Packages["utilities"].Components["counter"]
   print(component.DependencyVertex.ID)  # lib.utilities:counter

   for edge in component.DependencyVertex.IterateOutboundEdges():
     print(edge.Destination.ID, edge["kind"].name)

   # lib.utilities DeclaringPackage
   # lib.counter EntityBinding

   for edge in component.DependencyVertex.IterateInboundEdges():
     print(edge.Source.ID, edge["kind"].name)

   # lib.toplevel(rtl) ComponentInstantiation

The packages of all libraries, the predefined ones of ``std`` first:

.. code-block:: python

   from pyVHDLModel import DependencyGraphVertexKind

   packages = design.DependencyGraph.IterateVertices(predicate=lambda v: v["kind"] is DependencyGraphVertexKind.Package)
   for vertex in packages:
     print(vertex.ID, vertex["predefined"])

   # std.standard True
   # std.textio True
   # std.env True
   # lib.utilities False

All instantiations, and the vertices depending on the entity ``Counter``:

.. code-block:: python

   from pyVHDLModel import DependencyGraphEdgeKind

   instantiations = design.DependencyGraph.IterateEdges(
     predicate=lambda e: DependencyGraphEdgeKind.Instantiation in e["kind"]
   )
   for edge in instantiations:
     print(edge.Source.ID, "->", edge.Destination.ID)

   # lib.toplevel(rtl) -> lib.utilities:counter

   entity = library.Entities["counter"]
   for vertex in entity.DependencyVertex.IteratePredecessorVertices():
     print(vertex.ID)

   # lib.counter(rtl)
   # lib.utilities:counter
