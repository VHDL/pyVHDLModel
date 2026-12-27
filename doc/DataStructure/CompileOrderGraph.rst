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
document or the edge exists. It adds the same edge between the document vertices of the dependency graph, stores the
cycles of documents as key-value pair ``cycles`` (:ref:`STRUCT/CompileOrderGraph/Cycles`), then it sets the key-value
pair ``computed`` of the compile order graph to ``True``.

Documents without dependencies between them have no edges; they may be compiled in any order.


.. _STRUCT/CompileOrderGraph/Reading:

Reading the Graph
*****************

:meth:`Design.IterateDocumentsInCompileOrder <pyVHDLModel.Design.IterateDocumentsInCompileOrder>` iterates the documents
in compile order: a document after all documents it depends on. It iterates the graph topologically
(:meth:`Graph.IterateTopologically <pyTooling.Graph.BaseGraph.IterateTopologically>`), which yields a vertex after the
destinations of its outbound edges. Without ``computed`` (not analyzed), it raises
:exc:`~pyVHDLModel.Exception.CompileOrderNotComputedError`, with a cycle (``cycles`` isn't empty) a
:exc:`~pyVHDLModel.Exception.CompileOrderCycleError`.


.. _STRUCT/CompileOrderGraph/Cycles:

Cycles
******

Documents depending on each other in a cycle have no compile order, although their design units may have an order of
analysis: e.g. :file:`a.vhdl` declares package ``P`` and an entity using package ``Q``, :file:`b.vhdl` declares package
``Q`` and an entity using package ``P``. A tool analyzing the documents file by file fails in either order, e.g.
``ghdl -a a.vhdl b.vhdl``; a tool ordering the design units itself succeeds, e.g. ``ghdl -i`` and ``ghdl -m``.

:meth:`~pyVHDLModel.Design.ComputeCompileOrder` reports each cycle as
:exc:`~pyVHDLModel.Warning.CompileOrderCycleWarning`, a critical warning naming the documents
(:attr:`~pyVHDLModel.Warning.CompileOrderCycleWarning.Documents`), and keeps the cycles as key-value pair ``cycles``:
a tuple of cycles, each a tuple of documents. :meth:`Design.Analyze <pyVHDLModel.Design.Analyze>` completes, as the
object analysis orders by design units (:ref:`ANALYZE/DependencyAnalysis/ComputeCompileOrder`), but
:meth:`~pyVHDLModel.Design.IterateDocumentsInCompileOrder` raises a :exc:`~pyVHDLModel.Exception.CompileOrderCycleError`
naming the cycles:

.. code-block:: python

   from pathlib                import Path

   from pyTooling.Warning      import WarningCollector

   from pyVHDLModel            import Design, Document
   from pyVHDLModel.DesignUnit import Entity, Package, UseClause
   from pyVHDLModel.Exception  import CompileOrderCycleError
   from pyVHDLModel.Name       import AllName, SelectedName, SimpleName
   from pyVHDLModel.Symbol     import AllPackageMembersReferenceSymbol

   def usePackage(identifier):
     return [UseClause([AllPackageMembersReferenceSymbol(AllName(SelectedName(identifier, SimpleName("work"))))])]

   a = Document(Path("a.vhdl"))
   a.AddDesignUnit(Package("P"))
   a.AddDesignUnit(Entity("E2", usePackage("Q")))
   b = Document(Path("b.vhdl"))
   b.AddDesignUnit(Package("Q"))
   b.AddDesignUnit(Entity("E1", usePackage("P")))

   cycleDesign = Design("cycle")
   cycleDesign.LoadStdLibrary()
   cycleDesign.AddDocument(a, cycleDesign.GetLibrary("lib"))
   cycleDesign.AddDocument(b, cycleDesign.GetLibrary("lib"))

   with WarningCollector() as collector:
     cycleDesign.Analyze()

   for warning in collector.Warnings:
     print(warning)

   # Documents 'a.vhdl', 'b.vhdl' depend on each other in a cycle: they have no compile order.

   print(cycleDesign.CompileOrderGraph["cycles"] == ((a, b), ))  # True

   try:
     list(cycleDesign.IterateDocumentsInCompileOrder())
   except CompileOrderCycleError as ex:
     print(ex.__notes__)  # ['Cycle: a.vhdl, b.vhdl']

.. important::

   Without a :class:`~pyTooling.Warning.WarningCollector`, the critical warning raises an
   :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` (its cause is the warning), and
   :meth:`Design.Analyze <pyVHDLModel.Design.Analyze>` stops after the dependency analysis, as for the other critical
   warnings of the analysis.

Design units depending on each other in a cycle, e.g. package ``U`` using ``V``, which uses ``U``, have no order of
analysis at all (IEEE Std 1076-2008, 13.5); GHDL reports "recursive dependency of design unit". They are reported as
:exc:`~pyVHDLModel.Warning.DesignUnitCycleWarning`, in addition to a ``CompileOrderCycleWarning``, if they are in
different documents.


.. _STRUCT/CompileOrderGraph/DesignUnitOrder:

Order of Design Units in a Document
***********************************

The design units of a document are analyzed in textual order (IEEE Std 1076-2008, 13.1), and a design unit is analyzed
after the primary units it references (IEEE Std 1076-2008, 13.5). The compile order graph has no edge within a document,
so a design unit declared too early isn't visible in the graph. :meth:`~pyVHDLModel.Design.ComputeCompileOrder` reports
it as :exc:`~pyVHDLModel.Warning.DesignUnitOrderWarning`, a critical warning naming the design unit
(:attr:`~pyVHDLModel.Warning.DesignUnitOrderWarning.DesignUnit`) and the primary units declared after it
(:attr:`~pyVHDLModel.Warning.DesignUnitOrderWarning.PrimaryUnits`):

.. code-block:: python

   c = Document(Path("c.vhdl"))
   c.AddDesignUnit(Entity("E", usePackage("P")))
   c.AddDesignUnit(Package("P"))

   orderDesign = Design("order")
   orderDesign.LoadStdLibrary()
   orderDesign.AddDocument(c, orderDesign.GetLibrary("lib"))

   with WarningCollector() as collector:
     orderDesign.Analyze()

   for warning in collector.Warnings:
     print(warning)

   # Entity 'E' references Package 'P' declared after it in document 'c.vhdl'.

* An architecture and a package body reference their entity and package.
* A component instantiation references the package declaring the component, not the entity it's bound to.
* A package body isn't a primary unit: the body of a generic package may follow the package's instantiation. GHDL
  requires the body before the instantiation.
* Design units depending on each other in a cycle are reported as a cycle only (:ref:`STRUCT/CompileOrderGraph/Cycles`).

The object analysis visits the design units in their order of analysis, so the model is complete.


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
