.. _STRUCT:

Data Structures
###############

Besides the document object model as a tree-like structure, pyVHDLModel has either lists, lookup dictionaries, direct
cross-references or dedicated data structure (tree, graph, …) for connecting multiple objects together.

.. _STRUCT/Graphs:

Graphs
******

pyVHDLModel uses the graph implementation from :py:mod:`pyTooling.Graph` as it provides an object oriented programming
interface to vertices and edges.

The three graphs below are each a :class:`pyTooling.Graph.Graph`, filled by the dependency analysis of
:meth:`Design.Analyze <pyVHDLModel.Design.Analyze>` (:ref:`ANALYZE/DependencyAnalysis`). A vertex references its model
element (library, document, design unit or component) by its value; vertices and edges have a key-value pair ``kind``.
A new analysis replaces the graphs (:meth:`~pyVHDLModel.Design.ResetAnalysis`).

.. _STRUCT/Graphs/DependencyGraph:

Dependency Graph
================

The dependency graph (:attr:`Design.DependencyGraph <pyVHDLModel.Design.DependencyGraph>`) describes the dependencies
between documents (VHDL source files), VHDL libraries, design units and components.
:class:`~pyVHDLModel.DependencyGraphVertexKind` lists the kinds of vertices, e.g. a document, a library, a package or a
component.

:class:`~pyVHDLModel.DependencyGraphEdgeKind` lists the relations, e.g. a design unit is declared in a document, a use
clause references a package, an architecture implements an entity or instantiates a component, a component is bound to
an entity, a document needs to be compiled before another document. An edge points from the source to the destination,
e.g. from the dependent vertex to the vertex it depends on.

|rarr| :ref:`STRUCT/DependencyGraph`


.. _STRUCT/Graphs/HierarchyGraph:

Hierarchy Graph
===============

The hierarchy graph (:attr:`Design.HierarchyGraph <pyVHDLModel.Design.HierarchyGraph>`) is derived from the dependency
graph by:

#. copying all entity and architecture vertices,
#. copying all implementation edges in reverse direction: from the entity to its architecture,
#. copying all entity instantiation edges in the same direction: from the architecture to the instantiated entity,
#. deriving an edge from each component instantiation edge: from the architecture through the component to the entity
   the component is bound to.

An architecture has one edge per instantiated entity.

The graph's root vertices (no inbound edges) are the top-level entities. If only a single root vertex exists, this
vertex references the toplevel of the design (:attr:`Design.TopLevel <pyVHDLModel.Design.TopLevel>`).

|rarr| :ref:`STRUCT/HierarchyGraph`


.. _STRUCT/Graphs/CompileOrderGraph:

Compile Order Graph
===================

The compile order graph (:attr:`Design.CompileOrderGraph <pyVHDLModel.Design.CompileOrderGraph>`) is derived from the
dependency graph by:

#. copying all document vertices,
#. iterating the implementation, instantiation, use clause and context reference edges in the dependency graph, whose
   destination isn't in a predefined library built by pyVHDLModel:

   #. resolve the source and the destination to the documents the design units are declared in; the destination of a
      component instantiation is the design unit declaring the component,
   #. resolve further which vertices correspond in the compile order graph,
   #. if the documents differ and the edge does not yet exist, add an edge between both documents in the compile
      order graph and in the dependency graph.

|rarr| :ref:`STRUCT/CompileOrderGraph`


.. _STRUCT/Graphs/ExampleDesign:

Example Design
==============

The examples on the graph pages use this design of three documents in library ``lib``: a package declaring the
component ``Counter``, with its body, an entity ``Counter`` using the package, and an entity ``Toplevel`` instantiating
the component, which is bound to the entity ``Counter``.

.. code-block:: vhdl

   -- utilities.vhdl
   package Utilities is
     component Counter is
     end component;
   end package;

   package body Utilities is
   end package body;

   -- counter.vhdl
   use work.Utilities.all;

   entity Counter is
   end entity;

   architecture rtl of Counter is
   begin
   end architecture;

   -- toplevel.vhdl
   use work.Utilities.all;

   entity Toplevel is
   end entity;

   architecture rtl of Toplevel is
   begin
     inst: component Counter;
   end architecture;

The same as pyVHDLModel instances, analyzed:

.. code-block:: python

   from pathlib                import Path

   from pyVHDLModel            import Design, Document
   from pyVHDLModel.Concurrent import ComponentInstantiation
   from pyVHDLModel.DesignUnit import Architecture, Component, Entity, Package, PackageBody, UseClause
   from pyVHDLModel.Name       import AllName, SelectedName, SimpleName
   from pyVHDLModel.Symbol     import AllPackageMembersReferenceSymbol, ComponentInstantiationSymbol, EntitySymbol, \
                                      PackageSymbol

   utilities = Document(Path("utilities.vhdl"))
   utilities.AddDesignUnit(Package("Utilities", declaredItems=[Component("Counter")]))
   utilities.AddDesignUnit(PackageBody(PackageSymbol(SimpleName("Utilities"))))

   counter = Document(Path("counter.vhdl"))
   counter.AddDesignUnit(Entity("Counter", [
     UseClause([AllPackageMembersReferenceSymbol(AllName(SelectedName("Utilities", SimpleName("work"))))])
   ]))
   counter.AddDesignUnit(Architecture("rtl", EntitySymbol(SimpleName("Counter"))))

   toplevel = Document(Path("toplevel.vhdl"))
   toplevel.AddDesignUnit(Entity("Toplevel", [
     UseClause([AllPackageMembersReferenceSymbol(AllName(SelectedName("Utilities", SimpleName("work"))))])
   ]))
   toplevel.AddDesignUnit(Architecture("rtl", EntitySymbol(SimpleName("Toplevel")), statements=[
     ComponentInstantiation("inst", ComponentInstantiationSymbol(SimpleName("Counter")))
   ]))

   design =  Design("example")
   design.LoadStdLibrary()
   library = design.GetLibrary("lib")
   design.AddDocument(utilities, library)
   design.AddDocument(counter, library)
   design.AddDocument(toplevel, library)

   design.Analyze()


.. toctree::
   :hidden:

   DependencyGraph
   HierarchyGraph
   CompileOrderGraph
