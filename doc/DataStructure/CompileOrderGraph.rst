.. _STRUCT/CompileOrderGraph:

Compile Order Graph
###################

The compile order graph (:attr:`Design.CompileOrderGraph <pyVHDLModel.Design.CompileOrderGraph>`) is a
:class:`pyTooling.Graph.Graph` of the design's documents (VHDL source files). An edge says, which document must be
compiled before another one.

The dependency analysis (:ref:`ANALYZE/DependencyAnalysis`) creates it in two steps; before, it's empty:

#. :ref:`ANALYZE/DependencyAnalysis/CreateCompileOrderGraph` (:meth:`Design.CreateCompileOrderGraph
   <pyVHDLModel.Design.CreateCompileOrderGraph>`) adds a vertex per document to the :ref:`STRUCT/DependencyGraph` and
   copies it into the compile order graph.
#. :ref:`ANALYZE/DependencyAnalysis/ComputeCompileOrder` (:meth:`Design.ComputeCompileOrder
   <pyVHDLModel.Design.ComputeCompileOrder>`), the last step of the dependency analysis, derives the edges from the
   dependency graph and marks the graph as computed.

A new analysis replaces it by a new graph (:meth:`~pyVHDLModel.Design.ResetAnalysis`).


.. _STRUCT/CompileOrderGraph/Vertices:

Vertices
********

A vertex per document of the design (:attr:`Design.Documents <pyVHDLModel.Design.Documents>`), copied from the
document's vertex in the dependency graph: the vertex ID is the document's path (e.g. ``counter.vhdl``), the value
references the :class:`~pyVHDLModel.Document`, the key-value pair ``kind`` is
:attr:`DependencyGraphVertexKind.Document <pyVHDLModel.DependencyGraphVertexKind.Document>`. Both vertices reference
each other:

``dependencyVertex``
   The document's vertex in the dependency graph.

The dependency graph's vertex references the copy by its key-value pair ``compileOrderVertex``, the document by
:attr:`Document.CompileOrderVertex <pyVHDLModel.Document.CompileOrderVertex>`. The documents of the predefined libraries
built by pyVHDLModel (:attr:`Library.IsPredefined <pyVHDLModel.Library.IsPredefined>`) aren't documents of the design:
they have no vertex.


.. _STRUCT/CompileOrderGraph/Edges:

Edges
*****

An edge points from a document to a document it depends on, which must be compiled before. Its key-value pair ``kind``
is ``CompileOrder`` (:class:`~pyVHDLModel.DependencyGraphEdgeKind`); it has no value.

:meth:`~pyVHDLModel.Design.ComputeCompileOrder` iterates the edges of the dependency graph, which make a design unit
depend on another design unit: an implementation, an instantiation, a use clause or a context reference. The
destination of a component instantiation is the design unit declaring the component, not the entity the component is
bound to: the default binding is resolved at elaboration (IEEE Std 1076-2008, 14.2), so a document instantiating a
component is compiled after the package declaring it, in any order to the entity's document. An edge, whose
destination is in a predefined library built by pyVHDLModel, is skipped: such a design unit has no document to compile.
A library ``std`` or ``ieee`` read from VHDL source files is ordered like any other library. For each edge, it resolves
the source and the destination to their documents and adds an edge between their vertices, unless both are the same
document or the edge exists. It adds the same edge between the document vertices of the dependency graph, then it sets
the key-value pair ``computed`` of the compile order graph to ``True``.

Documents without dependencies between them have no edges; they may be compiled in any order.


.. _STRUCT/CompileOrderGraph/Reading:

Reading the Graph
*****************

:meth:`Design.IterateDocumentsInCompileOrder <pyVHDLModel.Design.IterateDocumentsInCompileOrder>` iterates the documents
in compile order: a document after all documents it depends on. It iterates the graph topologically
(:meth:`Graph.IterateTopologically <pyTooling.Graph.BaseGraph.IterateTopologically>`), which yields a vertex after the
destinations of its outbound edges. Without ``computed`` (not analyzed), it raises
:exc:`~pyVHDLModel.Exception.CompileOrderNotComputedError`.

.. attention::

   Documents depending on each other in a cycle have no compile order, although their design units have one: e.g.
   :file:`a.vhdl` declares package ``P`` and an entity using package ``Q``, :file:`b.vhdl` declares package ``Q`` and an
   entity using package ``P``. :meth:`~pyTooling.Graph.BaseGraph.IterateTopologically` raises
   :exc:`~pyTooling.Graph.CycleError` then, and so does :meth:`Design.Analyze <pyVHDLModel.Design.Analyze>`: the object
   analysis (:meth:`~pyVHDLModel.Design.AnalyzeObjects`) iterates the design units in compile order.


.. _STRUCT/CompileOrderGraph/Example:

Example
*******

The compile order graph of the :ref:`STRUCT/Graphs/ExampleDesign`:

.. mermaid::
   :caption: Compile order graph of the example design.

   %%{init: { "flowchart": { "nodeSpacing": 15, "rankSpacing": 30, "curve": "linear", "useMaxWidth": false } } }%%
   graph LR
     utilities_vhdl("utilities.vhdl"); counter_vhdl("counter.vhdl"); toplevel_vhdl("toplevel.vhdl")

     toplevel_vhdl -->|CompileOrder| utilities_vhdl
     counter_vhdl -->|CompileOrder| utilities_vhdl

     classDef node fill:#eee,stroke:#777,font-size:smaller;

:file:`counter.vhdl` depends on :file:`utilities.vhdl` (use clause of entity ``Counter``), so does
:file:`toplevel.vhdl` (use clause of entity ``Toplevel``, instantiation of the component ``Counter`` declared in package
``Utilities``). :file:`toplevel.vhdl` doesn't depend on :file:`counter.vhdl`: both may be compiled in any order after
:file:`utilities.vhdl`.

.. code-block:: python

   for document in design.IterateDocumentsInCompileOrder():
     print(document.Path)

   # utilities.vhdl
   # counter.vhdl
   # toplevel.vhdl

   for edge in design.CompileOrderGraph.IterateEdges():
     print(edge.Source.ID, "->", edge.Destination.ID)

   # counter.vhdl -> utilities.vhdl
   # toplevel.vhdl -> utilities.vhdl

   print(design.CompileOrderGraph["computed"])  # True

The same edges are in the dependency graph, between the document vertices:

.. code-block:: python

   dependencyVertex = counter.CompileOrderVertex["dependencyVertex"]
   for edge in dependencyVertex.IterateOutboundEdges():
     print(edge.Destination.ID, edge["kind"].name)

   # utilities.vhdl CompileOrder
