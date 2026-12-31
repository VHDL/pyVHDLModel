.. _NEWS:

News
####

See :gh:`pyVHDLModel Release Pages <VHDL/pyVHDLModel/releases>` for detail release notes on every release.


.. _NEWS/2026:

2026
****


.. _NEWS/v0.49.0:

Version 0.49.0
==============

.. topic:: :gh:`v0.49.0 - unreleased <VHDL/pyVHDLModel/releases/v0.49.0>`

   .. rubric:: New Features

   * Attribute index: :class:`~pyVHDLModel.Analysis.Attributes.AttributeIndex` (new) collects the attribute
     specifications and attribute declarations of a design, a library or a document. It finds the value of an attribute
     of a named entity (explicit, ``others``, ``all``) and all attribute specifications matching a query
     (:ref:`ANALYZE/Attributes`). The new package :mod:`pyVHDLModel.Analysis` contains analyses, which are called on
     demand.
   * Execution paths: :class:`~pyVHDLModel.Analysis.Paths.ExecutionPaths` (new) executes a process symbolically. Each
     path has the conditions selecting it, and the last assignment to each target (:ref:`ANALYZE/Paths`).
   * State machines: :class:`~pyVHDLModel.Analysis.StateMachines.VHDLStateMachineExtractor` (new) extracts state
     machines from processes as :mod:`pyTooling.StateMachine` objects: states, transitions with their conditions, Moore
     and Mealy actions, the clock and the reset. Attributes like ``fsm_encoding`` mark state registers
     (:ref:`ANALYZE/StateMachines`).

   .. rubric:: Documentation

   * The documentation is built with pyTooling.Sphinx 1.4 and its common style.


.. _NEWS/v0.48.0:

Version 0.48.0
==============

