.. _STRUCT/HierarchyGraph:

Hierarchy Graph
###############

The hierarchy graph (:attr:`Design.HierarchyGraph <pyVHDLModel.Design.HierarchyGraph>`) is a
:class:`pyTooling.Graph.Graph` describing the design hierarchy: which entity is implemented by which architectures,
and which entities an architecture instantiates. Its roots are the top-level entities of the design.

:ref:`ANALYZE/DependencyAnalysis/CreateHierarchyGraph` (:meth:`Design.CreateHierarchyGraph
<pyVHDLModel.Design.CreateHierarchyGraph>`) derives it from the :ref:`STRUCT/DependencyGraph` near the end of the
dependency analysis (:ref:`ANALYZE/DependencyAnalysis`), after the architectures and instantiations are linked; before,
it's empty. A new analysis replaces it by a new graph (:meth:`~pyVHDLModel.Design.ResetAnalysis`).


.. _STRUCT/HierarchyGraph/Vertices:

Vertices
********

Each entity and architecture vertex of the dependency graph is copied with its key-value pairs: the vertex ID (e.g.
``lib.counter``, ``lib.counter(rtl)``), the value referencing the design unit, ``kind`` (a member of
:class:`~pyVHDLModel.DependencyGraphVertexKind`) and ``predefined``. Both vertices reference each other:

``dependencyVertex``
   The design unit's vertex in the dependency graph.

The dependency graph's vertex references the copy by its key-value pair ``hierarchyVertex``, the design unit by
:attr:`DesignUnit.HierarchyVertex <pyVHDLModel.DesignUnit.DesignUnit.HierarchyVertex>`. Packages, package bodies,
contexts, configurations and components have no vertex.


.. _STRUCT/HierarchyGraph/Edges:

Edges
*****

An edge points downwards in the hierarchy: from an entity to its architectures, and from an architecture to the entities
it instantiates. It has the key-value pair ``kind`` of the dependency graph's edge it's copied from, a member of
:class:`~pyVHDLModel.DependencyGraphEdgeKind`, and no value.

Implementation
   An implementation edge of the dependency graph (``EntityImplementation``, architecture |rarr| entity) is copied in
   reverse direction: entity |rarr| architecture.
Instantiation
   An entity instantiation edge of the dependency graph (``EntityInstantiation``) is copied in the same direction:
   architecture |rarr| instantiated entity. A component instantiation edge (``ComponentInstantiation``, architecture
   |rarr| component) leads through the component's ``EntityBinding`` edge to the entity the component is bound to: it
   becomes an edge architecture |rarr| entity of kind ``ComponentInstantiation``. The instantiation of a blackbox
   component has no edge. An architecture instantiating the same entity several times has one edge to it, with the kind
   of the first instantiation. Package instantiations aren't copied.


.. _STRUCT/HierarchyGraph/TopLevel:

Top-Level
*********

A root vertex (no inbound edges, :meth:`Graph.IterateRoots <pyTooling.Graph.BaseGraph.IterateRoots>`) is an entity,
which no architecture instantiates. :attr:`Design.TopLevel <pyVHDLModel.Design.TopLevel>` returns the entity of the
single root vertex; it adds the key-value pair ``toplevel`` (the root vertex) to the hierarchy graph and caches the
entity. More than one root raises :exc:`~pyVHDLModel.Exception.AmbiguousTopLevelError`, an empty hierarchy graph (not
analyzed) :exc:`~pyVHDLModel.Exception.HierarchyNotComputedError`.


.. _STRUCT/HierarchyGraph/Reading:

Reading the Graph
*****************

The graph is read with the :mod:`pyTooling.Graph` API, e.g.:

* :meth:`Graph.IterateRoots <pyTooling.Graph.BaseGraph.IterateRoots>` iterates the top-level entities,
  :meth:`Graph.IterateLeafs <pyTooling.Graph.BaseGraph.IterateLeafs>` the architectures instantiating nothing and the
  entities without architecture.
* :meth:`Vertex.IterateSuccessorVertices <pyTooling.Graph.Vertex.IterateSuccessorVertices>` iterates the architectures
  of an entity or the entities instantiated by an architecture.
* :meth:`Vertex.IterateVerticesDFS <pyTooling.Graph.Vertex.IterateVerticesDFS>` and
  :meth:`Vertex.IterateVerticesBFS <pyTooling.Graph.Vertex.IterateVerticesBFS>` walk the hierarchy below a vertex.


.. _STRUCT/HierarchyGraph/Example:

Example
*******

The hierarchy graph of the :ref:`STRUCT/Graphs/ExampleDesign`:

.. mermaid::
   :caption: Hierarchy graph of the example design.

   %%{init: { "flowchart": { "nodeSpacing": 15, "rankSpacing": 30, "curve": "linear", "useMaxWidth": false } } }%%
   graph TD
     toplevel("lib.toplevel"); toplevel_rtl("lib.toplevel(rtl)")
     counter("lib.counter"); counter_rtl("lib.counter(rtl)")

     toplevel -->|EntityImplementation| toplevel_rtl
     toplevel_rtl -->|ComponentInstantiation| counter
     counter -->|EntityImplementation| counter_rtl

     classDef node fill:#eee,stroke:#777,font-size:smaller;

Its edges, the top-level and the hierarchy below the top-level. The instantiation of the component ``Counter`` is an
edge to the entity ``Counter``:

.. code-block:: python

   for edge in design.HierarchyGraph.IterateEdges():
     print(edge.Source.ID, "->", edge.Destination.ID, edge["kind"].name)

   # lib.counter -> lib.counter(rtl) EntityImplementation
   # lib.toplevel -> lib.toplevel(rtl) EntityImplementation
   # lib.toplevel(rtl) -> lib.counter ComponentInstantiation

   print(design.TopLevel.Identifier)            # Toplevel
   print(design.HierarchyGraph["toplevel"].ID)  # lib.toplevel

   for vertex in design.TopLevel.HierarchyVertex.IterateVerticesDFS():
     print(vertex.ID)

   # lib.toplevel
   # lib.toplevel(rtl)
   # lib.counter
   # lib.counter(rtl)

   entity = library.Entities["counter"]
   print(entity.HierarchyVertex["dependencyVertex"] is entity.DependencyVertex)  # True
