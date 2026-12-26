.. _GETTINGSTARTED:

Getting Started
###############

*pyVHDLModel* is a VHDL language model without any parser. There are currently three parsers available that can serve as
a frontend to pyVHDLModel. These parsers can generate a VHDL language model instance from VHDL source files:

* pyVHDLParser (currently broken)
* GHDL
* pyVHDLModelTreesitter (early development)

.. toctree::
   :hidden:

   pyGHDL


.. _GETTINGSTARTED/pyVHDLParser:

pyVHDLParser
************

The pyVHDLParser is a token-stream based parser creating a code document object model (CodeDOM) derived from
pyVHDLModel. Actually, pyVHDLModel was originally part of that parser, until it got refactored into this standalone
package so multiple frontends (parsers) and backends (analysis tools) can use this VHDL language model as a common API.

.. warning:: Currently, pyVHDLParser is not aligned with latest updates in pyVHDLModel.


.. _GETTINGSTARTED/GHDLAsParser:

GHDL as Parser
**************

The free and open-source VHDL-2008 simulator **GHDL** offers a Python binding, so Python code can access ``libghdl``.
This binding layer is exposed in the ``pyGHDL.libghdl`` package. In addition, GHDL offers a ``pyGHDL.dom`` package
implementing derived classes of pyVHDLModel. Each derived class adds translation methods (``.parse(iirNode)``) from
GHDL's internal data structure IIR to the code document object model (CodeDOM) of pyVHDLModel.


.. _GETTINGSTARTED/GHDLAsParser/Installation:

Installation
============

``pyGHDL`` is installed from `PyPI <https://pypi.org/project/pyGHDL/>`__. Its binary packages (wheels) for Windows and
Linux (x86-64) include ``libghdl`` and GHDL's analyzed VHDL libraries (``std``, ``ieee``), so no installation of GHDL is
needed. On Linux, a glibc of version 2.38 or newer is required, e.g. Ubuntu 24.04 or Debian 13. Many Linux distributions
don't allow PIP to install packages into the system's Python installation, so a virtual environment is used.

.. tab-set::

   .. tab-item:: Linux
      :sync: Linux

      .. code-block:: bash

         # Create and activate a virtual environment
         python3 -m venv ghdl-venv
         source ghdl-venv/bin/activate

         # Install pyGHDL with libghdl and pyVHDLModel
         python3 -m pip install pyGHDL

         # Alternatively, install the latest nightly build
         python3 -m pip install --pre pyGHDL

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         # Create and activate a virtual environment
         py -m venv ghdl-venv
         .\ghdl-venv\Scripts\Activate.ps1

         # Install pyGHDL with libghdl and pyVHDLModel
         python -m pip install pyGHDL

         # Alternatively, install the latest nightly build
         python -m pip install --pre pyGHDL

PIP installs ``pyVHDLModel`` as a dependency of ``pyGHDL``. Each ``pyGHDL`` is made for one minor version of
pyVHDLModel, e.g. pyGHDL 6.1.0 requires ``pyVHDLModel ~= 0.44.0``, so the installed version might be older than the
latest pyVHDLModel (:ref:`GETTINGSTARTED/pyGHDL/MatchingVersions`).

.. seealso::

   :ref:`GETTINGSTARTED/pyGHDL`
      Alternatives, e.g. for platforms without a wheel on PyPI (macOS, ARM, MSYS2): GHDL's archives and packages, and
      building from sources.


.. _GETTINGSTARTED/GHDLAsParser/Verification:

Verification
============

The following lines print the versions of ``pyGHDL`` and ``pyVHDLModel`` and which ``libghdl`` is loaded:

.. code-block:: Python

   import pyGHDL, pyVHDLModel
   from pyGHDL.libghdl import libghdl

   print(pyGHDL.__version__, pyVHDLModel.__version__)  # 6.1.0 0.44.0
   print(libghdl)                                      # <CDLL '.../pyGHDL/lib/libghdl-6_1_0.so', ...>

If no matching ``libghdl`` is found, the import raises a ``LibGHDLException`` listing the locations searched.


.. _GETTINGSTARTED/GHDLAsParser/Example:

Example
=======

The following example reads VHDL files and analyzes the design:

.. admonition:: GettingStarted.py

   .. code-block:: Python

      from pathlib import Path
      from pyGHDL.dom.NonStandard import Design, Document

      fileList = (
        ("libStopWatch", Path("Counter.vhdl")),  # a list of 2-element tuples; library name and path to the VHDL file
        ...                                      # just for this example to simply loop all files
      )

      design = Design()
      design.LoadDefaultLibraries()    # loads the predefined libraries std and ieee
      for libName, file in fileList:
        library = design.GetLibrary(libName)
        document = Document(file)
        design.AddDocument(document, library)

      # Analyzing dependencies and computing graphs
      design.Analyze()

      # Accessing the TopLevel
      design.TopLevel

      # Accessing graphs
      design.DependencyGraph
      design.HierarchyGraph
      design.CompileOrderGraph


.. _GETTINGSTARTED/pyVHDLModelTreesitterAsParser:

pyVHDLModelTreesitter as Parser
*******************************

`pyVHDLModelTreesitter <https://gitlab.com/dawalters/pyVHDLModelTreesitter>`__ implements pyVHDLModel's API based on the
grammar `tree-sitter-vhdl <https://github.com/jpt13653903/tree-sitter-vhdl>`__. It's a Python package on
`PyPI <https://pypi.org/project/pyVHDLModelTreesitter/>`__, which doesn't need GHDL.

The project is in early development and implements a part of pyVHDLModel's classes only, see its
`implementation status
<https://gitlab.com/dawalters/pyVHDLModelTreesitter/-/blob/develop/docs/IMPLEMENTATION_STATUS.md>`__.

.. attention::

   pyVHDLModelTreesitter supports pyVHDLModel up to v0.39: release 0.12.1 (30.10.2026, the latest release when checked
   in December 2026) requires ``pyVHDLModel >= 0.38.0, <= 0.39.0`` and ``pyTooling <= 8.19.0``.

   * PIP installs pyVHDLModel 0.39.0, so features of later versions aren't available.
   * It can't be used together with a later version of pyVHDLModel or with a current pyGHDL (e.g. pyGHDL 6.1.0 requires
     ``pyVHDLModel ~= 0.44.0``) in the same Python environment. Use a virtual environment of its own.


.. _GETTINGSTARTED/pyVHDLModelTreesitterAsParser/Installation:

Installation
============

.. tab-set::

   .. tab-item:: Linux/macOS
      :sync: Linux

      .. code-block:: bash

         # Create and activate a virtual environment
         python3 -m venv treesitter-venv
         source treesitter-venv/bin/activate

         # Install pyVHDLModelTreesitter with pyVHDLModel
         python3 -m pip install pyVHDLModelTreesitter

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         # Create and activate a virtual environment
         py -m venv treesitter-venv
         .\treesitter-venv\Scripts\Activate.ps1

         # Install pyVHDLModelTreesitter with pyVHDLModel
         python -m pip install pyVHDLModelTreesitter


.. _GETTINGSTARTED/pyVHDLModelTreesitterAsParser/Example:

Example
=======

The following example parses a VHDL file. The class ``pyVHDLModelTreesitter.Document`` is derived from
:class:`pyVHDLModel.Document`.

.. code-block:: Python

   import pyVHDLModelTreesitter

   document = pyVHDLModelTreesitter.Document.from_file("path/to/file.vhd")