.. topic:: :gh:`v0.48.0 - 27.12.2026 <VHDL/pyVHDLModel/releases/v0.48.0>`

   .. rubric:: New Features

   * Mode views (VHDL-2019, IEEE Std 1076-2019, 6.5.2 and 16.2.8): a record mode view indication ``view V [of T]``
     and an array mode view indication ``view (V) of T`` are classes of their own:
     :class:`~pyVHDLModel.Interface.PortRecordViewSignalInterfaceItem`,
     :class:`~pyVHDLModel.Interface.PortArrayViewSignalInterfaceItem`,
     :class:`~pyVHDLModel.Interface.ParameterRecordViewSignalInterfaceItem` and
     :class:`~pyVHDLModel.Interface.ParameterArrayViewSignalInterfaceItem` (new) with their single declarations, an
     element record mode view indication ``b : view V;`` and an element array mode view indication ``b : view (V);``
     are :class:`~pyVHDLModel.Interface.RecordModeViewElement` and :class:`~pyVHDLModel.Interface.ArrayModeViewElement`
     (new). A port or a signal parameter takes the subtype indication after ``of`` (``subtypeIndication``) after
     ``modeViewIndication``; it is the object's :attr:`~pyVHDLModel.Object.Obj.Subtype` (``None`` without ``of``), so
     ``p'subtype`` of such a port denotes it. Without ``of``, ``p'subtype`` denotes the subtype of the mode view, and so
     do :attr:`~pyVHDLModel.Object.Obj.EffectiveSubtype` (new) and the type mark in a
     :attr:`~pyVHDLModel.Subprogram.Subprogram.Signature` of a subprogram with such a parameter. The mode view name is a
     field of its own (:class:`~pyVHDLModel.Interface.ModeViewIndicationMixin`, new). The walks enclose the mode view
     name of an array mode view indication by :meth:`~pyVHDLModel.Visitor.Visitor.VisitLeftParenthesis` and
     :meth:`~pyVHDLModel.Visitor.Visitor.VisitRightParenthesis` and emit :meth:`~pyVHDLModel.Visitor.Visitor.VisitOf`
     before the subtype indication, the VHDL writer writes both. The analysis resolves the mode view names of ports,
     parameters and composite elements (:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveModeView`, new):
     ``V'converse`` denotes a new converse of the mode view (:class:`~pyVHDLModel.Interface.ConverseModeView`,
     :meth:`ModeViewMixin.Converse <pyVHDLModel.Interface.ModeViewMixin.Converse>`, new), whose elements have the
     converse modes; aliases are followed, so a mode view name references the effective mode view; the name of
     ``alias A is V'converse;`` is resolved to the converse. Mode view declarations and converses share the interface
     of :class:`~pyVHDLModel.Interface.ModeViewMixin` (new): elements, subtype, the mode view declaration behind the
     mode view, the depth below it, and equality by the mode view declaration and the direction
     (``V'converse'converse == V``).
     New :attr:`Mode.Converse <pyVHDLModel.Base.Mode.Converse>` and
     :exc:`~pyVHDLModel.Warning.UnresolvedModeViewWarning`.
   * :attr:`Symbol.PossibleReferences <pyVHDLModel.Symbol.Symbol.PossibleReferences>` (new): the kinds of language
     entities a symbol's name may reference.
   * :attr:`Document.DependencyVertex <pyVHDLModel.Document.DependencyVertex>` (new): the document's vertex in the
     dependency graph.

   .. rubric:: Breaking Changes

   * ``PortViewSignalInterfaceItem``, ``ParameterViewSignalInterfaceItem``, ``CompositeModeViewElement``,
     ``SinglePortViewSignalDeclaration`` and ``SingleParameterViewSignalDeclaration`` are abstract: construct the record
     or array class. Their visitor events (e.g. ``VisitPortViewSignalInterfaceItem``) are replaced by the events of the
     new classes (e.g. ``VisitPortRecordViewSignalInterfaceItem``). ``Subtype`` of a port or a signal parameter with a
     mode view is the subtype indication after ``of``, no longer the mode view name: use ``ModeViewIndication``.
   * :meth:`~pyVHDLModel.Design.IterateDocumentsInCompileOrder` raises
     :exc:`~pyVHDLModel.Exception.CompileOrderCycleError` (new) for documents depending on each other, before it yields
     a document, no longer :exc:`pyTooling.Graph.CycleError`. :meth:`~pyVHDLModel.Design.Analyze` reports such a cycle
     as a critical warning: collect it with a :class:`~pyTooling.Warning.WarningCollector`, otherwise
     :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised. So is a design unit referencing a primary unit
     declared after it in the same document.
   * The warnings moved from :mod:`pyVHDLModel.Exception` to the new module :mod:`pyVHDLModel.Warning`, e.g.
     :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`: import them from there. The errors stay in
     :mod:`pyVHDLModel.Exception`.

   .. rubric:: Changes

   * pyTooling 10.10 is required.
   * :class:`~pyVHDLModel.Interface.SimpleModeViewElement` raises :exc:`ValueError` for ``Mode.Default`` and
     ``Mode.Linkage`` (IEEE Std 1076-2019, 6.5.2), :exc:`TypeError` for another type than
     :class:`~pyVHDLModel.Base.Mode`; the VHDL writer no longer checks the mode.
   * An array mode view indication requires the subtype indication after ``of``: ``None`` raises :exc:`ValueError`.

   .. rubric:: Bug Fixes

   * A mode view declaration is indexed in the namespace of its declarative region, so a name can denote it, e.g.
     imported by ``use work.p.all;``.
   * Documents depending on each other in a cycle made :meth:`Design.Analyze <pyVHDLModel.Design.Analyze>` raise
     :exc:`pyTooling.Graph.CycleError`, although their design units had an order: the object analysis visited the design
     units document by document in compile order. :meth:`~pyVHDLModel.Design.ComputeCompileOrder` reports each cycle of
     documents as :exc:`~pyVHDLModel.Warning.CompileOrderCycleWarning` (new, critical) and each cycle of design units
     as :exc:`~pyVHDLModel.Warning.DesignUnitCycleWarning` (new, critical); the object analysis visits the design
     units in their own order of analysis, also within a document. Design units depending on each other no longer raise
     ``CycleError`` while linking context references. A design unit referencing primary units declared after it in the
     same document is reported as :exc:`~pyVHDLModel.Warning.DesignUnitOrderWarning` (new, critical): tools analyzing
     the document in textual order fail (:ref:`STRUCT/CompileOrderGraph/DesignUnitOrder`).
   * Components had no vertex in the dependency graph, although :class:`~pyVHDLModel.DependencyGraphVertexKind` has a
     member ``Component``: a component instantiation's edge pointed to the component's entity, a blackbox's
     instantiation had none. :meth:`~pyVHDLModel.Design.LinkComponents` adds a vertex per component declaration
     (:attr:`Component.DependencyVertex <pyVHDLModel.DesignUnit.Component.DependencyVertex>`, new), an edge to its
     declaring design unit (:attr:`DependencyGraphEdgeKind.DeclaringPackage
     <pyVHDLModel.DependencyGraphEdgeKind.DeclaringPackage>`, :attr:`DependencyGraphEdgeKind.DeclaringArchitecture
     <pyVHDLModel.DependencyGraphEdgeKind.DeclaringArchitecture>`, new) and an edge to the entity it's bound to
     (:attr:`DependencyGraphEdgeKind.EntityBinding <pyVHDLModel.DependencyGraphEdgeKind.EntityBinding>`, new); a
     component instantiation's edge points to the component. The hierarchy graph leads through the component to the
     entity as before. The compile order no longer orders a document instantiating a component after the entity's
     document, only after the document declaring the component, as GHDL analyzes them.
   * Predefined operators and subprograms of a type declared in a generic package weren't found by an expanded name of a
     package instantiation, e.g. ``work.p."="`` or ``work.p.to_string``. An implicit operation hidden by an explicit
     declaration isn't imported by a use clause of the instantiation anymore, if its type depends on a generic.
   * The VHDL writer raised :exc:`NotImplementedError` for a generic package
     (:class:`~pyVHDLModel.Interface.GenericPackageInterfaceItem`): it writes the package's reference and its generic
     map aspect. New visitor events:
     :meth:`~pyVHDLModel.Visitor.Visitor.VisitGenericPackageInterfaceItem`,
     :meth:`~pyVHDLModel.Visitor.Visitor.VisitInterfacePackageGenericMap` and
     :meth:`~pyVHDLModel.Visitor.Visitor.DepartGenericPackageInterfaceItem`.
   * A method constructed with its protected type became the parent of the protected type. A protected type now sets
     itself as :attr:`MethodMixin.ProtectedType <pyVHDLModel.Subprogram.MethodMixin.ProtectedType>` of the methods it
     declares; the property was ``None`` for these methods.
   * The type hints of :attr:`DesignUnit.ReferencedPackages <pyVHDLModel.DesignUnit.DesignUnit.ReferencedPackages>` and
     :attr:`DesignUnit.ReferencedContexts <pyVHDLModel.DesignUnit.DesignUnit.ReferencedContexts>` missed the outer
     dictionary, indexed by the library; :attr:`Design.TopLevel <pyVHDLModel.Design.TopLevel>` is always an entity.

   .. rubric:: Documentation

   * The documentation labels are hierarchical: an uppercase root per page group (``VHDLMODEL``, ``ANALYZE``,
     ``STRUCT``, ``WRITER``), then the page title and every heading down to the section, e.g.
     ``VHDLMODEL/InterfaceItems/PortInterfaceItems/PortSignalInterfaceItem`` (was ``vhdlmodel-portsignal``).
     Intersphinx references and links to the section anchors need the new names. The code license on the start page
     links to this project's license page, not to pyTooling's (``CODELICENSE``).
   * :ref:`ANALYZE` lists the steps of :meth:`~pyVHDLModel.Design.Analyze` in the order of the code and documents each
     step of the dependency analysis: what it links, which graph vertices and edges it adds, what it reports. The
     dependency analysis has 18 steps (was 15, in another order), the object analysis 4 (was 1).
   * The pages of the dependency, hierarchy and compile order graph (:ref:`STRUCT/DependencyGraph`,
     :ref:`STRUCT/HierarchyGraph`, :ref:`STRUCT/CompileOrderGraph`) describe their vertices, edges and key-value
     pairs, the analysis steps filling them and how to read them, shown on an example design. The overview
     (:ref:`STRUCT/Graphs`) refers to :class:`~pyVHDLModel.DependencyGraphVertexKind` and
     :class:`~pyVHDLModel.DependencyGraphEdgeKind` for the kinds; the hierarchy graph reverses the implementation
     edges, not the instantiation edges.
   * Stale statements corrected: the VHDL writer writes the file open information and the loop label of next and exit
     statements, the type profile of subprogram signatures, the design units of a library, deferred constants. The
     design units, subtype declarations, interface items, shared variables, files and subprogram instantiations are
     described; new section :ref:`VHDLMODEL/DesignUnits/PrimaryUnits/PackageInstantiation`.
   * :ref:`GETTINGSTARTED` describes the installation of pyGHDL from PyPI; the new page :ref:`GETTINGSTARTED/pyGHDL`
     describes the alternatives on Windows, Linux and macOS from GHDL's current releases. :ref:`INSTALL` describes how
     to run the unit tests and type checks and how to build the documentation; the section on ``setup.py`` is removed.
     The landing page lists the :ref:`features <FEATURES>` and the :ref:`known issues <KNOWNISSUES>`. The *ChangeLog*
     page is removed, its entry is part of this page.
   * :ref:`GETTINGSTARTED` lists pyVHDLModelTreesitter as a parser and describes which versions of pyVHDLModel it
     supports (:ref:`GETTINGSTARTED/pyVHDLModelTreesitterAsParser`).


.. _NEWS/v0.47.0:

Version 0.47.0
==============

.. topic:: :gh:`v0.47.0 - 22.12.2026 <VHDL/pyVHDLModel/releases/v0.47.0>`

   .. rubric:: New Features

   * A direct entity instantiation without library prefix (``inst: entity counter;``) references the entity directly
     visible at the instantiation, e.g. made visible by ``use work.all;`` or ``use lib.counter;`` (IEEE Std 1076-2008,
     12.4). A name, which isn't visible or doesn't denote an entity, is an
     :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`. Breaking change: ``UnprefixedEntityInstantiationError`` is
     removed.
   * The analysis links each next and exit statement to the loop statement it controls (IEEE Std 1076-2008, 10.11 and
     10.12; :meth:`~pyVHDLModel.Design.LinkLoopControlStatements`, new, the first step of the new last step
     :meth:`~pyVHDLModel.Design.AnalyzeStatements` of :meth:`~pyVHDLModel.Design.Analyze`):
     :data:`LoopControlStatement.Loop <pyVHDLModel.Sequential.LoopControlStatement.Loop>` (new) references the enclosing
     loop statement denoted by the loop label, which the loop symbol references too, or the innermost enclosing loop
     statement. A loop label, which doesn't denote an enclosing loop statement, and a statement without loop label
     outside of every loop statement are a :exc:`~pyVHDLModel.Warning.LoopControlWarning` (new).
   * Postponed concurrent statements (IEEE Std 1076-2008, 11.3 to 11.6): a process, a concurrent procedure call, a
     concurrent assertion and a concurrent signal assignment take ``isPostponed``
     (:data:`PostponableMixin.IsPostponed <pyVHDLModel.Concurrent.PostponableMixin.IsPostponed>`). A block statement
     takes a guard condition (``guardCondition``,
     :data:`~pyVHDLModel.Concurrent.ConcurrentBlockStatement.GuardCondition`), walked between the new visitor events
     :meth:`~pyVHDLModel.Visitor.Visitor.VisitGuardCondition` and
     :meth:`~pyVHDLModel.Visitor.Visitor.DepartGuardCondition`. The VHDL writer writes both. Breaking change: both
     parameters precede ``label`` (assertion) resp. ``documentation``; pass ``label``, ``documentation`` and ``parent``
     by keyword.
   * Signal assignment options (IEEE Std 1076-2008, 10.5.2.1 and 11.6), written by the VHDL writer: a concurrent signal
     assignment may be guarded (``isGuarded`` after ``isPostponed``;
     :data:`~pyVHDLModel.Concurrent.ConcurrentSignalAssignment.IsGuarded`), a force or release assignment names a force
     mode (``forceMode`` before ``label``, new enumeration :class:`~pyVHDLModel.Base.ForceMode`, ``None`` for none; new
     :class:`~pyVHDLModel.Sequential.ForceModeMixin`). Breaking change: pass ``label``, ``documentation`` and ``parent``
     by keyword.
   * Interface subprogram defaults (IEEE Std 1076-2008, 6.5.4): a generic procedure or function takes ``default``
     after ``parameterItems``: a :class:`~pyVHDLModel.Symbol.SubprogramReferenceSymbol` (``is subprogram_name``), a
     :class:`~pyVHDLModel.Symbol.SubprogramBoxSymbol` (new, ``is <>``) or ``None`` for none;
     :class:`~pyVHDLModel.Interface.GenericSubprogramInterfaceItemMixin` exposes it as
     :data:`~pyVHDLModel.Interface.GenericSubprogramInterfaceItemMixin.Default`. A copy copies it; the walk encloses the
     default by the new visitor event :meth:`~pyVHDLModel.Visitor.Visitor.VisitInterfaceSubprogramDefault`, a box is
     walked between the new events :meth:`~pyVHDLModel.Visitor.Visitor.VisitSubprogramBoxSymbol` and
     :meth:`~pyVHDLModel.Visitor.Visitor.DepartSubprogramBoxSymbol`, and the VHDL writer writes it. Breaking change:
     ``documentation``, ``parameterGroups`` and ``parent`` follow ``default``.
   * Sequential statements have a ``Copy()``, as have their parts: branches, case alternatives, choices, waveform
     elements and the alternatives of conditional and selected assignments (:mod:`~pyVHDLModel.Common`).
   * Subprogram declarations and subprogram bodies are separate classes (IEEE Std 1076-2008, 4.2 and 4.3):
     :class:`~pyVHDLModel.Subprogram.Procedure`, :class:`~pyVHDLModel.Subprogram.Function` and
     :class:`~pyVHDLModel.Subprogram.Operator` are abstract; a declaration
     (:class:`~pyVHDLModel.Subprogram.SubprogramDeclarationMixin`, e.g.
     :class:`~pyVHDLModel.Subprogram.ProcedureDeclaration`, :class:`~pyVHDLModel.Subprogram.OperatorDeclaration`) or a
     body (:class:`~pyVHDLModel.Subprogram.SubprogramBodyMixin`, e.g. :class:`~pyVHDLModel.Subprogram.FunctionBody`)
     derives from them, new; only a body has declared items and statements. The methods of a protected type and the
     predefined subprograms are declarations. A package declaration and a protected type declaration accept no
     subprogram body. The VHDL writer writes a subprogram by its class; before, it wrote every subprogram without
     declared items and statements outside of a package and a protected type declaration as an empty body. The walk
     reports ``Visit``/``Depart`` events per class kind, e.g.
     :meth:`~pyVHDLModel.Visitor.Visitor.VisitProcedureDeclaration` and
     :meth:`~pyVHDLModel.Visitor.Visitor.VisitFunctionBody`. Breaking change: construct a declaration or a body instead
     of ``Procedure``, ``Function``, ``Operator``; a declaration, a subprogram instantiation and an interface subprogram
     take no ``declaredItems`` and ``statements``: pass ``documentation``, ``parent`` and the groups by keyword. The
     events ``VisitProcedure``, ``VisitFunction`` and their ``Depart`` events are removed.
   * Operator bodies and method bodies (IEEE Std 1076-2008, 4.3): :class:`~pyVHDLModel.Subprogram.OperatorBody`, the
     body of a function whose designator is an operator symbol, and :class:`~pyVHDLModel.Subprogram.ProcedureMethodBody`
     and :class:`~pyVHDLModel.Subprogram.FunctionMethodBody`, the bodies of the methods in a protected type body (new).
     An operator body reports the events of a function body.
   * A package instantiation instantiates the package body of its uninstantiated package (IEEE Std 1076-2008, 4.9): it
     copies the declared items of the package body depending on a generic, a subprogram body with its declared items and
     statements, and the declarations of the package these complete, e.g. a subprogram declaration whose body names a
     generic (:meth:`~pyVHDLModel.Instantiation.PackageInstantiation.Instantiate`). Its package body is the package
     body of the uninstantiated package, on which it depends in the dependency graph.
   * Every kind of declared item has a ``Copy()`` and :class:`~pyVHDLModel.Base.CopyMixin`: protected types and their
     bodies, physical types (and their units), enumerated types, incomplete types, :class:`~pyVHDLModel.Type.FullType`,
     attribute declarations and specifications, components, mode views, use clauses, local packages, their
     package bodies and package instantiations, PSL declarations. A package instantiation copies them, if they depend on
     a generic, instead of sharing them and reporting a :exc:`~pyVHDLModel.Warning.NotImplementedWarning`; a copied
     component is a component of the package instantiation.

   .. rubric:: Changes

   * Breaking change: :class:`~pyVHDLModel.Base.NamedEntityMixin` has the read-only properties
     :data:`~pyVHDLModel.Base.NamedEntityMixin.Identifiers` and
     :data:`~pyVHDLModel.Base.NamedEntityMixin.NormalizedIdentifiers` (a tuple of one identifier), like
     :class:`~pyVHDLModel.Base.MultipleNamedEntityMixin`. The functions ``identifiersOf`` and
     ``normalizedIdentifiersOf`` of :mod:`pyVHDLModel.Base` are removed: use ``item.Identifiers`` and
     ``item.NormalizedIdentifiers``.
   * The compile order (:meth:`~pyVHDLModel.Design.ComputeCompileOrder`) skips the dependencies on a library built by
     pyVHDLModel (:data:`Library.IsPredefined <pyVHDLModel.Library.IsPredefined>`); it skipped those on a library named
     ``std`` or ``ieee``, the meaning of the unchanged key-value-pair ``predefined`` of the dependency graph's vertices.
     A library ``std`` or ``ieee`` read from source files is ordered in the compile order like any other library.
   * The predefined packages and package bodies declare their constants and files with the shared helper
     ``_DeclareItem`` (moved to :class:`~pyVHDLModel.Predefined.PredefinedPackageMixin`), which enters a declaration
     with several identifiers once per identifier; ``ieee.math_real`` and ``ieee.math_complex`` create their parameters
     with the shared helpers ``_InParameter`` and ``_OutParameter``. The declarations are unchanged.

   * ``str()`` renders an attribute specification (``attribute bits of byte : subtype is 8``), the context items
     (``library std, ieee``, ``use ieee.numeric_std.all``, ``context ieee.ieee_std_context``) and the parts of a
     configuration (:class:`~pyVHDLModel.Configuration.ComponentConfiguration`,
     :class:`~pyVHDLModel.Configuration.BindingIndication`, ...) in VHDL syntax, e.g.
     ``for U1 : comp use entity work.sub(behav)``; they rendered as ``<... object at 0x...>`` before.

   .. rubric:: Bug Fixes

   * Breaking change: the range record of a scalar type (VHDL-2019) was denoted by a name, ``T_range_record``: an
     implicit declaration of the type's region (:data:`Namespace.ImplicitDeclarations
     <pyVHDLModel.Namespace.Namespace.ImplicitDeclarations>`), imported by a use clause. IEEE Std 1076-2019, 5.3.3.2
     declares it unnamed (``<unnamed_range_record>``), and GHDL and nvc don't know the name. A type mark
     ``T_range_record`` is now an :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`, and a user declaration ``type
     T_range_record`` beside ``type T`` denotes the user's type. ``T'range'record`` denotes the range record
     (:data:`ScalarType.RangeRecord <pyVHDLModel.Type.ScalarType.RangeRecord>`); its implicit operations are visible
     with the type as before. ``RecordType.NormalizedDesignator`` is removed: use
     :data:`~pyVHDLModel.Base.NamedEntityMixin.NormalizedIdentifier`.
   * An implicit operation imported by a use clause stayed directly visible beside an explicit homograph imported by
     another one, e.g. an explicit ``"="`` of a type declared in another package than the type; beside a homograph,
     which isn't overloadable, e.g. ``constant minimum``, neither was visible (IEEE Std 1076-2008, 12.4 b)).
   * An enumeration literal or a physical unit sharing its designator with another declaration of its declarative
     region, e.g. ``type T is (a, b); constant a : integer := 1;``, in either order, wasn't reported as
     :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`, unless both are overloadable (IEEE Std 1076-2008,
     12.3). An implicit operation wasn't hidden by an explicit homograph, which isn't overloadable, e.g.
     ``constant minimum``; it's hidden and reported as :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`, as
     GHDL and nvc reject it. Removing a type indexed before its document became VHDL-2019 raised a ``KeyError``.
   * An attribute specification couldn't name ``others`` or ``all`` as entity name list (IEEE Std 1076-2008, 7.2);
     only an empty list of names was possible, and :class:`~pyVHDLModel.Formatting.VHDL.VHDLWriter` wrote it as
     ``attribute keep of  : signal is false;``, which isn't VHDL. New marker classes
     :class:`~pyVHDLModel.Declaration.AllEntityNameList` and :class:`~pyVHDLModel.Declaration.OthersEntityNameList`
     (:data:`~pyVHDLModel.Declaration.EntityNameListUnion`) are accepted by
     :class:`~pyVHDLModel.Declaration.AttributeSpecification` instead of the names, walked by the visitor (new events
     ``VisitAllEntityNameList``, ``VisitOthersEntityNameList``) and written as ``all`` resp. ``others``. The
     constructor checks parameter ``identifiers``. Breaking change:
     :data:`~pyVHDLModel.Declaration.AttributeSpecification.Identifiers` returns the marker instead of a list for
     ``all`` and ``others``.

   .. rubric:: Documentation

   * Every method has a doc-string (interrogate 100 %), e.g. :meth:`~pyVHDLModel.Design.LinkInstantiations` and the
     PSL design unit hooks of :class:`~pyVHDLModel.Document`; the normalized identifiers of exceptions refer to the
     glossary; field lists are aligned; the language model pages use the four heading levels and render the literal
     classes (``condensed-class``).


.. _NEWS/v0.46.0:

Version 0.46.0
==============

.. topic:: :gh:`v0.46.0 - 18.12.2026 <VHDL/pyVHDLModel/releases/v0.46.0>`

   .. rubric:: New Features

   * Array constraints (IEEE Std 1076-2008, 5.3.2.1) are complete: an element constraint follows the index constraint
     or ``open`` (``vec_array_t(0 to 3)(7 downto 0)``, ``matrix_t(open)(3 downto -4)``,
     ``rec_array_t(0 to 1)(data(7 downto 0))``). :class:`~pyVHDLModel.Symbol.ConstrainedArraySubtypeSymbol` and
     :class:`~pyVHDLModel.Symbol.ArrayElementConstraint` take an optional ``elementConstraint`` (an array or a record
     element constraint, :data:`~pyVHDLModel.Symbol.ArrayConstraintMixin.ElementConstraint`); no index ranges stand for
     ``open`` (:data:`~pyVHDLModel.Symbol.ArrayConstraintMixin.IsOpen`). ``Copy()``, ``str()``, the visitor (new event
     ``VisitOpenIndexConstraint``) and the VHDL writer include both.
   * Matching case statements (``case? ... end case?``, IEEE Std 1076-2008, 10.9) and matching selected assignments
     (``with ... select?``, 10.5.4, 10.6.4, 11.6): new :class:`~pyVHDLModel.Common.MatchingMixin` with
     :data:`~pyVHDLModel.Common.MatchingMixin.IsMatching`, set by the parameter ``isMatching`` of
     :class:`~pyVHDLModel.Sequential.CaseStatement` and of the selected signal and variable assignments. The VHDL
     writer writes ``case?``, ``end case?`` and ``select?``. Breaking change: ``isMatching`` follows the required
     parameters, ``label`` (sequential statements), ``documentation`` and ``parent`` follow ``isMatching``.
   * The prefix of a type mark like ``x'subtype`` may denote an element ``m(0)``, a slice ``v(3 downto 0)``, the object
     an access value designates ``ptr.all`` (also implicitly: ``ptr(0)``, ``ptr.f``) or a declaration of an enclosing
     region by an expanded name ``e.x``; with VHDL-2019, ``P'designated_subtype`` denotes the designated subtype of an
     access or a file type (:meth:`Name.Denote <pyVHDLModel.Name.Name.Denote>`).
   * External names (IEEE Std 1076-2008, 8.7) like ``<<signal .tb.dut.s : std_logic>>``: new classes
     :class:`~pyVHDLModel.Name.ExternalConstantName`, :class:`~pyVHDLModel.Name.ExternalSignalName` and
     :class:`~pyVHDLModel.Name.ExternalVariableName` with a subtype indication and an external pathname, a chain of path
     names (:class:`~pyVHDLModel.Name.PathName`) linked by their prefixes: the root of the design hierarchy ``.``
     (:class:`~pyVHDLModel.Name.DesignRootPathName`), a library logical name ``@lib``
     (:class:`~pyVHDLModel.Name.LibraryRootPathName`), a step up ``^.`` (:class:`~pyVHDLModel.Name.RelativeUpPathName`),
     a simple name or label (:class:`~pyVHDLModel.Name.SimplePathName`, also the object simple name) and a generate
     statement label with an index ``gen(3)`` (:class:`~pyVHDLModel.Name.IndexedPathName`); they can be copied, walked
     by a visitor and written by the VHDL writer. The pathname isn't resolved.

   .. rubric:: Changes

   * The target of a signal or variable assignment is a name or an aggregate of names
     (:class:`~pyVHDLModel.Symbol.AggregateSymbol`): annotations and doc-strings of all assignment classes say so, and
     the constructors check the target (``None`` |rarr| :exc:`ValueError`, wrong class |rarr| :exc:`TypeError`). A
     force or release assignment accepts a signal only (IEEE Std 1076-2008, 10.5.2.1).
   * :class:`~pyVHDLModel.Symbol.AggregateSymbol` takes element associations
     (:class:`~pyVHDLModel.Expression.AggregateElement`) instead of targets: positional, or with an index, a discrete
     range or a record element name as choice, e.g. ``(re => x, im => y) := z;`` (IEEE Std 1076-2008, 10.5.2.1,
     10.6.2.1). New property :data:`~pyVHDLModel.Symbol.AggregateSymbol.Elements`;
     :data:`~pyVHDLModel.Symbol.AggregateSymbol.Targets` returns a tuple of their targets.
   * ``str()`` of a resolved :class:`~pyVHDLModel.Symbol.Symbol` renders its name (``s``); before, it rendered the
     referenced declaration (``signal s : bit``), so an expression containing it wasn't VHDL any more after the
     analysis. An unresolved symbol renders ``s?`` as before; ``repr()`` still shows the reference.

   .. rubric:: Changes

   * ``str()`` renders a waveform element (``'1' after 5 ns``) and the alternatives of conditional and selected
     assignments (:class:`~pyVHDLModel.Common.ConditionalWaveform`, :class:`~pyVHDLModel.Common.SelectedExpression`,
     ...) in VHDL syntax: ``'1' when cond``, ``'1' when 0 | 1``, ``'0' when others``; they rendered as
     ``<... object at 0x...>`` before. A character literal renders with apostrophes (``'a'``) like a character
     enumeration literal; it rendered the bare character (``a``) before.

   .. rubric:: Bug Fixes

   * :class:`~pyVHDLModel.Formatting.VHDL.VHDLWriter` wrote an operator symbol without quotation marks, if it was the
     designator of a function, a function instantiation or an alias declaration (``function / (...)``), also after
     ``end``. A context declaration following another design unit wasn't separated by a blank line. An empty
     sensitivity list was written as ``process () is``, which isn't VHDL. It writes ``function "/" (...)`` and the
     blank line now, an empty sensitivity list raises :exc:`~pyVHDLModel.Exception.VHDLWriterError`.
   * The lookup tables of concurrent statements (``_instantiations``, ``_hierarchy``) didn't follow the statement order
     after :meth:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.InsertStatement` at a position or
     :meth:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.MoveStatement`, so
     :meth:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.IterateInstantiations` yielded another order than after
     :meth:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.IndexStatements`. A label declared twice (e.g. by a
     parser) lost its entry, when :meth:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.RemoveStatement` removed the
     statement declared last, and kept referring to it after a move.
   * Removing a port, generic or parameter with several identifiers removed the first identifiers from the namespace,
     before it raised :exc:`~pyVHDLModel.Exception.NotInNamespaceError` for an identifier referring to a duplicate
     declaration; the namespace is checked first now. An :class:`~pyVHDLModel.Expression.IndexedAggregateElement` didn't
     set its index' parent. :class:`~pyVHDLModel.Base.Range` is abstract. A generic procedure or function
     (:class:`~pyVHDLModel.Interface.GenericProcedureInterfaceItem`,
     :class:`~pyVHDLModel.Interface.GenericFunctionInterfaceItem`) took no parameters: like
     :class:`~pyVHDLModel.Subprogram.Procedure` and :class:`~pyVHDLModel.Subprogram.Function`, the constructors take
     ``parameterItems`` (after the identifier, resp. the return type) and ``parameterGroups`` (before ``parent``), a
     copy keeps the parameter groups. Breaking change: ``documentation`` follows ``parameterItems``, ``parent`` is the
     last parameter.
   * A package instantiation declared in a declarative part, e.g. of an architecture, a process or a block statement
     (IEEE Std 1076-2008, 4.9), wasn't linked to its uninstantiated package:
     :meth:`~pyVHDLModel.Library.LinkPackageInstances` linked only package instantiations, which are library units. A
     name looked up through it, like the type mark ``i.T``, raised
     :exc:`~pyVHDLModel.Exception.PackageInstantiationNotLinkedError`. Now the library clauses of the enclosing design
     unit apply, and the enclosing design unit depends on the uninstantiated package; the hierarchy graph has no edge
     for it.
   * A component declared in a generate statement or a block statement wasn't found by
     :meth:`~pyVHDLModel.Design.LinkComponents` and :meth:`~pyVHDLModel.Design.LinkInstantiations`: their declared
     items were indexed only later, while resolving type marks. A component instantiation raised
     :exc:`~pyVHDLModel.Namespace.ExtendedKeyError`, or a :exc:`TypeError`, if an entity of the same name was found
     instead. :meth:`~pyVHDLModel.Library.IndexArchitectures` indexes the declarative regions nested in an architecture
     now.

   .. rubric:: Documentation

   * The documentation is built with pyTooling.Sphinx 1.2: the dependency tables read the license overrides shared by
     every repository (:gh:`pyTooling/PackageOverrides <pyTooling/PackageOverrides>`); they state every package
     :file:`doc/Dependency.PackageOverrides.yaml` named, so the file is removed.

   .. rubric:: Unit Tests

   * Test designs load library ``ieee`` only where a test uses it; a serial run of the unit tests takes a fifth of the
     time.
   * The test of :meth:`~pyVHDLModel.Design.LinkInstantiations` indexes the architectures first and checks the linked
     entities; it linked nothing before. Testcase doc-string summaries fit into 200 characters, and instantiation tests
     with a single testcase cover the obvious variants of their feature.


.. _NEWS/v0.45.0:

Version 0.45.0
==============

.. topic:: :gh:`v0.45.0 - 29.11.2026 <VHDL/pyVHDLModel/releases/v0.45.0>`

   .. rubric:: New Features

   * New class :class:`~pyVHDLModel.Subprogram.Operator`: a function whose designator is an operator symbol.
   * A full type declares its predefined operations (IEEE Std 1076-2008, 5) as
     :class:`~pyVHDLModel.Subprogram.PredefinedOperator` and :class:`~pyVHDLModel.Subprogram.PredefinedFunction`
     objects (:data:`~pyVHDLModel.Type.FullType.ImplicitOperations`): equality for every type except file and protected
     types; ordering, ``MINIMUM``, ``MAXIMUM`` and ``TO_STRING`` for scalar types; the arithmetic operators of integer,
     floating-point and physical types. The analysis indexes them after the type marks are resolved (see *Changes*).
   * Package ``std.standard`` declares what IEEE Std 1076-2008, 16.3 lists, in its order: new are the subtype
     ``delay_length``, the function ``now``, the type ``real_vector`` and the attribute ``foreign``. The types
     ``boolean`` and ``bit`` (:class:`~pyVHDLModel.STD.StandardPkg.Boolean`, :class:`~pyVHDLModel.STD.StandardPkg.Bit`)
     declare the logical operators, ``bit`` also the condition operator ``??`` and the matching relational operators.
   * Package ``std.textio`` declares what IEEE Std 1076-2008, 16.4 lists, in its order: the types ``text`` and
     ``side``, the subtype ``width``, the function ``justify``, the files ``input`` and ``output``, and the procedures
     ``readline``, ``read``, ``sread``, ``oread``, ``hread``, ``writeline``, ``tee``, ``write``, ``owrite`` and
     ``hwrite`` with all their overloads.
   * Package ``std.env`` declares what IEEE Std 1076-2008, 16.5 lists: the procedures ``stop`` and ``finish``, each
     with and without a ``STATUS`` parameter, and the function ``resolution_limit``.
   * A one-dimensional array type declares, depending on its element type, the concatenation operator ``&``, the
     ordering operators and ``MINIMUM``/``MAXIMUM`` (discrete elements), ``MINIMUM``/``MAXIMUM`` of its elements
     (scalar elements), the logical, shift and logical reduction operators (``bit``, ``boolean``), the matching
     operators ``?=``/``?/=`` (``bit``) and ``TO_STRING`` (elements of a character type with only character literals).
     The new :class:`~pyVHDLModel.Type.MatchingOperatorsMixin` marks the element types with matching operators.
   * Package ``ieee.math_real`` declares what IEEE Std 1076-2008, 16.8.2 lists: the constant ``copyrightnotice``, the
     mathematical constants (``math_e``, ``math_pi``, ...), the functions and operators ``"mod"`` and ``"**"`` on
     ``real``, and the procedure ``uniform``.
   * Package ``ieee.math_complex`` (:class:`~pyVHDLModel.IEEE.MathComplexPkg.Math_Complex`) declares what IEEE Std
     1076-2008, 16.8.3 lists, in its order: the record types ``complex`` and ``complex_polar``, the subtypes
     ``positive_real`` and ``principal_value``, the constants ``math_cbase_1``, ``math_cbase_j`` and ``math_czero``, and
     58 operators and functions, e.g. ``"+"`` of two complex numbers or of a complex number and a ``real``.
   * Package ``ieee.numeric_std`` (:class:`~pyVHDLModel.IEEE.NumericStdPkg.Numeric_Std`) declares what the VHDL-2008
     package lists, in its order: the constant ``CopyRightNotice``, the subtypes ``u_unsigned`` and ``u_signed``, 232
     functions (arithmetic, relational, matching, shift, conversion and logical operators and functions) and 18
     procedures (``read``, ``write``, ``oread``, ``hread``, ``owrite``, ``hwrite``). Its declarations have the package
     as parent.
   * Package ``ieee.numeric_bit`` (:class:`~pyVHDLModel.IEEE.NumericBitPkg.Numeric_Bit`) declares what the VHDL-2008
     package lists, in its order: the constant ``CopyRightNotice``, the types ``unsigned`` and ``signed``, 218
     functions (arithmetic, relational, matching, shift, conversion and logical operators and functions) and 18
     procedures (``read``, ``write``, ``oread``, ``hread``, ``owrite``, ``hwrite``). Its declarations have the package
     as parent.
   * Package ``ieee.std_logic_1164`` declares what IEEE Std 1076-2008, 16.7 lists, in its order: the types
     ``std_ulogic`` (:class:`~pyVHDLModel.IEEE.StdLogic1164Pkg.StdULogic`, with the matching relational operators) and
     ``std_ulogic_vector``, the function ``resolved``, the subtypes ``std_logic``, ``std_logic_vector``, ``x01``,
     ``x01z``, ``ux01``, ``ux01z``, the logical and shift operators, the conversion functions, ``"??"``,
     ``rising_edge``, ``falling_edge``, ``is_x``, ``to_ostring``, ``to_hstring`` and the ``read``/``write`` procedures.
   * Package ``ieee.numeric_std_unsigned`` (:class:`~pyVHDLModel.IEEE.NumericStdUnsignedPkg.Numeric_Std_Unsigned`)
     declares what the VHDL-2008 package lists, in its order: the constant ``CopyRightNotice`` and 79 functions
     (arithmetic, relational, matching, shift and conversion operators and functions on ``std_ulogic_vector``). Its
     declarations have the package as parent.
   * Package ``ieee.numeric_bit_unsigned`` (:class:`~pyVHDLModel.IEEE.NumericBitUnsignedPkg.Numeric_Bit_Unsigned`)
     declares what the VHDL-2008 package lists, in its order: the constant ``CopyRightNotice`` and 81 functions
     (arithmetic, relational, matching, shift and conversion operators and functions on ``bit_vector``). Its
     declarations have the package as parent.
   * Package ``ieee.fixed_float_types`` (:class:`~pyVHDLModel.IEEE.FixedFloatTypesPkg.Fixed_Float_Types`) declares the
     enumerated types ``fixed_round_style_type``, ``fixed_overflow_style_type`` and ``round_type``.
   * Package ``ieee.fixed_generic_pkg`` (:class:`~pyVHDLModel.IEEE.FixedGenericPkg.Fixed_Generic_Pkg`) declares the
     generics ``fixed_round_style``, ``fixed_overflow_style``, ``fixed_guard_bits`` and ``no_warning``, the constant
     ``CopyRightNotice``, the types ``unresolved_ufixed`` and ``unresolved_sfixed``, the aliases ``u_ufixed`` and
     ``u_sfixed``, the subtypes ``ufixed`` and ``sfixed``, the arithmetic operators and functions (``divide``,
     ``reciprocal``, ``remainder``, ``modulo``, ``add_carry``, ``scalb``, ``is_negative``), the relational and matching
     operators, ``std_match``, ``maximum``, ``minimum``, the shift operators, ``shift_left``, ``shift_right``, the
     logical operators, the conversion functions, ``resize``, ``saturate``, ``to_01``, ``is_x``, the ``read``/``write``
     procedures, ``to_string`` and ``from_string`` with their octal and hexadecimal variants: 401 declarations in the
     package's order.
   * Package ``ieee.fixed_pkg`` (:class:`~pyVHDLModel.IEEE.FixedPkg.Fixed_Pkg`) instantiates ``ieee.fixed_generic_pkg``
     with the generic map of IEEE Std 1076-2008, 16.10: a use clause ``use ieee.fixed_pkg.all;`` makes ``ufixed``,
     ``to_ufixed``, ... visible. New base class :class:`~pyVHDLModel.Predefined.PredefinedPackageInstantiation` for
     predefined package instantiations.
   * An interface package (:class:`~pyVHDLModel.Interface.GenericPackageInterfaceItem`) holds its uninstantiated
     package (:data:`~pyVHDLModel.Interface.InterfacePackage.PackageReference`) and the form of its generic map aspect
     (:class:`~pyVHDLModel.Interface.InterfacePackageGenericMap`: ``<>``, ``default`` or associations). The analysis
     links the package, and a use clause naming the interface package (``use fixed_pkg.all;``) imports the declarations
     of the generic package.
   * Package ``ieee.float_generic_pkg`` (:class:`~pyVHDLModel.IEEE.FloatGenericPkg.Float_Generic_Pkg`) declares the
     generics (``float_exponent_width`` ... ``no_warning`` and the package generic ``fixed_pkg``), the constant
     ``CopyRightNotice``, the use clause ``use fixed_pkg.all;``, the type ``unresolved_float``, the subtypes ``float``,
     ``float32``, ``float64``, ``float128`` (and their unresolved forms and aliases), the type ``valid_fpstate``, the
     deferred constant ``fphdlsynth_or_real``, ``classfp``, the arithmetic operators and functions, the comparison
     functions and relational operators, ``resize``, the conversion functions, ``to_01``, ``is_x``, ``break_number``,
     ``normalize``, the operators with ``real`` and ``integer`` operands, the logical operators, ``copysign``,
     ``scalb``, ``logb``, ``nextafter``, the special values (``zerofp``, ``nanfp``, ...), the ``read``/``write``
     procedures, ``to_string`` and ``from_string`` with their octal and hexadecimal variants: 247 declarations in the
     package's order.
   * Package ``ieee.float_pkg`` (:class:`~pyVHDLModel.IEEE.FloatPkg.Float_Pkg`) instantiates ``ieee.float_generic_pkg``
     with the generic map of IEEE Std 1076-2008, 16.11, ``fixed_pkg => IEEE.fixed_pkg`` included: a use clause
     ``use ieee.float_pkg.all;`` makes ``float32``, ``to_float``, ... visible.
   * Library ``ieee`` declares the contexts ``ieee_std_context``
     (:class:`~pyVHDLModel.IEEE.IeeeStdContext.Ieee_Std_Context`) and ``ieee_bit_context``
     (:class:`~pyVHDLModel.IEEE.IeeeBitContext.Ieee_Bit_Context`) of IEEE Std 1076-2008, 16.9.
     New base class :class:`~pyVHDLModel.Predefined.PredefinedContext` and
     :meth:`PredefinedLibrary.AddContexts() <pyVHDLModel.Predefined.PredefinedLibrary.AddContexts>`.
   * Synopsys package ``ieee.std_logic_unsigned`` (:class:`~pyVHDLModel.IEEE.StdLogicUnsignedPkg.Std_Logic_Unsigned`,
     loaded with :data:`IEEEFlavor.Synopsys <pyVHDLModel.IEEEFlavor.Synopsys>`) declares its 33 operators and functions
     (arithmetic and relational operators on ``std_logic_vector``, ``shl``, ``shr``, ``conv_integer``). The module
     carries Synopsys' copyright notice, as the package requires for derivative work.
   * Synopsys package ``ieee.std_logic_signed`` (:class:`~pyVHDLModel.IEEE.StdLogicSignedPkg.Std_Logic_Signed`) declares
     its 35 operators and functions (as ``std_logic_unsigned``, and the unary ``"-"`` and ``"abs"``), with Synopsys'
     copyright notice.
   * Synopsys package ``ieee.std_logic_misc`` (:class:`~pyVHDLModel.IEEE.StdLogicMiscPkg.Std_Logic_Misc`) declares the
     types ``strength`` and ``minomax`` and its 29 functions (``strength_map``, ``drive``, ``sense``, the conversions to
     ``bit``/``bit_vector``, the reduction functions ``and_reduce`` ..., ``fun_buf3s`` ...), with Synopsys' copyright
     notice.
   * Synopsys package ``ieee.std_logic_textio`` (:class:`~pyVHDLModel.IEEE.StdLogicTextIOPkg.Std_Logic_TextIO_Synopsys`)
     declares its 21 procedures (``read``, ``write`` of ``std_ulogic``, ``std_ulogic_vector`` and ``std_logic_vector``,
     ``hread``, ``hwrite``, ``oread``, ``owrite``), with Synopsys' copyright notice.
   * Synopsys package ``ieee.std_logic_arith`` (:class:`~pyVHDLModel.IEEE.StdLogicArithPkg.Std_Logic_Arith_Synopsys`)
     declares the types ``unsigned`` and ``signed``, the subtype ``small_int`` and its 134 functions (arithmetic and
     relational operators, ``shl``, ``shr``, the ``conv_*`` conversions, ``ext``, ``sxt``), with Synopsys' copyright
     notice.
   * Mentor Graphics package ``ieee.std_logic_arith``
     (:class:`~pyVHDLModel.IEEE.StdLogicArithPkg.Std_Logic_Arith_MentorGraphics`, loaded with
     :data:`IEEEFlavor.MentorGraphics <pyVHDLModel.IEEEFlavor.MentorGraphics>`) declares its use clause
     ``use ieee.std_logic_1164.all;``, the types ``signed`` and ``unsigned`` and 139 functions (conversions,
     arithmetic, shift and logical operators, the comparison functions ``eq`` ... ``ge``), with Mentor Graphics'
     copyright notice.
   * VITAL package ``ieee.VITAL_Timing`` (:class:`~pyVHDLModel.IEEE.VITALTimingPkg.VITAL_Timing`, loaded with
     :data:`IEEEFlavor.WithVITAL <pyVHDLModel.IEEEFlavor.WithVITAL>`) declares its types (transitions, delays, maps,
     records of timing, period, glitch, path and skew data, table and edge symbols), constants (zero delays, default
     maps, initial values), the attributes ``VITAL_Level0`` and ``VITAL_Level1`` and ``VitalTimingDataInit``.
   * Package ``ieee.VITAL_Timing`` declares its 19 subprograms, in its order: ``VitalExtendToFillDelay`` and
     ``VitalCalcDelay`` of each delay type, the procedures ``VitalPathDelay``, ``VitalPathDelay01``,
     ``VitalPathDelay01Z``, ``VitalWireDelay`` and ``VitalSignalDelay``, and the timing checks ``VitalSetupHoldCheck``,
     ``VitalRecoveryRemovalCheck``, ``VitalPeriodPulseCheck``, ``VitalInPhaseSkewCheck`` and ``VitalOutPhaseSkewCheck``
     with their signal and variable parameters and default values (``TIME'HIGH``, ``""``, ``0 ns``, ``WARNING``).
   * VITAL package ``ieee.VITAL_Primitives`` (:class:`~pyVHDLModel.IEEE.VITALPrimitivesPkg.VITAL_Primitives`) declares
     what the package lists, in its order: the subtypes ``VitalTruthSymbolType`` and ``VitalStateSymbolType``, the
     two-dimensional table types, the deferred constants ``VitalDefDelay01`` and ``VitalDefDelay01Z``, and the 41
     functions and 46 procedures of the gates, buffers, inverters, multiplexers, decoders, truth and state tables
     (``VitalAND2``, ``VitalBUFIF0``, ``VitalMUX4``, ``VitalDECODER8``, ``VitalStateTable``, ...) and ``VitalResolve``.
   * VITAL package ``ieee.VITAL_Memory`` (:class:`~pyVHDLModel.IEEE.VITALMemoryPkg.VITAL_Memory`) declares what the
     package lists, in its order: its types (arc, retain and message format kinds, schedule and timing data, port
     flags, memory words and arrays, memory and violation tables, port and cross port modes), the constants
     ``DefaultNumBitsPerSubword`` and ``VitalDefaultPortFlag`` (a named aggregate), the impure function
     ``VitalDeclareMemory``, ``VitalMemoryTimingDataInit`` and 44 procedures (``VitalMemoryAddPathDelay`` with its 24
     overloads, ``VitalMemorySetupHoldCheck``, ``VitalMemoryTable``, ``VitalMemoryCrossPorts``, ...).
   * New :meth:`Design.LoadVITALPackages() <pyVHDLModel.Design.LoadVITALPackages>`: adds the VITAL packages
     (IEEE Std 1076.4) to the design's library ``ieee`` and its virtual document, after
     :meth:`~pyVHDLModel.Design.LoadIEEELibrary`; the flavor
     :data:`IEEEFlavor.WithVITAL <pyVHDLModel.IEEEFlavor.WithVITAL>` stays as shortcut. ``Ieee.LoadVITALPackages()``
     returns the added packages and package bodies; it raises :exc:`~pyVHDLModel.Exception.IEEEFlavorChangeError`, if
     the library has them already.
   * :class:`~pyVHDLModel.Declaration.Alias` takes a signature (keyword parameter ``signature``, property
     :attr:`~pyVHDLModel.Declaration.Alias.Signature`, a :class:`~pyVHDLModel.Subprogram.SubprogramSignature`), e.g.
     ``alias to_slv is to_stdlogicvector [bit_vector return std_logic_vector];``. The analysis resolves its name to the
     overload of the same parameter and result type profile, also an implicit operation, in a third step
     (:meth:`~pyVHDLModel.Design.ResolveAliasSignatures`, new); the VHDL writer writes the signature.
   * Package ``std.textio`` declares its 15 aliases of procedures (``string_read``, ``bread``, ``binary_read``,
     ``octal_read``, ``hex_read``, ``swrite``, ``string_write``, ``bwrite``, ``binary_write``, ``octal_write``,
     ``hex_write``) with their signatures, at their places in the order of IEEE Std 1076-2008, 16.4, e.g.
     ``alias BREAD is READ [LINE, BIT_VECTOR];``. The analysis resolves each alias to its procedure.
   * Package ``ieee.std_logic_1164`` declares its 26 aliases of functions and procedures with their signatures, at
     their places in the order of IEEE Std 1076-2008, 16.7: the conversions (``to_bit_vector``, ``to_bv``,
     ``to_std_logic_vector``, ``to_slv``, ``to_std_ulogic_vector``, ``to_sulv``), the string conversions
     (``to_bstring``, ``to_binary_string``, ``to_octal_string``, ``to_hex_string``) and the ``read``/``write``
     procedures (``bread``, ``binary_read``, ``octal_read``, ``hex_read``, ``bwrite``, ``binary_write``,
     ``octal_write``, ``hex_write``). The analysis resolves each alias, ``to_bstring`` to the implicit ``to_string`` of
     ``std_ulogic_vector``.
   * Packages ``ieee.numeric_std`` and ``ieee.numeric_bit`` declare their 32 aliases of functions and procedures each,
     with their signatures, at their places in the package's order: the string conversions (``to_bstring``,
     ``to_binary_string``, ``to_octal_string``, ``to_hex_string``) and the ``read``/``write`` procedures (``bread``,
     ``binary_read``, ``octal_read``, ``hex_read``, ``bwrite``, ``binary_write``, ``octal_write``, ``hex_write``) of
     ``unsigned`` and ``signed``. The analysis resolves each alias.
   * Packages ``ieee.numeric_std_unsigned`` and ``ieee.numeric_bit_unsigned`` declare the aliases of their conversion
     functions with their signatures, after the functions: ``to_std_logic_vector``, ``to_slv``,
     ``to_std_ulogic_vector`` and ``to_sulv`` (8), ``to_bit_vector`` and ``to_bv`` (4). The analysis resolves each alias
     to the package's function, e.g. ``to_slv [natural, natural return std_logic_vector]``.
   * Package ``ieee.fixed_generic_pkg`` declares its 64 aliases of subprograms with their signatures, at their places in
     the package's order: of ``to_slv`` and ``to_sulv`` (``to_stdlogicvector``, ``to_std_logic_vector``, ...), of the
     ``read``/``write`` procedures (``bread``, ``binary_read``, ``octal_read``, ``hex_read``, ``bwrite``, ...), of
     ``to_string`` (``to_bstring``, ...) and of ``from_string`` (``from_bstring``, ``from_binary_string``,
     ``from_octal_string``, ``from_hex_string``). The analysis resolves each alias, ``to_bstring`` to the package's
     ``to_string``.
   * Package ``ieee.float_generic_pkg`` declares its 28 aliases of subprograms with their signatures, at their places in
     the package's order: of ``to_slv`` and ``to_sulv`` (``to_stdlogicvector``, ...), of the ``read``/``write``
     procedures (``bread``, ``bwrite``, ``binary_read``, ``octal_read``, ``hex_write``, ...), of ``to_string``,
     ``to_hstring`` and ``to_ostring`` (``to_bstring``, ...) and of ``from_string`` (``from_bstring``, ...). The
     analysis resolves each alias.
   * Types ``boolean`` and ``bit`` of ``std.standard`` (:class:`~pyVHDLModel.STD.StandardPkg.Boolean`,
     :class:`~pyVHDLModel.STD.StandardPkg.Bit`) declare the functions ``rising_edge`` and ``falling_edge``
     (``signal S``) of IEEE Std 1076-2008, 16.3 as implicit operations (new
     :class:`~pyVHDLModel.STD.StandardPkg.EdgeFunctionsMixin`). Package
     ``ieee.numeric_bit`` declares its aliases ``rising_edge`` and ``falling_edge`` of
     ``STD.STANDARD.RISING_EDGE [STD.STANDARD.BIT return STD.STANDARD.BOOLEAN]``; the analysis resolves the expanded
     names.
   * Types ``real``, ``time`` and ``bit_vector`` of ``std.standard`` (new :class:`~pyVHDLModel.STD.StandardPkg.Real`,
     :class:`~pyVHDLModel.STD.StandardPkg.Time`, :class:`~pyVHDLModel.STD.StandardPkg.BitVector`) declare the
     implicit operations ``to_string`` of ``real`` with ``DIGITS`` or ``FORMAT``, ``to_string`` of ``time`` with
     ``UNIT`` (IEEE Std 1076-2008, 16.3), ``to_ostring`` and ``to_hstring`` of ``bit_vector`` (5.3.2.4). Package
     ``std.standard`` declares the aliases ``to_bstring``, ``to_binary_string``, ``to_octal_string`` and
     ``to_hex_string`` of ``bit_vector`` (16.3); the analysis resolves them to the implicit operations. It holds the
     anonymous types *universal_integer* and *universal_real* (new
     :data:`Standard.AnonymousTypes <pyVHDLModel.STD.StandardPkg.Standard.AnonymousTypes>`, new
     :class:`~pyVHDLModel.STD.StandardPkg.UniversalReal`): no name denotes them, their implicit operations are
     declarations of the package, which a use clause imports; *universal_real* adds ``"*"`` and ``"/"`` with a
     *universal_integer* operand (9.2.7). Every physical type declares ``"/"`` of two values returning
     *universal_integer*. With VHDL-2019, every array type, whose element type has a string representation, and every
     record type, whose element types have one, declare ``to_string`` (IEEE Std 1076-2019, 5.3.2.4, 5.3.3.3), e.g.
     ``string`` and ``integer_vector``; the VHDL version is the predefined package's or the document's.
   * The predefined libraries and packages accept :data:`VHDLVersion.VHDL2019 <pyVHDLModel.VHDLVersion.VHDL2019>`.
     Package ``std.standard`` then declares the additions of IEEE Std 1076-2019, 16.3: the type ``direction`` (as
     named by the IEEE package source; ``range_direction`` in the LRM) before ``boolean``, the literal
     ``read_write_mode`` after ``append_mode`` of ``file_open_kind`` (the order of the LRM; the IEEE package source
     inserts it after ``read_mode``) and the types ``file_open_state`` and ``file_origin_kind``. Its type ``integer``
     has 64 bits, the range IEEE Std 1076-2019, 5.2.3.2 requires; ``natural`` and ``positive`` follow. With VHDL-2008,
     ``integer`` keeps GHDL's 32 bits.
   * With VHDL-2019, package ``std.textio`` declares the type ``line_vector`` (IEEE Std 1076-2019, 16.4).
   * With VHDL-2019, package ``std.env`` declares the additions of IEEE Std 1076-2019, 16.5 after
     ``resolution_limit``: the date and time API (``time_record``, ``localtime``, ``epoch``, ...), ``getenv``, the tool
     information (``vhdl_version``, ``tool_name``, ...), the directory API (``directory``, ``dir_open``,
     ``dir_separator``, ...), the call path API (``call_path_vector``, ``get_call_path``, ``file_name``, ...) and the
     assert and PSL API (``GetVhdlAssertCount``, ``SetVhdlAssertEnable``, ``ClearPslState``, ..., spelled as in the
     standard): 81 declarations in the order of the IEEE package ``std/env.vhdl``. A parameter of a type with a
     subelement of an access type is a variable (6.5.2): ``Dir`` of ``dir_close`` with mode ``inout``, ``call_path``
     of ``to_string``; the operator ``"-"(DELTA, TREC)`` isn't declared.
   * With VHDL-2019, ``u_unsigned`` and ``u_signed`` of package ``ieee.numeric_std`` are aliases of
     ``unresolved_unsigned`` and ``unresolved_signed`` (subtypes in VHDL-2008).
   * With VHDL-2019, the constant ``CopyRightNotice`` of packages ``ieee.math_real``, ``ieee.math_complex``,
     ``ieee.numeric_bit_unsigned``, ``ieee.numeric_std_unsigned``, ``ieee.fixed_generic_pkg`` and
     ``ieee.float_generic_pkg`` holds the text of the IEEE Std 1076-2019 packages,
     ``"Copyright IEEE P1076 WG. Licensed Apache 2.0"``.
   * Resolution indications (IEEE Std 1076-2008, 6.3): every subtype symbol takes a keyword parameter ``resolution``
     (property :data:`SubtypeSymbol.Resolution <pyVHDLModel.Symbol.SubtypeSymbol.Resolution>`), a resolution function
     name (:class:`~pyVHDLModel.Symbol.ResolutionFunctionSymbol`, ``resolved std_ulogic``), an array element resolution
     (:class:`~pyVHDLModel.Symbol.ArrayElementResolution`, ``(resolved) std_ulogic_vector``) or a record resolution
     (:class:`~pyVHDLModel.Symbol.RecordResolution` of :class:`~pyVHDLModel.Symbol.RecordElementResolution`,
     ``(a resolved, b (resolved)) pair_t``), marked by :class:`~pyVHDLModel.Symbol.ResolutionIndicationMixin`. They
     can be copied, walked by a visitor (events ``VisitResolutionIndication``, ``VisitArrayElementResolution``,
     ``VisitRecordResolution``, ``VisitRecordElementResolution``) and written by the VHDL writer.
     :data:`Subtype.ResolutionFunction <pyVHDLModel.Type.Subtype.ResolutionFunction>` returns the function the
     resolution function name of the subtype indication references; before, it returned a field nothing set.
   * The analysis resolves the resolution function names of all subtype indications in a fourth step
     (:meth:`~pyVHDLModel.Design.ResolveResolutionFunctions`, new): each references the visible function of its name,
     which resolves the base type of its subtype indication, of an array element or of a record element
     (:meth:`Function.IsResolutionFunctionOf() <pyVHDLModel.Subprogram.Function.IsResolutionFunctionOf>`, new; IEEE Std
     1076-2008, 4.6), also an implicit operation (``maximum integer``) or an alias of a function; a record resolution's
     element symbols reference the record elements. A name without such a function, an element resolution of a type,
     which isn't an array or record type, and an unknown record element are an
     :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
   * The subtypes of the predefined packages carry their resolution indications of IEEE Std 1076-2008: ``resolved``
     for ``std_logic``, ``x01``, ``x01z``, ``ux01`` and ``ux01z`` of ``ieee.std_logic_1164``, ``(resolved)`` for its
     ``std_logic_vector``, for ``unsigned`` and ``signed`` of ``ieee.numeric_std``, ``ufixed`` and ``sfixed`` of
     ``ieee.fixed_generic_pkg`` and ``float`` of ``ieee.float_generic_pkg``. The analysis resolves them to the function
     ``resolved`` of ``ieee.std_logic_1164``.
   * With VHDL-2019, every scalar type defines its range record (IEEE Std 1076-2019, 5.3.3.2,
     :data:`ScalarType.RangeRecord <pyVHDLModel.Type.ScalarType.RangeRecord>`, new): a
     :class:`~pyVHDLModel.Type.RecordType` ``<type>_range_record`` with the elements ``Left``, ``Right`` and
     ``Direction : DIRECTION``, also *universal_integer* and *universal_real* of ``std.standard``; a subtype shares the
     range record of its base type. It's an implicit declaration following the type declaration
     (:meth:`ScalarType.IterateImplicitDeclarations() <pyVHDLModel.Type.ScalarType.IterateImplicitDeclarations>`, new;
     those of the universal types: :meth:`~pyVHDLModel.Namespace.Namespace.AddImplicitDeclarations`, new), visible by
     its name in the type's region and through a use clause ``.all`` or naming it (16.3, 12.4), not one naming the
     type. Its implicit operations ``"="``, ``"/="`` and ``TO_STRING`` are indexed in the type's region and imported
     with the type (:meth:`FullType.IterateImplicitOperations() <pyVHDLModel.Type.FullType.IterateImplicitOperations>`,
     new). The analysis resolves ``Direction`` to ``std.standard.DIRECTION``. A type mark ``T'range'record`` or
     ``s'reverse_range'record`` denotes the same range record (16.2.6, new member
     :data:`PredefinedAttribute.Record <pyVHDLModel.Name.PredefinedAttribute.Record>`).
   * An attribute name keeps its signature and its parameter expression (IEEE Std 1076-2008, 8.6,
     :data:`AttributeName.Signature <pyVHDLModel.Name.AttributeName.Signature>`,
     :data:`AttributeName.Parameter <pyVHDLModel.Name.AttributeName.Parameter>`, new keyword parameters ``signature``
     and ``parameter``), e.g. ``f[integer return bit]'path_name`` and ``m'range(2)``; the VHDL writer writes both. A
     type mark ``A'range(N)'record`` denotes the range record of the index subtype ``N`` of the array ``A``,
     ``A'index(N)`` the index subtype itself (IEEE Std 1076-2019, 16.2.3; ``N`` an integer literal, default ``1``).
     :data:`PredefinedAttribute.AcceptsParameter <pyVHDLModel.Name.PredefinedAttribute.AcceptsParameter>` (new) tells
     an attribute with a parameter from a function call like ``A'length(2)``.
   * New enumeration :class:`~pyVHDLModel.Name.AttributeKind` of the kinds of predefined attributes (IEEE Std
     1076-2019, 16.2): :data:`PredefinedAttribute.Kinds <pyVHDLModel.Name.PredefinedAttribute.Kinds>` returns the
     possible kinds of an attribute, e.g. value or function for ``'left``, depending on the prefix.
     :data:`AttributeName.Kind <pyVHDLModel.Name.AttributeName.Kind>` is the kind of an attribute name, once the
     analysis resolved its prefix (type marks only, e.g. subtype for ``s'subtype``, range and type for
     ``T'range'record``); :meth:`Design.ResetAnalysis <pyVHDLModel.Design.ResetAnalysis>` resets it.
   * Package ``ieee.std_logic_textio`` declares its 12 aliases of the procedures ``read``, ``write``, ``hread``,
     ``hwrite``, ``oread`` and ``owrite`` of ``ieee.std_logic_1164`` (VHDL-2008 and VHDL-2019; IEEE Std 1076-2019,
     16.7), e.g. ``alias READ is IEEE.std_logic_1164.READ [LINE, STD_ULOGIC];``; the analysis resolves them to the
     procedures of ``ieee.std_logic_1164``.
   * Type conversions (IEEE Std 1076-2008, 9.3.6): *universal_integer* is a
     :class:`~pyVHDLModel.STD.StandardPkg.UniversalInteger` (new), both universal types are marked by
     :class:`~pyVHDLModel.STD.StandardPkg.UniversalTypeMixin` (new).
     :meth:`~pyVHDLModel.STD.StandardPkg.UniversalTypeMixin.IsImplicitlyConvertibleTo` (new) checks the implicit
     conversion of a universal value to a type: *universal_integer* to every other integer type, *universal_real* to
     every other floating-point type (5.2.3.1, 5.2.5.1).
     :meth:`FullType.IsCloselyRelatedTo() <pyVHDLModel.Type.FullType.IsCloselyRelatedTo>` (new) checks if a type
     conversion converts between two types: a type and itself, two abstract numeric types, two array types of the same
     dimensionality with closely related element types and, with VHDL-2019, two record types with matching elements of
     closely related types (IEEE Std 1076-2019, 9.3.6).
   * An access type declares the procedure ``DEALLOCATE (P: inout AT)`` (IEEE Std 1076-2008, 5.4.3), a file type the
     file operations of 5.5.2: the procedures ``FILE_OPEN`` (with and without ``Status``), ``FILE_CLOSE``, ``READ``
     (with ``LENGTH`` for an unconstrained array subtype), ``WRITE`` and ``FLUSH`` and the function ``ENDFILE``, e.g.
     for ``line`` and ``text`` of ``std.textio``. New class :class:`~pyVHDLModel.Subprogram.PredefinedProcedure`;
     :data:`~pyVHDLModel.Subprogram.PredefinedOperation` includes it. An explicitly declared procedure of the same
     parameter type profile hides an implicit one (12.3); ``std.textio`` hides none. With VHDL-2019, a file type adds
     the impure function ``FILE_OPEN`` and ``FILE_REWIND``, ``FILE_SEEK``, ``FILE_TRUNCATE``, ``FILE_STATE``,
     ``FILE_MODE``, ``FILE_POSITION``, ``FILE_SIZE`` and ``FILE_CANSEEK`` (IEEE Std 1076-2019, 5.5.2);
     :class:`~pyVHDLModel.Subprogram.PredefinedFunction` takes ``isPure``. A type mark of an implicit operation, which
     ``std.standard`` doesn't declare (a VHDL-2019 document analyzed with the VHDL-2008 library ``std``), is an
     :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
   * Generic maps of package instantiations (IEEE Std 1076-2008, 4.9, 6.5.6.2, 6.5.7.2): the analysis associates the
     generics of the uninstantiated package with the generic associations, positional or named, when it resolves the
     type marks (:meth:`PackageInstantiation.ResolveReferences
     <pyVHDLModel.Instantiation.PackageInstantiation.ResolveReferences>`). New
     :attr:`PackageInstantiation.Actuals <pyVHDLModel.Instantiation.PackageInstantiation.Actuals>` keeps the actual of
     each generic: the associated expression or the default expression of a generic constant, the type a generic type's
     actual denotes, the package instantiation a generic package's actual denotes (e.g. ``ieee.fixed_pkg`` for
     ``fixed_pkg`` of ``ieee.float_pkg``); the symbol of a type or package actual references it. New
     :meth:`PackageInstantiation.MapToInstance <pyVHDLModel.Instantiation.PackageInstantiation.MapToInstance>`
     returns what an entity referenced by a declaration of the uninstantiated package denotes in the instance: a
     generic its actual, a generic of a generic package's uninstantiated package its actual in the actual package
     instantiation. A generic map aspect, which doesn't fit the generics, is a
     :exc:`~pyVHDLModel.Warning.GenericMapWarning` (new). The actuals of
     generic subprograms aren't resolved yet (:exc:`~pyVHDLModel.Warning.NotImplementedWarning`).
   * The analysis links each deferred constant to its full declaration in the package body (IEEE Std 1076-2008, 4.8;
     :meth:`~pyVHDLModel.Design.LinkDeferredConstants`, new, after
     :meth:`~pyVHDLModel.Design.IndexPackageBodies`): :data:`DeferredConstant.ConstantReference
     <pyVHDLModel.Object.DeferredConstant.ConstantReference>` references it. An identifier without full declaration,
     also in a package without package body, is a :exc:`~pyVHDLModel.Warning.DeferredConstantWarning` (new).
   * The analysis reports a document, whose VHDL version differs from the one of the predefined library ``std``, as
     :exc:`~pyVHDLModel.Warning.VHDLVersionWarning` (new; :meth:`~pyVHDLModel.Design.CheckVHDLVersions`, new, the
     second step of :meth:`~pyVHDLModel.Design.Analyze`): documents of different VHDL versions aren't analyzed
     together.
   * The predefined package bodies declare the full constants of their packages' deferred constants:
     ``VitalDefDelay01`` and ``VitalDefDelay01Z`` of ``ieee.VITAL_Primitives`` (``VitalZeroDelay01``,
     ``VitalZeroDelay01Z``), ``fphdlsynth_or_real`` of ``ieee.float_generic_pkg`` (``true``) and, with VHDL-2019,
     ``dir_separator`` of ``std.env`` (the path separator of the host: ``"\"`` on Windows, ``"/"`` otherwise).
   * A package instantiation copies the generics and the declarations depending on a generic of its uninstantiated
     package (:meth:`PackageInstantiation.Instantiate <pyVHDLModel.Instantiation.PackageInstantiation.Instantiate>`,
     :data:`~pyVHDLModel.Instantiation.PackageInstantiation.Copies`) and shares the others; a copy points to its
     original (:data:`CopyMixin.Original <pyVHDLModel.Base.CopyMixin.Original>`), its references denote what those
     of the original denote in the instance (:meth:`~pyVHDLModel.Instantiation.PackageInstantiation.MapToInstance`).
     A use clause or an expanded name ``lib.p.T`` names the instance's declarations, the copies included; a type mark
     naming the copy of a generic type denotes the actual.

   .. rubric:: Changes

   * Breaking change: the predefined libraries, packages and package bodies take the VHDL version of their declarations
     as parameter ``vhdlVersion`` (default ``VHDLVersion.VHDL2008``, or ``VHDLVersion.VHDL2019``), also
     :meth:`~pyVHDLModel.Design.LoadStdLibrary` and :meth:`~pyVHDLModel.Design.LoadIEEELibrary`, whose virtual
     documents get it too. Read-only property ``VHDLVersion``. It is the first parameter: ``Ieee(flavor)`` and
     ``LoadIEEELibrary(flavor)`` need ``flavor=flavor`` now, and the parameter ``identifier`` of
     :class:`~pyVHDLModel.Predefined.PredefinedPackage` (``packageIdentifier`` of
     :class:`~pyVHDLModel.Predefined.PredefinedPackageBody`) is the second one.
   * pyTooling 10.3 is required.
   * :data:`VHDLVersion.IsAMS <pyVHDLModel.VHDLVersion.IsAMS>` compares the enumeration members by identity instead of
     building a tuple per call.
   * Adding a declared item finds clashing declarations by an index of the declared items by name instead of visiting
     every declaration of the region: filling a package with n declarations took quadratic time.
   * :mod:`pyVHDLModel.IEEE` is a package with one module per VHDL package, e.g.
     :mod:`~pyVHDLModel.IEEE.StdLogic1164Pkg` for ``ieee.std_logic_1164``. The classes are importable from
     :mod:`pyVHDLModel.IEEE` as before.
   * :mod:`pyVHDLModel.STD` is a package with one module per VHDL package too: :mod:`~pyVHDLModel.STD.StandardPkg`
     for ``std.standard``, :mod:`~pyVHDLModel.STD.TextIOPkg` for ``std.textio`` and :mod:`~pyVHDLModel.STD.EnvPkg` for
     ``std.env``. The classes are importable from :mod:`pyVHDLModel.STD` as before.
   * The modules of the predefined packages carry the suffix ``Pkg``, in :mod:`pyVHDLModel.STD` and
     :mod:`pyVHDLModel.IEEE` alike (e.g. :mod:`~pyVHDLModel.IEEE.NumericStdPkg`): a class of ``STD`` shares the name
     of its VHDL package (``Standard``), and ``IEEE`` follows for consistency. A VHDL package named ``*_pkg``
     (``fixed_pkg``) gets no second suffix, a context module keeps its name (:mod:`~pyVHDLModel.IEEE.IeeeStdContext`).
   * :meth:`~pyVHDLModel.Design.ComputeCompileOrder` has a doc-string with its algorithm; the properties
     :data:`~pyVHDLModel.Design.DependencyGraph` and :data:`~pyVHDLModel.Design.CompileOrderGraph` describe their
     vertices and edges, incl. the compile-order edges between the document vertices of the dependency graph.
   * Doc-string examples mark their parts with carets in the columns of the code (``AggregateSymbol``, ``Alias``,
     ``InterfacePackage``, ``SubprogramSignature``, ``PhysicalUnit``); several stood one or two columns off.
   * A local package (a package declared in a declarative region, e.g. an architecture) connects its namespace to the
     namespace of the enclosing region: its declarations see what is visible there, e.g. ``integer`` or a type declared
     before the package. Before, its own type marks weren't found.
   * :data:`~pyVHDLModel.Base.ExpressionUnion` includes :class:`~pyVHDLModel.Symbol.Symbol`: a name in an expression is
     a symbol (``read_mode``, ``TIME'HIGH``). It's defined once, in :mod:`pyVHDLModel.Base`; five modules had a copy of
     it. The helpers of the predefined packages annotate default values with it.
   * :class:`~pyVHDLModel.Object.File` takes the file open information (IEEE Std 1076-2008, 6.4.2.5): keyword parameters
     ``openKind`` and ``logicalName`` (properties :attr:`~pyVHDLModel.Object.File.OpenKind`,
     :attr:`~pyVHDLModel.Object.File.LogicalName`), e.g. ``file input : text open read_mode is "STD_INPUT";``; the VHDL
     writer writes them (new visitor event ``VisitOpen``). ``std.textio`` declares ``input`` and ``output`` with them.
   * ``use pkg.item;``: a two-part name ``x.y`` in a use clause, whose prefix ``x`` is neither ``work`` nor a visible
     library, but a visible package (a local package, or an interface package of a generic clause), makes the member
     ``y`` of that package potentially visible (IEEE Std 1076-2008, 12.4). Before, it was read as ``library.unit`` and
     raised :exc:`~pyVHDLModel.Exception.UseClauseLibraryNotVisibleError`.
   * Breaking change: :meth:`~pyVHDLModel.Base.ModelEntity.IterateImplicitDeclarations` yields the implied
     declarations (enumeration literals, physical units), no longer (key, declaration) pairs. A namespace takes the key
     from the new property ``NormalizedDesignator`` of
     :class:`~pyVHDLModel.Type.PhysicalUnit` and :class:`~pyVHDLModel.Subprogram.Subprogram` (as
     :class:`~pyVHDLModel.Expression.EnumerationLiteral` already had).
   * Breaking change: :meth:`Package.IterateDeclarations() <pyVHDLModel.DesignUnit.Package.IterateDeclarations>` and
     :meth:`~pyVHDLModel.DesignUnit.Package.IterateMemberDeclarations` yield the declared items, no longer (key,
     declaration) pairs, and no implied declarations, except those the member names (e.g. an enumeration literal):
     :meth:`~pyVHDLModel.Namespace.Namespace.AddImports` (new) imports a declaration by its identifiers with the
     declarations it implies; :meth:`~pyVHDLModel.DesignUnit.Package.IterateMemberImplicitDeclarations` (new) iterates
     those a member brings along.
   * The analysis indexes the implicit operations of the full types after the type marks are resolved
     (:meth:`~pyVHDLModel.Design.IndexImplicitOperations`, new): a namespace holds them in
     :data:`~pyVHDLModel.Namespace.Namespace.ImplicitOperations` (new), and a use clause naming a type, or a subtype as
     package member, imports them. Before, indexing a type declaration created them, before the use clauses were linked.
   * The analysis resolves the type marks of the implicit operations naming ``BOOLEAN``, ``INTEGER`` or ``STRING`` to
     the types of ``std.standard`` (IEEE Std 1076-2008, 9.2), whatever is visible at the type declaration
     (:meth:`~pyVHDLModel.Type.FullType.ResolveImplicitOperationTypeMarks`, new). Before, they had no reference.
     :meth:`~pyVHDLModel.Design.IndexImplicitOperations` raises :exc:`~pyVHDLModel.Exception.LibraryNotFoundError`
     without library ``std``.
   * An implicit operation is hidden by an explicitly declared homograph in the type's declarative region (IEEE Std
     1076-2008, 12.3), e.g. the implicit ``"="`` of ``unresolved_unsigned`` by the one ``ieee.numeric_std`` declares: a
     lookup doesn't find it, a use clause doesn't import it (:attr:`~pyVHDLModel.Namespace.Namespace.HiddenOperations`,
     new). New :meth:`~pyVHDLModel.Subprogram.SubprogramSignature.HasSameTypeProfile` compares the base types of two
     signatures (4.5.1).
   * Breaking change: the constraint mixins of :mod:`pyVHDLModel.Symbol` carry the suffix ``Mixin`` like every other
     mixin: :class:`~pyVHDLModel.Symbol.ConstraintMixin`, :class:`~pyVHDLModel.Symbol.ScalarConstraintMixin`,
     :class:`~pyVHDLModel.Symbol.ArrayConstraintMixin` and :class:`~pyVHDLModel.Symbol.RecordConstraintMixin` (were
     ``Constraint``, ``ScalarConstraint``, ``ArrayConstraint`` and ``RecordConstraint``). The property ``Constraint`` of
     the scalar constraint keeps its name.

   .. rubric:: Bug Fixes

   * :meth:`~pyVHDLModel.Design.IterateDocumentsInCompileOrder` raised
     :exc:`~pyVHDLModel.Exception.CompileOrderNotComputedError` after the analysis, if documents had no dependencies
     between them (e.g. an unused package): it expected an edge per document. It checks that
     :meth:`~pyVHDLModel.Design.ComputeCompileOrder` ran instead.
   * ``std.standard`` named three types wrongly: ``severityLevel`` is ``severity_level``, ``open_file_kind`` is
     ``file_open_kind`` and ``open_file_status`` is ``file_open_status``.
   * The range of ``real`` in ``std.standard`` was -5.0 to 5.0; it's the range of an IEEE 754 double now.
   * The type ``line`` was declared in ``std.standard`` as an access to ``character``; it's declared in ``std.textio``
     as an access to ``string``.
   * The declarations of ``std.standard`` had no parent; their parent is the package.
   * :data:`Subtype.Range <pyVHDLModel.Type.Subtype.Range>` was always ``None`` for a subtype read by pyGHDL: it
     returned a field no constructor parameter set. It returns the range constraint of the subtype indication now.
   * :class:`~pyVHDLModel.Name.SlicedName` had no range: the discrete range of a slice like ``v(3 downto 0)`` or
     ``v(r'range)`` was lost, the VHDL writer rejected the name. A sliced name keeps its discrete range as a child
     (:data:`SlicedName.Range <pyVHDLModel.Name.SlicedName.Range>`, a :class:`~pyVHDLModel.Base.SimpleRange` or a
     :class:`~pyVHDLModel.Base.RangeFromName`), the VHDL writer writes ``v(3 downto 0)``. Breaking change: the
     constructor is ``SlicedName(prefix, rng, parent)`` like :class:`~pyVHDLModel.Name.IndexedName` (was
     ``SlicedName(identifier, prefix, parent)``). A prefix, which isn't a :class:`~pyVHDLModel.Name.Name`, raises a
     ``TypeError`` for every name.

   .. rubric:: Documentation

   * The documentation builds with pyTooling.Sphinx 1.1 (its prolog provides the docutils substitution files) and
     sphinx_design 0.8.


.. _NEWS/v0.44.0:

Version 0.44.0
==============

.. topic:: :gh:`v0.44.0 - 10.11.2026 <VHDL/pyVHDLModel/releases/v0.44.0>`

   .. rubric:: New Features

   * Record element constraints (IEEE Std 1076-2008, 6.3) are model entities: an array element constraint
     (:class:`~pyVHDLModel.Symbol.ArrayElementConstraint`, one range per dimension: ``data(7 downto 0)``,
     ``m(0 to 1, 0 to 7)``) or a nested record constraint (:class:`~pyVHDLModel.Symbol.RecordElementConstraint`:
     ``inner(field(3 downto 0))``). Both can be copied, walked by a visitor (events ``VisitArrayElementConstraint``,
     ``VisitRecordElementConstraint``) and written by the VHDL writer.

   .. rubric:: Changes

   * Breaking change: :data:`RecordConstraint.Constraints <pyVHDLModel.Symbol.RecordConstraintMixin.Constraints>` and
     the ``constraints`` parameter of :class:`~pyVHDLModel.Symbol.ConstrainedRecordSubtypeSymbol` map each record
     element to its element constraint (was a range); ``None`` isn't accepted. The index constraint events of a record
     element are raised for its :class:`~pyVHDLModel.Symbol.ArrayElementConstraint` (was the constrained record subtype
     symbol); the record constraint events take the constrained record subtype symbol or the record element constraint
     (parameter ``element``, was ``symbol``).


.. _NEWS/v0.43.0:

Version 0.43.0
==============

.. topic:: :gh:`v0.43.0 - 10.11.2026 <VHDL/pyVHDLModel/releases/v0.43.0>`

   .. rubric:: New Features

   * Statements, branches, case alternatives, enumeration literals, component and block configurations carry a
     documentation comment: constructor parameter ``documentation``, property
     :data:`~pyVHDLModel.Base.DocumentedEntityMixin.Documentation`. Breaking change: it sits before ``parent``, so pass
     ``parent`` by keyword; on enumeration literals it follows ``parent``.
   * Visibility (IEEE Std 1076-2008, clause 12): :meth:`Namespace.Lookup() <pyVHDLModel.Namespace.Namespace.Lookup>`
     returns the declarations directly visible at a place (:class:`~pyVHDLModel.Namespace.LookupResult`): hiding by
     declarations of the region and enclosing regions, overloaded subprograms, subprogram aliases and enumeration
     literals, conflicting imports, declaration order, incomplete types.
   * Use clauses import every declaration of a package (``use lib.pkg.all;``), all declarations of one name, incl. the
     literals or units of a type (``use lib.pkg.item;``), the package (``use lib.pkg;``) or units of a library
     (``use work.all;``); also in declarative parts (architecture, block, process, subprogram, package, generate) and
     through context references, also nested ones. A missing package member or primary unit, a prefix, which isn't a
     visible package, and an uninstantiated generic package are an :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
     The declarations a use clause takes from a package: :meth:`Package.IterateDeclarations()
     <pyVHDLModel.DesignUnit.Package.IterateDeclarations>`, :meth:`Package.IterateMemberDeclarations()
     <pyVHDLModel.DesignUnit.Package.IterateMemberDeclarations>`; a package instantiation iterates those of its generic
     package.
     Whether a library's name is visible in a design unit: :meth:`DesignUnit.IsLibraryVisible()
     <pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible>`.
     A declarative region and the regions nested in it: :meth:`IterateDeclarationRegions()
     <pyVHDLModel.Regions.DeclarativeRegionMixin.IterateDeclarationRegions>`; whether an item precedes another one in
     it: :meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.Precedes`.
   * Every model entity tells whether it's an overloadable declaration
     (:data:`~pyVHDLModel.Base.ModelEntity.IsOverloadable`: subprograms, enumeration literals, aliases which may denote
     one of them) and which declarations it implies
     (:meth:`~pyVHDLModel.Base.ModelEntity.IterateImplicitDeclarations`: the literals of an enumerated type, the units
     of a physical type).
   * Enumeration literals and physical units of a region's types are declarations of the region
     (:data:`Namespace.ImplicitDeclarations <pyVHDLModel.Namespace.Namespace.ImplicitDeclarations>`). An enumeration
     literal is indexed by :data:`EnumerationLiteral.NormalizedDesignator
     <pyVHDLModel.Expression.EnumerationLiteral.NormalizedDesignator>` (a character literal with its apostrophes).
   * Aliases, attribute declarations and packages declared in a region are added to its namespace.
   * :meth:`Design.ResolveTypeMarks() <pyVHDLModel.Design.ResolveTypeMarks>` resolves the type marks of all
     declarations (objects, interface items, record elements, array, access and file types, subtypes, subprograms,
     attributes, aliases, components), incl. the predefined packages and expanded names (``work.pkg.T``), and sets a
     subtype's base type. :meth:`~pyVHDLModel.Design.Analyze` runs it as the first step of
     :meth:`~pyVHDLModel.Design.AnalyzeObjects`. An unresolved type mark is an
     :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`, an incomplete type without a full type declaration an
     :exc:`~pyVHDLModel.Warning.IncompleteTypeWarning`. Expanded names may name an enclosing region (``q.T`` in
     ``q``); a component's generics are visible to its ports; an incomplete type used by anything else than an access
     type and an unresolvable alias name are reported.
   * Type attributes as type marks: ``x'subtype`` (an object's subtype), ``A'element`` (an array's element subtype) and
     ``T'base`` as the prefix of another attribute. The prefix may be an object alias, a record element (``r.f``) or a
     declaration of a package (``p.c``, ``work.p.c``); a port or parameter used in its own interface list is reported.
     Each part of the name resolves to the declaration it references (:meth:`Name.Denote()
     <pyVHDLModel.Name.Name.Denote>`, :meth:`ModelEntity.DenoteBy() <pyVHDLModel.Base.ModelEntity.DenoteBy>`); see
     :ref:`ANALYZE` for an example.
   * :class:`~pyVHDLModel.Name.PredefinedAttribute` enumerates the predefined attributes up to VHDL-2019 (IEEE Std
     1076-2019, 16.2); an attribute name references its member (:data:`AttributeName.PredefinedAttribute
     <pyVHDLModel.Name.AttributeName.PredefinedAttribute>`, ``None`` for a user-defined attribute).
   * :data:`RecordType.ElementsByIdentifier <pyVHDLModel.Type.RecordType.ElementsByIdentifier>` indexes a record's
     elements by each identifier; :data:`BaseType.BaseType <pyVHDLModel.Type.BaseType.BaseType>` returns a type itself
     (a subtype the base type of its type mark).
   * :class:`~pyVHDLModel.Symbol.LoopSymbol` references a loop statement by its label
     (:data:`~pyVHDLModel.Symbol.LoopSymbol.Loop`).

   .. rubric:: Changes

   * pyTooling 10.2 is required.
   * Breaking change: :data:`Namespace.Imports <pyVHDLModel.Namespace.Namespace.Imports>` is a read-only property
     (was a method) of a list of :class:`~pyVHDLModel.Namespace.Import` (declaration and use clause) per identifier;
     :meth:`~pyVHDLModel.Namespace.Namespace.AddImport` takes the use clause.
   * Breaking change: :data:`Namespace.Elements <pyVHDLModel.Namespace.Namespace.Elements>` is a read-only property
     (was a method).
   * Breaking change: a physical type's units are :class:`~pyVHDLModel.Type.PhysicalUnit` declarations:
     :attr:`PhysicalType.PrimaryUnit <pyVHDLModel.Type.PhysicalType.PrimaryUnit>` returns the primary unit, which has no
     value (was its name; formatted, it's still the name), :attr:`PhysicalType.SecondaryUnits
     <pyVHDLModel.Type.PhysicalType.SecondaryUnits>` the list of secondary units (was (name, value) pairs); a secondary
     unit's value has the unit as parent (was the physical type). The constructor takes the primary unit and the
     secondary units (parameter ``secondaryUnits``, was ``units``) as :class:`~pyVHDLModel.Type.PhysicalUnit` (was a
     name and (name, value) pairs), so a unit keeps its documentation comment.
   * Aliases without a subtype indication, which may denote a subprogram, are overloadable; aliases, attribute
     declarations and packages declared in a region are checked for duplicate declarations.
   * A package instantiation, which isn't linked to its generic package, raises
     :exc:`~pyVHDLModel.Exception.PackageInstantiationNotLinkedError` (was
     :exc:`~pyVHDLModel.Exception.VHDLModelException`, from which it derives), with the common base
     :exc:`~pyVHDLModel.Exception.InstantiationNotLinkedError` for all instantiations of generic language entities.
   * ``FindComponent``, ``FindSubtype`` and ``FindObject`` follow the visibility rules: a declaration of an enclosing
     region hides an import of an inner region; the message always lists the searched namespaces.
   * Breaking change: :meth:`Design.Analyze() <pyVHDLModel.Design.Analyze>` analyzes the types and objects too
     (:meth:`~pyVHDLModel.Design.AnalyzeObjects`, which resolves the type marks). A design with an unresolvable type
     mark or alias name, or an incomplete type without full type declaration, reports it as a critical warning:
     collect them with a :class:`~pyTooling.Warning.WarningCollector`, else ``Analyze()`` raises
     :exc:`~pyTooling.Warning.UnhandledCriticalWarningError`.
   * Breaking change: the prototype ``Design.ImportObjects()`` and ``CreateTypeAndObjectGraph()`` are removed; use
     clauses (:meth:`~pyVHDLModel.Design.Analyze`) and :meth:`~pyVHDLModel.Design.AnalyzeObjects` replace them.
   * A protected type and its body chain their namespace to the enclosing region's namespace.
   * Breaking change: :exc:`~pyVHDLModel.Exception.ArchitectureExistsInLibraryError` doesn't take the entity anymore;
     its ``Entity`` property is removed, use ``Architecture.Entity``.
   * :exc:`~pyVHDLModel.Exception.NotAChildError` derives from :exc:`pyTooling.Exceptions.NotAChildError` too.
   * Breaking change: every port interface item is a :class:`~pyVHDLModel.Interface.PortInterfaceItemMixin`; the mixin
     carries no mode and has no initializer parameter (like the generic and parameter mixins).
   * A name is the parent of its prefix.
   * Symbols are model entities: :class:`~pyVHDLModel.Symbol.Symbol` derives from
     :class:`~pyVHDLModel.Base.ModelEntity`. A symbol's parent is the model entity using it, e.g. a statement, an
     expression or a declaration; a symbol is the parent of its name, an aggregate symbol of its targets. The symbol
     classes take an optional keyword-only ``parent`` and declare their fields as slots. A constrained subtype symbol is
     the parent of its constraint ranges and record element symbols, an array type of its index ranges and element
     subtype.
   * Breaking change: ``ModelElementUnion`` (:mod:`pyVHDLModel.Base`) is removed; use
     :class:`~pyVHDLModel.Base.ModelEntity`.
   * :class:`~pyVHDLModel.DesignUnit.Context` inherits ``LibraryReferences``, ``PackageReferences`` and
     ``ContextReferences`` from :class:`~pyVHDLModel.DesignUnit.DesignUnit`.
   * Instantiations annotate their generic and port maps with :class:`~pyVHDLModel.Association.GenericAssociationItem`
     and :class:`~pyVHDLModel.Association.PortAssociationItem`.
   * A component declaration is a declarative region (IEEE Std 1076-2008, 12.1) with its own namespace, nested in the
     enclosing region's namespace: its generics and ports are indexed, also by :meth:`~pyVHDLModel.Design.Analyze`, a
     duplicate identifier is a :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`, the generic and port mutators
     keep the namespace, and generic subprograms of a component overload each other (was
     :exc:`~pyVHDLModel.Exception.DuplicateGenericError`). For it, :class:`~pyVHDLModel.Regions.DeclarationRegionMixin`
     is split into :class:`~pyVHDLModel.Regions.DeclarativeRegionMixin` (namespace and name lookup), which a component
     derives from, and :class:`~pyVHDLModel.Regions.DeclarativePartMixin` (declared items and their mutators); it
     combines both.
   * Enumerations state their member values as number literals (Flags: powers of two) instead of ``auto()``; the values
     are unchanged.
   * Breaking change: ``pyVHDLModel`` no longer imports ``Obj``, ``MultipleNamedEntityMixin``, ``GenerateStatement`` and
     ``GenerateBranch`` (unused there); import them from their modules (:mod:`pyVHDLModel.Object`,
     :mod:`pyVHDLModel.Base`, :mod:`pyVHDLModel.Concurrent`).
   * Linking errors are raised as specific exceptions derived from :exc:`~pyVHDLModel.Exception.VHDLModelException`
     (were plain ``VHDLModelException``), grouped by common bases: :exc:`~pyVHDLModel.Exception.LibraryNotVisibleError`
     (no library clause makes the library visible), :exc:`~pyVHDLModel.Exception.LibraryNotInDesignError` (the library
     doesn't exist in the design), :exc:`~pyVHDLModel.Exception.DesignUnitNotFoundError` (a design unit is missing in
     its library), :exc:`~pyVHDLModel.Exception.NotLinkedError` and :exc:`~pyVHDLModel.Exception.NotComputedError` (an
     analysis step didn't run). The messages are unchanged, except for a package body without its package:
     ``Package body 'p' has no package in library 'l'.`` ``LibraryNotInDesignError`` and ``DesignUnitNotFoundError``
     derive from :exc:`pyTooling.Exceptions.ElementNotFoundError` too, so they are a :exc:`LookupError`.
   * The errors on a library or design unit, which already exists (e.g. ``LibraryExistsInDesignError``,
     ``EntityExistsInLibraryError``), derive from :exc:`pyTooling.Exceptions.DuplicateElementError` too,
     ``LibraryRegisteredToForeignDesignError`` from :exc:`pyTooling.Exceptions.AlreadyInHierarchyError`.
   * A package or context not found for a use clause, a context reference or a package instantiation raises
     :exc:`~pyVHDLModel.Exception.PackageNotFoundError` or :exc:`~pyVHDLModel.Exception.ContextNotFoundError`, caused by
     the failed lookup; the message is unchanged.
   * No plain ``VHDLModelException`` is raised anymore. More common bases:
     :exc:`~pyVHDLModel.Exception.UnknownKindError` (a symbol or secondary unit of unknown kind) and
     :exc:`~pyVHDLModel.Exception.IEEEFlavorError` (an unknown or conflicting ``ieee`` flavor). A duplicate design unit
     in a document raises :exc:`~pyVHDLModel.Exception.DuplicateDesignUnitError`, a second architecture of an entity
     :exc:`~pyVHDLModel.Exception.ArchitectureExistsInLibraryError`; single conditions have their own error
     (:exc:`~pyVHDLModel.Exception.AmbiguousTopLevelError`, :exc:`~pyVHDLModel.Exception.NotAGenericPackageError`,
     :exc:`~pyVHDLModel.Exception.AncestorNotFoundError`, ...). Failed library and entity lookups are the cause of their
     error. ``UnknownKindError`` derives from :exc:`pyTooling.Exceptions.UnknownKindError`, ``AmbiguousTopLevelError``
     from :exc:`pyTooling.Exceptions.AmbiguousError`; the message of the latter ends with a period. Every common base
     derives from :exc:`~pyVHDLModel.Exception.VHDLModelException`.
   * Breaking change: the exceptions, which built their message from their arguments, take the message as the first,
     positional-only parameter and the descriptive values as keyword-only parameters, e.g.
     ``LibraryNotFoundError(message, /, *, libraryName)`` or
     ``EntityExistsInLibraryError(message, /, *, entity, library)``; the raising code builds the message. Fields,
     properties and messages are unchanged.

   .. rubric:: Bug Fixes

   * The symbols of use clauses in contexts and of ``.all``/member use clauses reference their package; context
     reference symbols their context (was an extra attribute).
   * A context reference to a context with a use clause of a package named like its library (``use foo.foo.all;``)
     raised ``Referenced package 'foo' already exists``.
   * A use clause of a context declaration naming a package (``use lib.pkg;``), units of a library (``use lib.all;``,
     ``use lib.unit;``) or a package by a simple name (``use pkg.all;``) raised ``AttributeError``. A context
     declaration links its use clauses as a design unit does; :meth:`~pyVHDLModel.Design.LinkContexts` needs
     :meth:`~pyVHDLModel.Design.LinkPackageInstances` before.
   * :meth:`Design.AnalyzeDependencies() <pyVHDLModel.Design.AnalyzeDependencies>` indexes the architectures and the
     package bodies after linking them. Before, an architecture was indexed before it was linked to its entity, so a
     declaration duplicating a declaration or a port of the entity wasn't reported, and package bodies were indexed
     once by the type-mark resolution, so a repeated analysis didn't report a body declaration duplicating one of its
     package.
   * Adding an architecture, which already exists in the library, raised ``KeyError`` instead of
     :exc:`~pyVHDLModel.Exception.ArchitectureExistsInLibraryError`, if the library didn't hold its entity.
   * A design unit kept a context item of an unknown kind in ``ContextItems`` only, a context declaration raised a plain
     :exc:`~pyVHDLModel.Exception.VHDLModelException` for it; both raise :exc:`TypeError` now.
   * :data:`~pyVHDLModel.Regions.WithGenericsMixin.GenericCount`, :data:`~pyVHDLModel.Regions.WithPortsMixin.PortCount`
     and :data:`~pyVHDLModel.Regions.WithParametersMixin.ParameterCount` counted interface items instead of the declared
     generics, ports and parameters: ``port (a, b : in bit)`` gave 1. They count the identifiers now (2).
   * Breaking change: next and exit statements dropped their loop label and their own statement label (``lbl : next
     outer when c;``). :class:`~pyVHDLModel.Sequential.LoopControlStatement` takes ``loopLabel`` as a
     :class:`~pyVHDLModel.Symbol.LoopSymbol` (was ``str``, ignored) and a ``label``;
     :data:`~pyVHDLModel.Sequential.LoopControlStatement.LoopReference` returns the symbol. The visitor walks the
     symbol, the VHDL writer writes it.

   .. rubric:: Documentation

   * The glossary explains the VHDL terms declarative part, declarative region, design unit, normalized, primary unit
     and secondary unit, with the defining clause of IEEE Std 1076-2008; the normalized identifier, label and designator
     properties refer to it.
   * Cross-references to renamed or misnamed targets, the alignment of field lists and the summaries of computed
     properties are fixed.
   * Test doc-strings have a one-line summary, so pyTooling's pytest plugin reports them.
   * New ReST role ``vhdlcode`` in ``doc/prolog.inc`` (like ``pycode``) for VHDL code with syntax highlighting; the
     rewritten test doc-strings use it, and ``pycode`` for Python fragments.


.. _NEWS/v0.42.0:

Version 0.42.0
==============

.. topic:: :gh:`v0.42.0 - 31.10.2026 <VHDL/pyVHDLModel/releases/v0.42.0>`

   .. rubric:: New Features

   * Interface groups partition the generic clause, the port clause and the parameter list of a language construct:
     constructor parameters ``genericGroups``, ``portGroups`` and ``parameterGroups``, properties
     :data:`~pyVHDLModel.Regions.WithGenericsMixin.GenericGroups`,
     :data:`~pyVHDLModel.Regions.WithPortsMixin.PortGroups` and
     :data:`~pyVHDLModel.Regions.WithParametersMixin.ParameterGroups`. Each interface item refers to its group
     (:data:`~pyVHDLModel.Interface.InterfaceItemMixin.Group`). ``Add***Item()`` and ``Insert***Item()`` take an
     optional group; all mutators keep the partition.

   .. rubric:: Changes

   * Breaking change: :class:`~pyVHDLModel.Interface.GenericGroup`, :class:`~pyVHDLModel.Interface.PortGroup` and
     :class:`~pyVHDLModel.Interface.ParameterGroup` are non-owning views of a language construct's interface items: an
     item's parent stays the language construct, and a group has no mutators any more. A group rejects an empty or
     already grouped item list.
   * Breaking change: a language construct constructed without groups checks its interface items' types: an item of
     the wrong type raises :exc:`TypeError`, where it was accepted before.


.. _NEWS/v0.41.0:

Version 0.41.0
==============

.. topic:: :gh:`v0.41.0 - 31.10.2026 <VHDL/pyVHDLModel/releases/v0.41.0>`

   .. rubric:: New Features

   * A group of targets on the left-hand side of an assignment (``(carry, sum) := ...``) is
     :class:`~pyVHDLModel.Symbol.AggregateSymbol`.
   * Character literals of enumeration types are their own class:
     :class:`~pyVHDLModel.Expression.CharacterEnumerationLiteral` holds the bare character; the VHDL writer adds the
     apostrophes.
   * The condition operator ``??`` is :class:`~pyVHDLModel.Expression.ConditionExpression`.
   * Visitor: declarations, statements and context items report their semicolon as
     :meth:`~pyVHDLModel.Visitor.Visitor.VisitTerminator`.
   * VHDL writer: the reserved words and the name after ``end`` can be left out where VHDL allows it
     (``VHDLStyle(endKeyword=..., endName=...)``); the visitor reports :meth:`~pyVHDLModel.Visitor.Visitor.VisitEnd`.

   .. rubric:: Changes

   * The character literals of ``STD.bit`` and ``STD.character`` hold the bare character (``"0"``, was ``"'0'"``).

   .. rubric:: Bug Fixes

   * ``IEEE.std_ulogic``'s literals are written as character literals; ``STD.character``'s literal at position 92 is
     ``'\'``.

   .. rubric:: Documentation

   * The language model pages render their classes from the source (``condensed-class``) and name the current modules.


.. _NEWS/v0.40.0:

Version 0.40.0
==============

.. topic:: :gh:`v0.40.0 - 29.10.2026 <VHDL/pyVHDLModel/releases/v0.40.0>`

   .. rubric:: New Features

   * Mutation API, first part: generics, ports, parameters, declared items and statements can be added, inserted,
     moved and removed, with ownership checks and namespace updates; association items, context items, a document's
     design units, a design's documents and libraries too.
   * VHDL writer: :class:`~pyVHDLModel.Formatting.VHDL.VHDLWriter` writes the model as VHDL source text - from
     literals and expressions to design units, configurations and whole documents -, built on the visitor
     :class:`~pyVHDLModel.Visitor.Visitor`; formatting options are named after vhdl-style-guide's.
   * Warnings and mutation errors carry the model objects they are about.
   * A design can be analyzed again after it was changed; design units are looked up by library and name, or searched
     in all libraries.
   * Names, symbols, expressions, ranges, association items, object declarations and interface items can be copied.
   * A subprogram's signature - the type marks of its parameters and return value - tells overloads apart.
   * Bit string literals compute their value.

   .. rubric:: Changes

   * pyTooling 10.1 is required; Python 3.11 to 3.15 are supported.
   * Duplicate declarations are critical warnings.
   * A namespace keeps use-clause imports apart from its declarations.
   * The base-classes of the model are abstract.

   .. rubric:: Bug Fixes

   * Architecture keys, if-generate else branches, multi-identifier normalization, entity-instantiation errors,
     ``Context.ContextItems``, a second ``Design.Analyze()`` and entity namespaces after the analysis.

   .. rubric:: Documentation

   * New page :ref:`VHDL Writer <WRITER>`; the documentation is built with pyTooling.Sphinx.


.. _NEWS/v0.39.0:

Version 0.39.0
==============

.. topic:: :gh:`v0.39.0 - 04.08.2026 <VHDL/pyVHDLModel/releases/v0.39.0>`

   .. rubric:: Breaking Changes

   * :class:`~pyVHDLModel.Symbol.ConstrainedScalarSubtypeSymbol` requires its parameter ``constraint``. A type mark
     without a range is a :class:`~pyVHDLModel.Symbol.SimpleSubtypeSymbol`.

   .. rubric:: Changes

   * pyTooling 8.19 is required.

   .. rubric:: Documentation

   * :class:`~pyVHDLModel.Symbol.ConstrainedScalarSubtypeSymbol` has an example with a range attribute:
     ``subtype index is natural range vector'range;``.


.. _NEWS/v0.38.0:

Version 0.38.0
==============

.. topic:: :gh:`v0.38.0 - 01.08.2026 <VHDL/pyVHDLModel/releases/v0.38.0>`

   .. rubric:: New Features

   * VHDL-2019 mode views: :class:`~pyVHDLModel.Interface.ModeViewDeclaration`, their elements and symbols, and port and
     parameter signal interface items with a mode view.
   * Instantiation of generic subprograms, and :class:`~pyVHDLModel.Declaration.Alias` for alias declarations with and
     without a subtype indication (VHDL-2008).
   * New module :mod:`pyVHDLModel.Configuration`: configuration declarations, block and component configurations,
     binding indications and entity aspects.
   * Conditional and selected assignments, concurrent and sequential, plus signal force and release.
   * Ranges given by a name: :class:`~pyVHDLModel.Base.RangeFromName`, with
     :class:`~pyVHDLModel.Symbol.RangeAttributeSymbol` for ``'range`` and ``'reverse_range``.
   * A block statement carries its generic clause, generic map, port clause and port map.
   * Sequential statements, protected types and protected type bodies are declaration regions. Duplicate declarations in
     a region are reported as :class:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
   * A parenthesis name may be a type conversion.
   * ``str()`` renders the primary base-classes and the interface items; an interface item shows its mode.
   * Record elements and libraries carry documentation;
     :attr:`Library.Documentation <pyVHDLModel.Library.Documentation>` is settable.

   .. rubric:: Breaking Changes

   * ``genericAssociations``, ``portAssociations`` and ``parameterMappings`` are renamed to ``genericAssociationItems``,
     ``portAssociationItems`` and ``parameterAssociationItems``, as constructor parameters and as properties.
   * :class:`~pyVHDLModel.Base.Range` is the base-class of all ranges: construct a
     :class:`~pyVHDLModel.Base.SimpleRange` for a range with two bounds.

   .. rubric:: Changes

   * pyTooling 8.18 is required.
   * Exceptions follow one pattern: low-level exceptions are chained, and a solution is given as an exception note.

   .. rubric:: Bug Fixes

   * Generic subprogram clauses (VHDL-2008) and :attr:`Function.ReturnType <pyVHDLModel.Subprogram.Function.ReturnType>`
     raised exceptions; the generics and parameters of a subprogram couldn't be set.
   * The range constraint of a :class:`~pyVHDLModel.Symbol.ConstrainedScalarSubtypeSymbol` was dropped.
   * A model containing an expression couldn't be unpickled.

   .. rubric:: Documentation

   * Every class has a doc-string with a VHDL example; all fields, initializers and dunder methods are documented.

   .. rubric:: Unit Tests

   * Every class of the model is instantiated and its properties are checked: 464 tests (before: 60).


.. _NEWS/v0.37.0:

Version 0.37.0
==============

.. topic:: :gh:`v0.37.0 - 05.07.2026 <VHDL/pyVHDLModel/releases/v0.37.0>`

   .. rubric:: New Features

   * A :class:`~pyVHDLModel.Document` knows its VHDL version and library:
     :attr:`Document.VHDLVersion <pyVHDLModel.Document.VHDLVersion>` and
     :attr:`Document.Library <pyVHDLModel.Document.Library>`.

   .. rubric:: Breaking Changes

   * The parameter ``uninstantiatedPackage`` of a package instantiation is renamed to ``genericPackage``.

   .. rubric:: Bug Fixes

   * The parent and the parent namespace of nested elements are set correctly, e.g. for block statements.

   .. rubric:: Documentation

   * The PDF is built with LuaLaTeX and a Unicode font.


.. _NEWS/v0.36.0:

Version 0.36.0
==============

.. topic:: :gh:`v0.36.0 - 25.06.2026 <VHDL/pyVHDLModel/releases/v0.36.0>`

   .. rubric:: New Features

   * Package instantiations are linked to their generic packages
     (:meth:`Design.LinkPackageInstances() <pyVHDLModel.Design.LinkPackageInstances>`).
   * A package instantiation offers the components of its generic package. Other declared items aren't instantiated.


.. _NEWS/v0.35.0:

Version 0.35.0
==============

.. topic:: :gh:`v0.35.0 - 22.06.2026 <VHDL/pyVHDLModel/releases/v0.35.0>`

   .. rubric:: New Features

   * Generics, ports and parameters can be grouped: :class:`~pyVHDLModel.Interface.GenericGroup`,
     :class:`~pyVHDLModel.Interface.PortGroup` and :class:`~pyVHDLModel.Interface.ParameterGroup` with an optional name
     and documentation, derived from :class:`~pyVHDLModel.Interface.InterfaceGroup`.
   * The number of generics, ports and parameters, e.g. :attr:`~pyVHDLModel.Regions.WithGenericsMixin.GenericCount`.

   .. rubric:: Changes

   * Generics, ports and parameters are provided by mixin classes, e.g. :class:`~pyVHDLModel.Regions.WithGenericsMixin`.

   .. rubric:: Bug Fixes

   * A use clause naming only a package (``use lib.pkg;``) is handled in the dependency analysis.
   * The parameter ``parent`` is typed as optional in all initializers.

   .. rubric:: Documentation

   * Described how library, package and context references are linked; added more adopters.


.. _NEWS/v0.34.0:

Version 0.34.0
==============

.. topic:: :gh:`v0.34.0 - 21.04.2026 <VHDL/pyVHDLModel/releases/v0.34.0>`

   Includes the changes of the tag 0.33.2, which has no release page: bumped dependencies.

   .. rubric:: New Features

   * Link components in architectures and components nested in concurrent statements.
   * Empty packages for IEEE VITAL, selectable by ``IEEEFlavor.WithVITAL``.
   * Blackboxes can be allowed per block statement, generate statement and generate branch.

   .. rubric:: Breaking Changes

   * Block statements, generate statements and their branches have a parameter ``allowBlackbox`` before ``parent``: pass
     ``parent`` by name.

   .. rubric:: Changes

   * pyTooling 8.14 is required.
   * :class:`~pyVHDLModel.IEEEFlavor` is a flag, so ``WithVITAL`` can be combined with a vendor's flavor.
   * :attr:`Component.IsBlackbox <pyVHDLModel.DesignUnit.Component.IsBlackbox>` may be ``None``.

   .. rubric:: Bug Fixes

   * The error message for multiple toplevels raised a :exc:`TypeError` (fixed by
     :gh:`JackCarterSmith <JackCarterSmith>`).

   .. rubric:: Documentation

   * Described how components are linked.


.. _NEWS/v0.33.1:

Version 0.33.1
==============

.. topic:: :gh:`v0.33.1 - 13.01.2026 <VHDL/pyVHDLModel/releases/v0.33.1>`

   .. rubric:: Changes

   * Bumped dependencies.

   .. rubric:: Bug Fixes

   * Added missing type hints.
   * Required versions are written as ``0.X.0``, so the ``~=`` operator works correctly.


.. _NEWS/2025:

2025
****


.. _NEWS/v0.33.0:

Version 0.33.0
==============

.. topic:: :gh:`v0.33.0 - 13.11.2025 <VHDL/pyVHDLModel/releases/v0.33.0>`

   .. rubric:: New Features

   * Warnings are raised instead of exceptions: :class:`~pyVHDLModel.Warning.NotImplementedWarning` for skipped code
     and :class:`~pyVHDLModel.Warning.BlackboxWarning` (critical) for detected blackboxes.
   * Bit string literals have a length and a signedness: :attr:`~pyVHDLModel.Expression.BitStringLiteral.Length`,
     ``Signed``.
   * A declaration region lists its components.
   * The types ``real`` and ``line`` in the package ``std.standard``.

   .. rubric:: Breaking Changes

   * The parameter ``bits`` of the bit string literals is replaced by ``length`` and ``signed``.

   .. rubric:: Changes

   * pyTooling 8.8 is required.


.. _NEWS/v0.32.0:

Version 0.32.0
==============

.. topic:: :gh:`v0.32.0 - 29.10.2025 <VHDL/pyVHDLModel/releases/v0.32.0>`

   .. rubric:: New Features

   * Bit string literals per base, e.g. :class:`~pyVHDLModel.Expression.BinaryBitStringLiteral`, and the enumeration
     :class:`~pyVHDLModel.Expression.BitStringBase`.
   * Support for Python 3.14.

   .. rubric:: Breaking Changes

   * Python 3.9 and 3.10 are no longer supported.

   .. rubric:: Changes

   * Bumped dependencies.


.. _NEWS/v0.31.3:

Version 0.31.3
==============

.. topic:: :gh:`v0.31.3 - 05.10.2025 <VHDL/pyVHDLModel/releases/v0.31.3>`

   Maintenance release: dependency and pipeline updates only.


.. _NEWS/v0.31.2:

Version 0.31.2
==============

.. topic:: :gh:`v0.31.2 - 04.05.2025 <VHDL/pyVHDLModel/releases/v0.31.2>`

   Maintenance release: dependency and pipeline updates only.


.. _NEWS/v0.31.1:

Version 0.31.1
==============

.. topic:: :gh:`v0.31.1 - 21.04.2025 <VHDL/pyVHDLModel/releases/v0.31.1>`

   Maintenance release: bumped dependencies; the pipeline publishes the code coverage and the unit test results.


.. _NEWS/v0.31.0:

Version 0.31.0
==============

.. topic:: :gh:`v0.31.0 - 25.02.2025 <VHDL/pyVHDLModel/releases/v0.31.0>`

   .. rubric:: New Features

   * Component instantiations can be blackboxes. They are allowed per design, library, package and component
     (``AllowBlackbox``); a component knows if it's a blackbox
     (:attr:`~pyVHDLModel.DesignUnit.Component.IsBlackbox`).
   * Array and record constraints for constrained subtypes.

   .. rubric:: Breaking Changes

   * A component without a matching entity raises an exception, unless blackboxes are allowed. Before, a message was
     printed.
   * Libraries, packages and components have a parameter ``allowBlackbox`` before ``parent``: pass ``parent`` by name.
   * The symbols for constrained array and record subtypes require the parameter ``constraints``.

   .. rubric:: Changes

   * pyTooling 8.2 is required.

   .. rubric:: Bug Fixes

   * A generic package interface item has an identifier and documentation
     (:class:`~pyVHDLModel.Interface.InterfacePackage`).


.. _NEWS/v0.30.0:

Version 0.30.0
==============

.. topic:: :gh:`v0.30.0 - 12.02.2025 <VHDL/pyVHDLModel/releases/v0.30.0>`

   .. rubric:: New Features

   * More dummy packages for the "IEEE" packages of Synopsys (``std_logic_arith``, ``std_logic_signed``,
     ``std_logic_textio`` and ``std_logic_unsigned``) and Mentor Graphics (``std_logic_arith``).
   * :class:`~pyVHDLModel.IEEEFlavor` selects the vendor's packages when loading the library ``ieee`` (parameter
     ``flavor`` of :meth:`Design.LoadIEEELibrary() <pyVHDLModel.Design.LoadIEEELibrary>`).

   .. rubric:: Breaking Changes

   * The package classes are renamed: ``Std_logic_1164`` to ``Std_Logic_1164``, ``Std_logic_misc`` to ``Std_Logic_Misc``
     (and their bodies), and ``std_logic_textio`` to ``Std_Logic_TextIO``.


.. _NEWS/v0.29.4:

Version 0.29.4
==============

.. topic:: :gh:`v0.29.4 - 09.02.2025 <VHDL/pyVHDLModel/releases/v0.29.4>`

   .. rubric:: Changes

   * Bumped dependencies.

   .. rubric:: Bug Fixes

   * The library clause ``library work;`` raised an exception, as the library ``work`` isn't part of the design.


.. _NEWS/2024:

2024
****


.. _NEWS/v0.29.3:

Version 0.29.3
==============

.. topic:: :gh:`v0.29.3 - 11.11.2024 <VHDL/pyVHDLModel/releases/v0.29.3>`

   Maintenance release: a pipeline fix only. The package is unchanged; it is v0.29.2 on PyPI.


.. _NEWS/v0.29.2:

Version 0.29.2
==============

.. topic:: :gh:`v0.29.2 - 10.11.2024 <VHDL/pyVHDLModel/releases/v0.29.2>`

   Maintenance release: bumped dependencies and small corrections in the documentation.


.. _NEWS/v0.29.1:

Version 0.29.1
==============

.. topic:: :gh:`v0.29.1 - 03.11.2024 <VHDL/pyVHDLModel/releases/v0.29.1>`

   .. rubric:: New Features

   * Support for Python 3.13.

   .. rubric:: Breaking Changes

   * Python 3.8 is no longer supported.

   .. rubric:: Changes

   * Bumped dependencies.

   .. rubric:: Documentation

   * Fixed an indentation bug.


.. _NEWS/v0.29.0:

Version 0.29.0
==============

.. topic:: :gh:`v0.29.0 - 26.09.2024 <VHDL/pyVHDLModel/releases/v0.29.0>`

   .. rubric:: New Features

   * Unary reduction operators (VHDL-2008), e.g. :class:`~pyVHDLModel.Expression.UnaryAndExpression`.
   * :class:`~pyVHDLModel.Symbol.RecordElementSymbol`; the subtypes of record elements in packages are resolved.

   .. rubric:: Breaking Changes

   * The parent of a design unit is its library, no longer its document: use
     :attr:`DesignUnit.Document <pyVHDLModel.DesignUnit.DesignUnit.Document>`.
   * The property ``Subprograms`` of packages is removed.

   .. rubric:: Changes

   * pyTooling 6.6 is required.
   * Most initializers have a parameter ``parent``.

   .. rubric:: Bug Fixes

   * Declarations with multiple identifiers or upper-case letters are found in the namespace of their package.

   .. rubric:: Documentation

   * Described the algorithms of the dependency analysis.
   * Added more doc-strings.


.. _NEWS/v0.28.0:

Version 0.28.0
==============

.. topic:: :gh:`v0.28.0 - 21.01.2024 <VHDL/pyVHDLModel/releases/v0.28.0>`

   .. rubric:: New Features

   * :class:`~pyVHDLModel.VHDLVersion` has the members ``AMS93`` and ``Latest``.
   * Support for Python 3.12.

   .. rubric:: Breaking Changes

   * Python 3.7 is no longer supported.

   .. rubric:: Changes

   * pyTooling 6.0 is required.

   .. rubric:: Documentation

   * Updated installation instructions.
   * The documentation shows the documentation coverage, the code coverage and the unit test results.


.. _NEWS/2023:

2023
****


.. _NEWS/v0.27.1:

Version 0.27.1
==============

.. topic:: :gh:`v0.27.1 - 07.07.2023 <VHDL/pyVHDLModel/releases/v0.27.1>`

   .. rubric:: Changes

   * Exceptions support notes (``add_note(...)``) on Python versions before 3.11. The error message for an unknown
     library lists the known libraries.

   .. rubric:: Bug Fixes

   * ``str()`` and ``repr()`` of an architecture use the entity symbol correctly.


.. _NEWS/v0.27.0:

Version 0.27.0
==============

.. topic:: :gh:`v0.27.0 - 06.07.2023 <VHDL/pyVHDLModel/releases/v0.27.0>`

   .. rubric:: New Features

   * First steps to resolve types and subtypes, and to link symbols in expressions.
   * Type and subtype definitions in the packages ``ieee.std_logic_1164`` and ``ieee.numeric_std``.

   .. rubric:: Breaking Changes

   * Mixin classes end in ``Mixin``, e.g. ``ConcurrentStatements`` is renamed to ``ConcurrentStatementsMixin`` and
     ``InterfaceItem`` to ``InterfaceItemMixin``.
   * The base-classes of predefined libraries and packages moved to the new module :mod:`pyVHDLModel.Predefined`.

   .. rubric:: Changes

   * pyTooling 5.0 is required.

   .. rubric:: Bug Fixes

   * Fixed the usage of symbols and names.


.. _NEWS/v0.26.0:

Version 0.26.0
==============

.. topic:: :gh:`v0.26.0 - 16.05.2023 <VHDL/pyVHDLModel/releases/v0.26.0>`

   .. rubric:: New Features

   * Preparations for a graph of types and objects: :attr:`Design.ObjectGraph <pyVHDLModel.Design.ObjectGraph>`.
   * Type declarations in the package ``std.standard``.

   .. rubric:: Breaking Changes

   * ``ConcurrentDeclarations`` is replaced by :class:`~pyVHDLModel.Regions.ConcurrentDeclarationRegionMixin`.

   .. rubric:: Changes

   * Reworked the indexing of statements.

   .. rubric:: Bug Fixes

   * Fixed the usage of symbols.


.. _NEWS/v0.25.1:

Version 0.25.1
==============

.. topic:: :gh:`v0.25.1 - 16.04.2023 <VHDL/pyVHDLModel/releases/v0.25.1>`

   .. rubric:: Breaking Changes

   * ``PackageMembersReferenceSymbol`` is renamed to :class:`~pyVHDLModel.Symbol.PackageMemberReferenceSymbol` (typo).


.. _NEWS/v0.25.0:

Version 0.25.0
==============

.. topic:: :gh:`v0.25.0 - 15.04.2023 <VHDL/pyVHDLModel/releases/v0.25.0>`

   .. rubric:: Breaking Changes

   * Symbols are no longer derived from names: a :class:`~pyVHDLModel.Symbol.Symbol` (semantics) has a name of any style
     (syntax).

   .. rubric:: Changes

   * :class:`~pyVHDLModel.Name.AllName` is derived from :class:`~pyVHDLModel.Name.SelectedName`.
   * Bumped dependencies.


.. _NEWS/v0.24.1:

Version 0.24.1
==============

.. topic:: :gh:`v0.24.1 - 02.04.2023 <VHDL/pyVHDLModel/releases/v0.24.1>`

   .. rubric:: New Features

   * The Synopsys package ``std_logic_misc`` can be loaded into library ``ieee``:
     :meth:`Ieee.LoadSynopsysPackages() <pyVHDLModel.IEEE.Ieee.LoadSynopsysPackages>`.

   .. rubric:: Changes

   * Bumped dependencies.


.. _NEWS/v0.24.0:

Version 0.24.0
==============

.. topic:: :gh:`v0.24.0 - 27.03.2023 <VHDL/pyVHDLModel/releases/v0.24.0>`

   .. rubric:: New Features

   * The declared items of a package are available by kind, e.g. its types, constants and functions.
   * The Python package distributes a :file:`py.typed` file.

   .. rubric:: Breaking Changes

   * ``SubType`` is renamed to ``Subtype`` and ``SubProgramm`` to ``Subprogram``, also in names of parameters and
     properties.

   .. rubric:: Changes

   * pyTooling 4.0 is required.


.. _NEWS/v0.23.0:

Version 0.23.0
==============

.. topic:: :gh:`v0.23.0 - 05.02.2023 <VHDL/pyVHDLModel/releases/v0.23.0>`

   .. rubric:: New Features

   * A design has a name.
   * Improved toplevel detection; the hierarchy graph has a key ``toplevel``.

   .. rubric:: Documentation

   * Instructions how to use pyVHDLModel with pyGHDL as a parser; first description of the analysis.


.. _NEWS/v0.22.1:

Version 0.22.1
==============

.. topic:: :gh:`v0.22.1 - 11.01.2023 <VHDL/pyVHDLModel/releases/v0.22.1>`

   .. rubric:: Bug Fixes

   * The required version of pyTooling is 2.11.0.


.. _NEWS/v0.22.0:

Version 0.22.0
==============

.. topic:: :gh:`v0.22.0 - 11.01.2023 <VHDL/pyVHDLModel/releases/v0.22.0>`

   .. rubric:: New Features

   * Component instantiations are linked to component declarations and entities, and are part of the dependency graph.
   * Hierarchy graph with toplevel detection (:attr:`Design.TopLevel <pyVHDLModel.Design.TopLevel>`), and compile order
     computation (:meth:`Design.IterateDocumentsInCompileOrder() <pyVHDLModel.Design.IterateDocumentsInCompileOrder>`).
   * Design units with declarations have a :class:`~pyVHDLModel.Namespace.Namespace`.
   * Exceptions with context information, e.g. :exc:`~pyVHDLModel.Exception.LibraryExistsInDesignError`.

   .. rubric:: Breaking Changes

   * The module ``pyVHDLModel.SyntaxModel`` is split into modules like :mod:`pyVHDLModel.DesignUnit` and
     :mod:`pyVHDLModel.Expression` (more than 15): adjust the imports. The modules ``std`` and ``ieee`` are renamed to
     ``STD`` and ``IEEE``.
   * ``NewSymbol`` replaces the old ``Symbol`` and is renamed to ``Symbol``.
   * Mixin classes end in ``Mixin``, e.g. ``MixinBranch`` is renamed to ``BranchMixin``.
   * ``Name.Has_Prefix`` is renamed to ``HasPrefix``.

   .. rubric:: Changes

   * A :exc:`~pyVHDLModel.Exception.VHDLModelException` is raised instead of an :exc:`Exception`.

   .. rubric:: Bug Fixes

   * A name without a prefix is initialized correctly.


.. _NEWS/v0.21.0:

Version 0.21.0
==============

.. topic:: :gh:`v0.21.0 - 05.01.2023 <VHDL/pyVHDLModel/releases/v0.21.0>`

   .. rubric:: New Features

   * Entity instantiations are linked to their entities and are part of the dependency graph.
   * The design offers its graphs, e.g. :attr:`Design.DependencyGraph <pyVHDLModel.Design.DependencyGraph>`, and
     :meth:`Design.AddLibrary() <pyVHDLModel.Design.AddLibrary>`.
   * :meth:`ModelEntity.GetAncestor() <pyVHDLModel.Base.ModelEntity.GetAncestor>` searches the parents for an element of
     a type.

   .. rubric:: Breaking Changes

   * ``Entity.Architectures`` is a dictionary instead of a list.
   * Instantiations take symbols instead of names, e.g. ``entitySymbol`` instead of ``entityName``.
   * The parameter ``range`` is renamed to ``rng``; ``_leftOperand`` and ``_rightOperand`` to ``leftOperand`` and
     ``rightOperand``.

   .. rubric:: Bug Fixes

   * The parent of nested elements was missing in the entire model.

   .. rubric:: Unit Tests

   * Improved code coverage and test cases.


.. _NEWS/2022:

2022
****


.. _NEWS/v0.20.2:

Version 0.20.2
==============

.. topic:: :gh:`v0.20.2 - 30.12.2022 <VHDL/pyVHDLModel/releases/v0.20.2>`

   .. rubric:: Breaking Changes

   * Removed the unused ``...OrSymbol`` union types.

   .. rubric:: Bug Fixes

   * Fixed the indexing of architectures and case generate statements.


.. _NEWS/v0.20.1:

Version 0.20.1
==============

.. topic:: :gh:`v0.20.1 - 30.12.2022 <VHDL/pyVHDLModel/releases/v0.20.1>`

   .. rubric:: New Features

   * Generate branches have the properties :attr:`~pyVHDLModel.Concurrent.GenerateBranch.AlternativeLabel` and
     :attr:`~pyVHDLModel.Concurrent.GenerateBranch.NormalizedAlternativeLabel`.

   .. rubric:: Bug Fixes

   * Fixed wrong or missing parameters in the initializers of block statements, for loops and while loops.


.. _NEWS/v0.20.0:

Version 0.20.0
==============

.. topic:: :gh:`v0.20.0 - 30.12.2022 <VHDL/pyVHDLModel/releases/v0.20.0>`

   .. rubric:: New Features

   * Dependency graph for packages, contexts, and entities.

     * Package graph.

   * Symbols for instantiated entities, components and configurations, e.g.
     :class:`~pyVHDLModel.Symbol.EntityInstantiationSymbol`.
   * The fixed-point and floating-point packages and ``std_logic_textio`` in the library ``ieee``.
   * Normalized labels and identifiers, and the libraries, packages and contexts referenced by a design unit.

   .. rubric:: Breaking Changes

   * ``DesignUnits`` is renamed to ``DesignUnitKind``, ``ComponentSymbol`` to ``ComponentInstantiationSymbol`` and
     ``ConfigurationSymbol`` to ``ConfigurationInstantiationSymbol``.
   * Removed union types like ``EntityOrSymbol``.

   .. rubric:: Bug Fixes

   * References to contexts are handled; the package ``std.standard`` doesn't reference itself.


.. _NEWS/v0.19.0:

Version 0.19.0
==============

.. topic:: :gh:`v0.19.0 - 26.12.2022 <VHDL/pyVHDLModel/releases/v0.19.0>`

   .. rubric:: New Features

   * New -style of symbols merging a ``Name`` and a ``Symbol`` class.
   * References to libraries, packages and contexts.
   * :meth:`~pyVHDLModel.Design.IterateDesignUnits` filters by the kind of design unit.
   * Named entities have a normalized identifier.

   .. rubric:: Breaking Changes

   * ``PossibleReference`` is a flag instead of an integer enumeration: combine values by ``|``.
   * A context takes ``references`` instead of ``libraryReferences`` and ``packageReferences``; a package body takes a
     package symbol instead of an identifier.
   * Symbols of design units and references, e.g. ``EntitySymbol``, are created from an identifier (and a prefix)
     instead of a name.

   .. rubric:: Bug Fixes

   * The initializer of indexed names was missing.


.. _NEWS/v0.18.0:

Version 0.18.0
==============

.. topic:: :gh:`v0.18.0 - 23.12.2022 <VHDL/pyVHDLModel/releases/v0.18.0>`

   .. rubric:: New Features

   * Finding relations between packages and its bodies, entities and its architectures.
   * The predefined libraries ``std`` and ``ieee`` with their packages:
     :meth:`Design.LoadStdLibrary() <pyVHDLModel.Design.LoadStdLibrary>` and
     :meth:`Design.LoadIEEELibrary() <pyVHDLModel.Design.LoadIEEELibrary>`.
   * Iterate all design units of a design or library; a design unit knows its document.
   * A document lists its design units and PSL verification units, modes and properties.

   .. rubric:: Breaking Changes

   * Design units of libraries and documents are dictionaries instead of lists, e.g. ``Library.Entities``.
   * Names, symbols and context items moved from ``pyVHDLModel.SyntaxModel`` to ``pyVHDLModel``.
   * An architecture takes an entity symbol instead of a name. ``LibrarySymbol`` is replaced by
     ``LibraryReferenceSymbol``.


.. _NEWS/v0.17.1:

Version 0.17.1
==============

.. topic:: :gh:`v0.17.1 - 05.12.2022 <VHDL/pyVHDLModel/releases/v0.17.1>`

   .. rubric:: Bug Fixes

   * All parameters ``documentation`` are optional.


.. _NEWS/v0.17.0:

Version 0.17.0
==============

.. topic:: :gh:`v0.17.0 - 03.12.2022 <VHDL/pyVHDLModel/releases/v0.17.0>`

   .. rubric:: Breaking Changes

   * The property ``Identifiers`` returns a tuple instead of a list.
   * Mixin classes end in ``Mixin``: e.g. ``NamedEntity`` is renamed to ``NamedEntityMixin`` and ``LabeledEntity`` to
     ``LabeledEntityMixin``.

   .. rubric:: Documentation

   * New page about subtypes, split from the page about types; new navigation bar; fixed broken references.


.. _NEWS/v0.16.0:

Version 0.16.0
==============

.. topic:: :gh:`v0.16.0 - 29.11.2022 <VHDL/pyVHDLModel/releases/v0.16.0>`

   .. rubric:: Added Documentation Property

   * :gh:`GHDL's <ghdl/ghdl>` is now able to collect and associate (documentation) comments to language
     constructs. This enhancement adds a ``Documentation`` property to many classes similar to a *doc-string* in Python.

   .. rubric:: New Features

   * VHDL-2000 in :class:`~pyVHDLModel.VHDLVersion`.
   * Support for Python 3.11.

   .. rubric:: Changes

   * Bumped dependencies.


.. _NEWS/v0.15.0:

Version 0.15.0
==============

.. topic:: :gh:`v0.15.0 - 22.06.2022 <VHDL/pyVHDLModel/releases/v0.15.0>`

   .. rubric:: New Features

   * Added :class:`~pyVHDLModel.Symbol.VariableSymbol`.
   * VHDL-AMS versions 1999 and 2017 in :class:`~pyVHDLModel.VHDLVersion`, with the properties
     :attr:`~pyVHDLModel.VHDLVersion.IsVHDL` and :attr:`~pyVHDLModel.VHDLVersion.IsAMS`.

   .. rubric:: Bug Fixes

   * Fixed the initialization of design units with a context.


.. _NEWS/v0.14.4:

Version 0.14.4
==============

.. topic:: :gh:`v0.14.4 - 18.06.2022 <VHDL/pyVHDLModel/releases/v0.14.4>`

   .. rubric:: Breaking Changes

   * Python 3.6 is no longer supported.

   .. rubric:: Changes

   * pyTooling 2.1 is required.

   .. rubric:: Documentation

   * Fixed the Python module index.


.. _NEWS/v0.14.3:

Version 0.14.3
==============

.. topic:: :gh:`v0.14.3 - 16.01.2022 <VHDL/pyVHDLModel/releases/v0.14.3>`

   .. rubric:: Changes

   * The comparison operators of :class:`~pyVHDLModel.VHDLVersion` check the type of their operand.
   * Bumped dependencies.


.. _NEWS/2021:

2021
****


.. _NEWS/v0.14.2:

Version 0.14.2
==============

.. topic:: :gh:`v0.14.2 - 26.12.2021 <VHDL/pyVHDLModel/releases/v0.14.2>`

   Maintenance release: pipeline and project settings only.


.. _NEWS/v0.14.1:

Version 0.14.1
==============

.. topic:: :gh:`v0.14.1 - 16.12.2021 <VHDL/pyVHDLModel/releases/v0.14.1>`

   Maintenance release: updated dependencies; the package is built with ``build``.


.. _NEWS/v0.14.0:

Version 0.14.0
==============

.. topic:: :gh:`v0.14.0 - 07.12.2021 <VHDL/pyVHDLModel/releases/v0.14.0>`

   .. rubric:: New Features

   * Support for Python 3.10.

   .. rubric:: Changes

   * :pypi:`pyTooling <pyTooling>` is required; it replaces ``pydecor`` for ``@export`` and provides the packaging
     information.
   * The pipeline is based on :gh:`pyTooling/Actions <pyTooling/Actions>`.

   .. rubric:: Bug Fixes

   * The properties for the generic and port associations of an instantiation weren't implemented.

   .. rubric:: Documentation

   * The coverage report and the static type checking report are part of the documentation; new logo.


.. _NEWS/v0.13.2:

Version 0.13.2
==============

.. topic:: :gh:`v0.13.2 - 29.09.2021 <VHDL/pyVHDLModel/releases/v0.13.2>`

   .. rubric:: Bug Fixes

   * Fixed the value ``Any`` of :class:`~pyVHDLModel.VHDLVersion`.

   .. rubric:: Documentation

   * Logo and banner.


.. _NEWS/v0.13.0:

Version 0.13.0
==============

.. topic:: :gh:`v0.13.0 - 19.09.2021 <VHDL/pyVHDLModel/releases/v0.13.0>`

   .. rubric:: New Features

   * The enumeration :class:`~pyVHDLModel.VHDLVersion` moved from
     :gh:`pyEDAA.ProjectModel <edaa-org/pyEDAA.ProjectModel>` to pyVHDLModel.


.. _NEWS/v0.12.0:

Version 0.12.0
==============

.. topic:: :gh:`v0.12.0 - 27.08.2021 <VHDL/pyVHDLModel/releases/v0.12.0>`

   .. rubric:: New Features

   * Added :class:`~pyVHDLModel.Sequential.NullStatement`.

   .. rubric:: Breaking Changes

   * ``Choises`` is renamed to ``Choices`` (typo).


.. _NEWS/v0.11.5:

Version 0.11.5
==============

.. topic:: :gh:`v0.11.5 - 23.08.2021 <VHDL/pyVHDLModel/releases/v0.11.5>`

   .. rubric:: Bug Fixes

   * The name ``Context`` was used for a class and a type variable; circular dependencies are resolved.


.. _NEWS/v0.11.4:

Version 0.11.4
==============

.. topic:: :gh:`v0.11.4 - 22.08.2021 <VHDL/pyVHDLModel/releases/v0.11.4>`

   The release notes are empty; this entry is derived from the changes.

   .. rubric:: New Features

   * Simple sequential signal assignments, the cases and choices of case statements, and
     :class:`~pyVHDLModel.Name.OpenName`.
   * The message of an assert statement is optional.

   .. rubric:: Breaking Changes

   * ``LibraryStatement`` is renamed to ``LibraryClause`` and ``ContextStatement`` to ``ContextReference``. The context
     items take a list of names.

   .. rubric:: Changes

   * Reworked associations, contexts, wait, report and assert statements.


.. _NEWS/v0.11.3:

Version 0.11.3
==============

.. topic:: :gh:`v0.11.3 - 12.08.2021 <VHDL/pyVHDLModel/releases/v0.11.3>`

   .. rubric:: New Features

   * Selected and conditional signal assignments, waveform elements, and the choices of case generate statements.
   * A library lists its architectures and package bodies, an entity its architectures, and a primary unit knows its
     library.

   .. rubric:: Breaking Changes

   * Declarations with multiple identifiers have a property ``Identifiers`` instead of ``Identifier``.
   * ``BodyItems`` is renamed to ``Statements``. Case generate statements use ``GenerateCase`` instead of
     ``ConcurrentCase``.
   * The base-classes and enumerations moved to ``pyVHDLModel``.

   .. rubric:: Changes

   * Reworked concurrent statements, instantiations, procedure calls and generate statements.


.. _NEWS/v0.11.2:

Version 0.11.2
==============

.. topic:: :gh:`v0.11.2 - 16.07.2021 <VHDL/pyVHDLModel/releases/v0.11.2>`

   .. rubric:: First adoption and enhancements

   * :gh:`GHDL's <ghdl/ghdl>` is the first big adopter with
     `pyGHDL.dom <https://ghdl.github.io/ghdl/pyGHDL/pyGHDL.dom.html>`__
     to generate a network of instantiated classes derived from ``pyVHDLModel``. |br|
     It uses `pyGHDL <https://ghdl.github.io/ghdl/using/pyGHDL/index.html>`__ as a backend (GHDL build as shared object
     and loaded into CPython via C-binding API (``ctypes``).

   .. rubric:: Bug Fixes

   * The direction of a :class:`~pyVHDLModel.Expression.DescendingRangeExpression` was ``to``.

   .. rubric:: Documentation

   * Fixed the example in the README. It's checked with pyGHDL.dom in the pipeline.


.. _NEWS/v0.11.1:

Version 0.11.1
==============

.. topic:: :gh:`v0.11.1 - 30.06.2021 <VHDL/pyVHDLModel/releases/v0.11.1>`

   .. rubric:: New Features

   * Matching relational operators (``?=``, ...) and allocations (``new``).
   * PSL verification units, modes and properties, and the default clock.

   .. rubric:: Breaking Changes

   * ``SubType`` is renamed to ``Subtype``, also in names of symbols, parameters and properties.


.. _NEWS/v0.11.0:

Version 0.11.0
==============

.. topic:: :gh:`v0.11.0 - 29.06.2021 <VHDL/pyVHDLModel/releases/v0.11.0>`

   .. rubric:: New Features

   * Added the enumerations :class:`~pyVHDLModel.Declaration.EntityClass` and
     :class:`~pyVHDLModel.Symbol.PossibleReference`, and :class:`~pyVHDLModel.Type.AnonymousType`.

   .. rubric:: Breaking Changes

   * The enumeration ``Class`` is renamed to ``ObjectClass``, parameters and properties called ``name`` to
     ``identifier``, and ``WithDefaultExpression`` to ``WithDefaultExpressionMixin``.

   .. rubric:: Changes

   * Reworked symbols and the class hierarchy of types.


.. _NEWS/v0.10.5:

Version 0.10.5
==============

.. topic:: :gh:`v0.10.5 - 26.06.2021 <VHDL/pyVHDLModel/releases/v0.10.5>`

   .. rubric:: Breaking Changes

   * ``Object`` is renamed to ``Obj``.

   .. rubric:: Bug Fixes

   * Removed the duplicate class ``RangeExpression``.


.. _NEWS/v0.10.4:

Version 0.10.4
==============

.. topic:: :gh:`v0.10.4 - 25.06.2021 <VHDL/pyVHDLModel/releases/v0.10.4>`

   .. rubric:: New Features

   * Names: simple, indexed, sliced, selected, parenthesis and attribute names, and ``all``.
   * Null literals, attributes and attribute specifications, protected types and their bodies.

   .. rubric:: Breaking Changes

   * ``UseStatement`` is renamed to ``UseClause``.

   .. rubric:: Changes

   * Ranges are binary expressions, split into ascending and descending ranges.


.. _NEWS/v0.10.3:

Version 0.10.3
==============

.. topic:: :gh:`v0.10.3 - 23.06.2021 <VHDL/pyVHDLModel/releases/v0.10.3>`

   .. rubric:: New Features

   * Shared variables; ``Design`` has the methods :meth:`~pyVHDLModel.Design.GetLibrary` and
     :meth:`~pyVHDLModel.Design.AddDocument`.

   .. rubric:: Breaking Changes

   * ``RecordTypeMember`` is renamed to ``RecordTypeElement``, and ``Elements`` of an enumerated type to ``Literals``.
   * ``Design.Libraries`` is a dictionary instead of a list.

   .. rubric:: Bug Fixes

   * Scalar, composite and protected types are derived from ``Type``.


.. _NEWS/v0.10.2:

Version 0.10.2
==============

.. topic:: :gh:`v0.10.2 - 21.06.2021 <VHDL/pyVHDLModel/releases/v0.10.2>`

   .. rubric:: New Features

   * Aliases, components, physical literals, and symbols for indexed objects or function calls.

   .. rubric:: Bug Fixes

   * Negation (``-``) and inverse (``not``) expressions were swapped.


.. _NEWS/v0.10.1:

Version 0.10.1
==============

.. topic:: :gh:`v0.10.1 - 19.06.2021 <VHDL/pyVHDLModel/releases/v0.10.1>`

   .. rubric:: New Features

   * Aggregates and their elements, parenthesis expressions, and symbols for enumeration literals.
   * ``str()`` renders expressions, literals, aggregates and ranges.


.. _NEWS/v0.10.0:

Version 0.10.0
==============

.. topic:: :gh:`v0.10.0 - 17.06.2021 <VHDL/pyVHDLModel/releases/v0.10.0>`

   .. rubric:: New Features

   * Symbols: unresolved names referring to existing model entities.

   .. rubric:: Breaking Changes

   * ``LibraryReference``, ``PackageReference`` and ``ContextReference`` are renamed to ``LibraryStatement``,
     ``UseStatement`` and ``ContextStatement``, ``Expression`` to ``BaseExpression``.


.. _NEWS/v0.9.0:

Version 0.9.0
=============

.. topic:: :gh:`v0.9.0 - 13.06.2021 <VHDL/pyVHDLModel/releases/v0.9.0>`

   .. rubric:: Model and documentation enhancements

   * Made generic, port, and parameter items a subclass of the matching object classes.
   * Added missing object representations for language features.

     * Finalized literals, expressions and types.
     * Added properties to empty placeholder classes.

   * Corrected class hierarchy according to LRM.
   * Enhanced class documentation and cross references.
   * New documentation chapter for literals and expressions.
   * Added inheritance diagrams as overviews to documentation sections.
   * Added condensed code snippets outlining the main interface of a model's object.
   * New Single-File GitHub Action workflow (pipeline) including tests, documentation, packaging and publishing.
   * Added Dependabot configuration file.
   * Removed 2 dependencies to patched Sphinx extensions (now fixed in Sphinx).
   * ...

   .. rubric:: Breaking Changes

   * The mixin classes for statements are renamed, e.g. ``BaseBranch`` to ``MixinBranch`` and ``AssertStatement`` to
     ``MixinAssertStatement``.


.. _NEWS/v0.8.1:

Version 0.8.1
=============

.. topic:: :gh:`v0.8.1 - 09.06.2021 <VHDL/pyVHDLModel/releases/v0.8.1>`

   .. rubric:: Breaking Changes

   * ``Use`` is renamed to ``PackageReference``, and the property ``Uses`` of design units to ``PackageReferences``.

   .. rubric:: Documentation

   * Extended the documentation of design units and enumerations.


.. _NEWS/v0.8.0:

Version 0.8.0
=============

.. topic:: :gh:`v0.8.0 - 03.01.2021 <VHDL/pyVHDLModel/releases/v0.8.0>`

   Includes the changes of the tags v0.7.4 - v0.7.7, which have no release page.

   .. rubric:: New Features

   * Python 3.6 is supported.

   .. rubric:: Breaking Changes

   * The enumeration ``Modes`` is renamed to ``Mode``.

   .. rubric:: Documentation

   * Enhanced class documentation.
   * Dependency check and license clearance. |br|
     See :ref:`DEP` for details.
   * The documentation is licensed under Creative Commons Attribution 4.0 (CC-BY 4.0).

   .. rubric:: Unit Tests

   * Changed test runner to ``pytest``.


.. _NEWS/2020:

2020
****


.. _NEWS/v0.7.3:

Version 0.7.3
=============

.. topic:: :gh:`v0.7.3 - 29.12.2020 <VHDL/pyVHDLModel/releases/v0.7.3>`

   Includes the changes of the tag v0.7.2, which has no release page.

   .. rubric:: New Features

   * Python 3.7 is supported.

   .. rubric:: Breaking Changes

   * ``LabledEntity`` is renamed to ``LabeledEntity`` (typo). A library has a name.

   .. rubric:: Unit Tests

   * Improved unit tests and code coverage.


.. _NEWS/v0.7.1:

Version 0.7.1
=============

.. topic:: :gh:`v0.7.1 - 27.12.2020 <VHDL/pyVHDLModel/releases/v0.7.1>`

   Includes the tag v0.7.0, which has no release page.

   .. rubric:: Split from pyVHDLParser

   * `pyVHDLModel` was split from :gh:`pyVHDLParser <Paebbels/pyVHDLParser>` (v0.6.0) as an independent Python package.
