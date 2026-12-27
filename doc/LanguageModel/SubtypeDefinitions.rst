.. _VHDLMODEL/SubtypeDeclarations:

Subtype Declarations
####################

VHDL has subtypes to constrain types.

.. contents:: Table of Content
   :local:

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Type.Subtype
   :parts: 1

A subtype declaration (``subtype nibble is integer range 0 to 15;``, IEEE Std 1076-2008, 6.3) names a subtype
indication (:attr:`~pyVHDLModel.Type.Subtype.Type`): a type mark, optionally with a resolution indication and a
constraint. The subtype indication is a symbol (:class:`~pyVHDLModel.Symbol.SubtypeSymbol`), as in an object or
interface declaration: a :class:`~pyVHDLModel.Symbol.SimpleSubtypeSymbol` for a type mark alone, a constrained subtype
symbol for a range, index or record constraint (e.g. :class:`~pyVHDLModel.Symbol.ConstrainedScalarSubtypeSymbol`).

:attr:`~pyVHDLModel.Type.Subtype.Range` returns the range constraint,
:attr:`~pyVHDLModel.Type.Subtype.ResolutionFunction` the function a resolution function name references
(``subtype wired is resolved std_ulogic;``). When the analysis resolved the type mark
(:ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks`), :attr:`~pyVHDLModel.Type.Subtype.BaseType` returns the base type,
else ``None``.

**Condensed definition of class** :class:`~pyVHDLModel.Type.Subtype`:

.. condensed-class:: pyVHDLModel.Type.Subtype
