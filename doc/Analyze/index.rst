.. _ANALYZE:

Analyze
#######

1. Dependency analysis

:meth:`Design.Analyze <pyVHDLModel.Design.Analyze>` can be called again, e.g. after documents or design units were added
to or removed from the design: it resets the previous analysis first (:meth:`~pyVHDLModel.Design.ResetAnalysis`). The
reset replaces the graphs and clears everything the analysis derived from the design units, while libraries, documents,
design units and their declarations are kept.

.. _ANALYZE/DependencyAnalysis:

Dependency Analysis
*******************

.. _ANALYZE/DependencyAnalysis/CreateDependencyGraph:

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


.. _ANALYZE/DependencyAnalysis/CreateCompileOrderGraph:

2. Create Compile Order Graph
=============================

.. _ANALYZE/DependencyAnalysis/IndexPackages:

3. Index Packages
=================

.. _ANALYZE/DependencyAnalysis/IndexEntities:

4. Index Entities
=================

.. _ANALYZE/DependencyAnalysis/IndexArchitectures:

5. Index Architectures
======================

.. _ANALYZE/DependencyAnalysis/LinkContexts:

6. Link Contexts
================

.. _ANALYZE/DependencyAnalysis/LinkArchitectures:

7. Link Architectures
=====================

.. _ANALYZE/DependencyAnalysis/LinkPackageBodies:

8. Link Package Bodies
======================

.. _ANALYZE/DependencyAnalysis/LinkLibraryReferences:

9. Link Library References
==========================

.. _ANALYZE/DependencyAnalysis/LinkPackageReferences:

10. Link Package References
===========================

.. _ANALYZE/DependencyAnalysis/LinkContextReferences:

11. Link Context References
===========================

.. _ANALYZE/DependencyAnalysis/LinkComponents:

12. Link Components
===================

.. _ANALYZE/DependencyAnalysis/LinkInstantiations:

13. Link Instantiations
=======================

.. _ANALYZE/DependencyAnalysis/CreateHierarchyGraph:

14. Create Hierarchy Graph
==========================

.. _ANALYZE/DependencyAnalysis/ComputeCompileOrder:

15. Compute Compile Order
=========================


.. _ANALYZE/ObjectAnalysis:

Object Analysis
***************

:meth:`Design.AnalyzeObjects <pyVHDLModel.Design.AnalyzeObjects>` runs after the dependency analysis, which linked the
use clauses and computed the compile order.

.. _ANALYZE/ObjectAnalysis/ResolveTypeMarks:

1. Resolve Type Marks
=====================

:meth:`Design.ResolveTypeMarks <pyVHDLModel.Design.ResolveTypeMarks>` iterates the design units in compile order and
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
:exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning` and the type mark stays unresolved, e.g. ``Prefix 'rec' of type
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

A mode view name, which doesn't denote a mode view or an alias of one, is an
:exc:`~pyVHDLModel.Exception.UnresolvedModeViewWarning`, e.g. ``Mode view 'R' doesn't denote a mode view (found:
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

A generic map aspect, which doesn't fit the generics, is reported as :exc:`~pyVHDLModel.Exception.GenericMapWarning`,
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
  (:exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`).

A type mark naming the copy of a generic type denotes the actual
(:meth:`DeclarativeRegionMixin.ResolveTypeMark <pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveTypeMark>`):
``signal s : T;`` after ``use work.p.all;`` has the subtype ``integer``. So GHDL and nvc accept ``s <= i;`` with a
signal ``i`` of type ``integer``, and reject ``s <= 1.5;``. A generic type without actual denotes its copy. The copy of
a generic constant denotes its actual (:meth:`~pyVHDLModel.Instantiation.PackageInstantiation.MapToInstance`), when an
expression naming it is resolved.

A shared declaration is one declaration in all instances of a package: two use clauses importing ``bits`` from two
instances import the same declaration, which is no conflict in the model, while VHDL declares one type per instance.


.. _ANALYZE/LoopControlStatements:

Loop Control Statements
***********************

:meth:`Design.AnalyzeStatements <pyVHDLModel.Design.AnalyzeStatements>` runs last; its first step
:meth:`Design.LinkLoopControlStatements <pyVHDLModel.Design.LinkLoopControlStatements>` links each next
and exit statement of a process or subprogram to the loop statement it controls (IEEE Std 1076-2008, 10.11 and 10.12;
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
  :exc:`~pyVHDLModel.Exception.LoopControlWarning`.
* A statement without loop label controls the innermost enclosing loop statement. Outside of every loop statement, it's
  reported as :exc:`~pyVHDLModel.Exception.LoopControlWarning`.
* The search ends at the process or subprogram containing the statement: a procedure declared in a process can't leave
  a loop of the process.
