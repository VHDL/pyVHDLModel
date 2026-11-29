.. _analyze:

Analyze
#######

1. Dependency analysis

:meth:`Design.Analyze <pyVHDLModel.Design.Analyze>` can be called again, e.g. after documents or design units were added
to or removed from the design: it resets the previous analysis first (:meth:`~pyVHDLModel.Design.ResetAnalysis`). The
reset replaces the graphs and clears everything the analysis derived from the design units, while libraries, documents,
design units and their declarations are kept.

Dependency Analysis
*******************

1. Create Dependency Graph
==========================

Create unconnected vertices in the design's dependency graph for every VHDL library object and every design unit.

The vertex's ``ID`` field is set to a unique identifying string. |br|
The following patterns are used:

Libraries
   The normalized library name: ``library``.
Contexts
   The normalized library and context name: ``library.context``.
Entities
   The normalized library and entity name: ``library.entity``.
Architectures
   The normalized library, entity and architecture name in parenthesis: ``library.entity(architecture)``.
Packages
   The normalized library and package name: ``library.package``.
Package Bodies
   The normalized library and package name: ``library.package(body)``.

The vertex's ``Value`` field references to the library or design unit object respectively.

Each vertex has two attributes:

``"kind"``
   A kind attribute is set to an enumeration value of :py:class:`~pyVHDLModel.DependencyGraphVertexKind` representing
   vertex kind (type).
``"predefined"``
   A predefined attribute is set to ``True``, if the library or design unit is a VHDL predefined language entity from
   e.g. from ``std`` or ``ieee``.

Lastly, every vertex is assigned to a :py:attr:``~pyVHDLModel.DesignUnit.DesignUnit._dependencyVertex`` field. Thus,
there is a double reference from graph's vertex via ``Value`` to the DOM object as well as in reverse via
``_dependencyVertex`` to the representing vertex.

.. code-block:: vhdl

   predefinedLibraries = ("std", "ieee")

   for libraryIdentifier, library in self._libraries.items():
     dependencyVertex = Vertex(vertexID=f"{libraryIdentifier}", value=library, graph=self._dependencyGraph)
     dependencyVertex["kind"] = DependencyGraphVertexKind.Library
     dependencyVertex["predefined"] = libraryIdentifier in predefinedLibraries
     library._dependencyVertex = dependencyVertex

     for contextIdentifier, context in library._contexts.items():
       dependencyVertex = Vertex(vertexID=f"{libraryIdentifier}.{contextIdentifier}", value=context, graph=self._dependencyGraph)
       dependencyVertex["kind"] = DependencyGraphVertexKind.Context
       dependencyVertex["predefined"] = context._library._normalizedIdentifier in predefinedLibraries
       context._dependencyVertex = dependencyVertex


2. Create Compile Order Graph
=============================

3. Index Packages
=================

4. Index Entities
=================

5. Index Architectures
======================

6. Link Contexts
================

7. Link Architectures
=====================

8. Link Package Bodies
======================

9. Link Library References
==========================

10. Link Package References
===========================

11. Link Context References
===========================

12. Link Components
===================

13. Link Instantiations
=======================

14. Create Hierarchy Graph
==========================

15. Compute Compile Order
=========================


Object Analysis
***************

:meth:`Design.AnalyzeObjects <pyVHDLModel.Design.AnalyzeObjects>` runs after the dependency analysis, which linked the
use clauses and computed the compile order.

1. Resolve Type Marks
=====================

:meth:`Design.ResolveTypeMarks <pyVHDLModel.Design.ResolveTypeMarks>` iterates the design units in compile order and
their declarative regions. Each declaration resolves its type marks
(:meth:`ModelEntity.ResolveReferences <pyVHDLModel.Base.ModelEntity.ResolveReferences>`) by the region declaring it
(:meth:`DeclarativeRegionMixin.ResolveTypeMark <pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveTypeMark>`). A
resolved type mark references its type or subtype (:attr:`Symbol.Reference <pyVHDLModel.Symbol.Symbol.Reference>`).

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

   assert len(collector.Warnings) == 0
   assert typeMark.Reference is typeAT
   assert typeMark3.Reference is typeAT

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
         # elementF.Subtype.Reference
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

A part, which can't be resolved, is reported where it fails as an
:exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning` and the type mark stays unresolved, e.g. ``Prefix 'rec' of type
mark 'rec.g'subtype' has no record element 'g'.``

.. _analyze/genericmap:

Generic Maps
------------

A package instantiation is equivalent to a generic-mapped package: the declarations of the uninstantiated package, whose
names mean what they mean in the uninstantiated package, except that a generic denotes its actual (IEEE Std 1076-2008,
4.9 and 6.5.6.2). The model doesn't copy the declarations: a package instantiation provides the declarations of the
uninstantiated package (:meth:`PackageInstantiation.IterateDeclarations
<pyVHDLModel.Instantiation.PackageInstantiation.IterateDeclarations>`) and keeps the actual of each generic
(:attr:`PackageInstantiation.Actuals <pyVHDLModel.Instantiation.PackageInstantiation.Actuals>`).

When :meth:`~pyVHDLModel.Design.ResolveTypeMarks` reaches a package instantiation, the instantiation associates the
generics with the generic associations of its generic map aspect (:meth:`PackageInstantiation.ResolveReferences
<pyVHDLModel.Instantiation.PackageInstantiation.ResolveReferences>`, 6.5.7.2): a generic constant keeps the associated
expression or its default expression, a generic type the type its subtype indication denotes, and a generic package the
package instantiation its name denotes. A type mark of a declaration of the uninstantiated package references the
generic type; the package instantiation substitutes it by the actual (:meth:`PackageInstantiation.MapToInstance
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
   from pyVHDLModel.Subprogram    import Function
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
       (functionF := Function(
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
   assert len(collector.Warnings) == 0
   assert instantiation.Actuals == {"t": integer, "n": default}
   assert actualT.Reference is integer
   assert returnType.Reference is genericT
   assert instantiation.MapToInstance(returnType.Reference) is integer
   assert instantiation.MapToInstance(genericN) is default
   assert instantiation.MapToInstance(functionF) is functionF
   assert instantiation.MapToInstance(genericPackage) is instantiation

A generic of the uninstantiated package of a generic package denotes, what it denotes in the actual package
instantiation: ``float_generic_pkg`` declares the generic package ``fixed_pkg``, an instance of ``fixed_generic_pkg``;
``ieee.float_pkg`` associates it with ``ieee.fixed_pkg``. In ``float_pkg``, the generic ``fixed_round_style`` of
``fixed_generic_pkg`` denotes ``IEEE.fixed_float_types.fixed_round``, its actual in ``fixed_pkg``.

A generic map aspect, which doesn't fit the generics, is reported as :exc:`~pyVHDLModel.Exception.GenericMapWarning`,
e.g. ``Generic 'T' of package instantiation 'p' has no actual.``; the generic has no actual then.
