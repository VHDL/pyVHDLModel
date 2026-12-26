.. _GETTINGSTARTED:

Getting Started
###############

*pyVHDLModel* is a VHDL language model without any parser. There are currently two parsers available that can serve as a
frontend to pyVHDLModel. These parsers can generate a VHDL language model instance from VHDL source files:

* pyVHDLParser (currently broken)
* GHDL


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


.. _GETTINGSTARTED/GHDLAsParser/InstallationAndSetup:

Installation and Setup
======================

To use pyVHDLModel, a tool offering a parser like GHDL is required. Three parts are needed:

* ``pyGHDL`` - GHDL's Python package with the binding (``pyGHDL.libghdl``) and the classes derived from pyVHDLModel
  (``pyGHDL.dom``).
* ``libghdl`` - GHDL's parser and analyzer as a shared library, loaded by ``pyGHDL.libghdl``, together with GHDL's
  analyzed VHDL libraries (``std``, ``ieee``).
* ``pyVHDLModel`` - installed by PIP as a dependency of ``pyGHDL``.

GHDL publishes ``pyGHDL`` as binary packages (wheels) including ``libghdl`` and the VHDL libraries. On platforms with a
wheel on PyPI, ``pip install pyGHDL`` installs all three parts. An installation of GHDL itself is only needed to
simulate or synthesize - or where no wheel is provided.

.. list-table::
   :header-rows: 1
   :widths: 25 40 35

   * - Platform
     - pyGHDL wheel (incl. ``libghdl``)
     - GHDL archive
   * - Windows, x86-64
     - `PyPI <https://pypi.org/project/pyGHDL/>`__, GHDL's release page
     - ``ghdl-mcode-<version>-ucrt64.zip``
   * - Windows, MSYS2 (UCRT64)
     - GHDL's release page
     - MSYS2 package
   * - Linux, x86-64
     - `PyPI <https://pypi.org/project/pyGHDL/>`__, GHDL's release page |br|
       (``manylinux_2_38``: glibc 2.38 or newer)
     - ``ghdl-<backend>-<version>-ubuntu<release>-x86_64.tar.gz``
   * - macOS, Apple Silicon
     - none
     - ``ghdl-<backend>-<version>-macos<release>-aarch64.tar.gz``

GHDL offers multiple backends (code generators). ``libghdl`` is part of the archives of the ``mcode``, ``llvm`` and
``llvm-jit`` backends. If GHDL is used for simulation too, the ``mcode`` backend is preferred, as it's the fastest in
analyzing sources and doesn't write ``*.o`` files to the disk. It generates code for x86 and x86-64 only.

All files are provided on GHDL's release pages:

* `Latest release <https://github.com/ghdl/ghdl/releases/latest>`__
* `Nightly build <https://github.com/ghdl/ghdl/releases/tag/nightly>`__

.. seealso::

   `GHDL's documentation <https://ghdl.github.io/ghdl/getting.html>`__
      Package managers and nightly builds of GHDL.
   `Building GHDL from Sources <https://ghdl.github.io/ghdl/development/building/index.html>`__
      Backends, their requirements and how to build them.


.. _GETTINGSTARTED/GHDLAsParser/InstallationAndSetup/MatchingVersions:

Matching Versions
-----------------

* ``pyGHDL`` only loads the ``libghdl`` of its own version: the version is part of the library's file name, e.g.
  :file:`libghdl-6_1_0.so` for pyGHDL 6.1.0. The wheels contain the matching ``libghdl``. If ``pyGHDL`` is installed
  from sources, use the sources GHDL was built from: a release's tag or the Git hash printed by ``ghdl version hash``.
* Each ``pyGHDL`` is made for one minor version of ``pyVHDLModel``, e.g. pyGHDL 6.1.0 requires
  ``pyVHDLModel ~= 0.44.0``. PIP therefore installs that version, which might be older than the latest pyVHDLModel. A
  nightly build of ``pyGHDL`` follows pyVHDLModel's releases more closely. If pyVHDLModel is updated independently of
  pyGHDL, their versions don't match anymore; ``pip check`` reports such a mismatch.

The required versions of an installed ``pyGHDL`` are listed by:

.. code-block:: Python

   from importlib.metadata import requires

   print(requires("pyGHDL"))  # ['pyVHDLModel~=0.44.0', 'pyTooling[terminal]<11.0,>=10.3.0', ...]


.. _GETTINGSTARTED/GHDLAsParser/InstallationAndSetup/OnWindowsNative:

On Windows - Native
-------------------

Assuming a 64-bit Windows installation and a 64-bit CPython (`python.org <https://www.python.org/downloads/>`__)
installation.

.. rubric:: Installing pyGHDL

.. tab-set::

   .. tab-item:: Release
      :sync: Release

      .. code-block:: powershell

         # Install pyGHDL with libghdl and pyVHDLModel
         pip install pyGHDL

   .. tab-item:: Nightly Build
      :sync: Nightly

      .. code-block:: powershell

         # Install the latest nightly build of pyGHDL with libghdl and pyVHDLModel
         pip install --pre pyGHDL

.. rubric:: Installing GHDL (optional)

Download ``ghdl-mcode-<version>-ucrt64.zip`` from GHDL's release page and unpack its content to e.g.
:file:`C:\\Tools\\GHDL\\<version>` (GHDL installation directory). The ZIP file brings the GHDL synthesis and simulation
tool, :file:`libghdl-<version>.dll` and all DLLs needed from MSYS2, so no further installation is needed.

.. tree::
   :root-icon: 📁
   :node-icon: 📁
   :leaf-icon: 📄
   :icons:     > 📁

   - :file:`C:\\Tools\\GHDL\\<version>`
     - :file:`bin`                     | GHDL's executables and the DLLs they need
       - :file:`ghdl.exe`
     > :file:`include`                 | C header files, e.g. for VPI
     - :file:`lib`                     | shared libraries and the DLLs they need
       - :file:`libghdl-<version>.dll` | shared library loaded by ``pyGHDL``
       > :file:`ghdl`                  | analyzed VHDL libraries (:envvar:`GHDL_PREFIX`)


.. _GETTINGSTARTED/GHDLAsParser/InstallationAndSetup/OnWindowsMSYS2:

On Windows - MSYS2
------------------

Assuming a 64-bit Windows installation and an `MSYS2 <https://www.msys2.org/>`__ installation in :file:`C:\\msys64`.
GHDL is packaged for MSYS2's default environment UCRT64. The environment MINGW64 is
`deprecated by MSYS2 <https://www.msys2.org/docs/environments/>`__ and GHDL isn't provided for it anymore.

.. rubric:: Installing GHDL

Start the UCRT64 environment and use :command:`pacman` to install GHDL.

.. admonition:: Bash

   .. code-block:: bash

      # Update MSYS2 to latest package releases
      pacman -Suyy

      # If the core system was updated, a second run might be required.
      pacman -Suyy

      # Search for available GHDL packages
      pacman -Ss ghdl

      # Install GHDL with mcode backend for UCRT64
      pacman -S mingw-w64-ucrt-x86_64-ghdl-mcode

The package ``mingw-w64-ucrt-x86_64-ghdl-llvm`` provides GHDL with the LLVM backend. MSYS2 packages GHDL's releases;
GHDL's nightly build provides MSYS2 packages (``mingw-w64-ucrt-x86_64-ghdl-<backend>-<version>-1-any.pkg.tar.zst``),
which are installed by ``pacman -U <file>``.

.. rubric:: Installing pyGHDL

MSYS2's Python isn't compatible to wheels made for CPython from `python.org <https://www.python.org/downloads/>`__.
GHDL's release page provides a wheel for MSYS2's current Python version (``<python>``, e.g. ``cp314``).

.. admonition:: Bash

   .. code-block:: bash

      # Install Python and PIP
      pacman -S mingw-w64-ucrt-x86_64-python mingw-w64-ucrt-x86_64-python-pip

      # Create and activate a virtual environment
      python -m venv ghdl-venv
      source ghdl-venv/bin/activate

      # Install pyGHDL from the wheel downloaded from GHDL's release page
      python -m pip install ./pyghdl-<version>-<python>-<python>-mingw_x86_64_ucrt_gnu.whl

If a CPython from python.org is used, install pyGHDL as described in
:ref:`GETTINGSTARTED/GHDLAsParser/InstallationAndSetup/OnWindowsNative`.


.. _GETTINGSTARTED/GHDLAsParser/InstallationAndSetup/OnWindowsFromSources:

On Windows from Sources
-----------------------

Assuming a 64-bit Windows installation, a 64-bit CPython (`python.org <https://www.python.org/downloads/>`__)
installation as well as an `MSYS2 <https://www.msys2.org/>`__ installation in :file:`C:\\msys64`.

.. rubric:: MSYS2 Preparations

Start the UCRT64 environment and then use :command:`pacman` to install build dependencies.

.. admonition:: Bash

   .. code-block:: bash

      # Update MSYS2 to latest package releases
      pacman -Suyy

      # If the core system was updated, a second run might be required.
      pacman -Suyy

      # Install system dependencies
      pacman -S git
      pacman -S make
      pacman -S diffutils

      # Install GHDL build dependencies (GCC with Ada support)
      pacman -S mingw-w64-ucrt-x86_64-gcc-ada

.. rubric:: Building GHDL and libghdl

The next steps will clone GHDL from GitHub, configure the software, build the binaries and install all needed result
files into the installation directory. Without further options, GHDL is configured with the ``mcode`` backend and
``libghdl``.

.. admonition:: Bash

   .. code-block:: bash

      # Clone GHDL repository
      mkdir -p /c/Tools/GHDL
      cd /c/Tools/GHDL
      git clone https://github.com/ghdl/ghdl.git sources

      # Create build directory and configure GHDL
      mkdir -p sources/build
      cd sources/build
      ../configure --prefix=/c/Tools/GHDL/<version>

      # Build GHDL and install to ``prefix``
      make
      make install

      # Copy the DLLs needed by libghdl, so it can be used independently from MSYS2
      cp /ucrt64/bin/libgnat-*.dll       /c/Tools/GHDL/<version>/lib
      cp /ucrt64/bin/libgcc_s_seh-1.dll  /c/Tools/GHDL/<version>/lib
      cp /ucrt64/bin/libwinpthread-1.dll /c/Tools/GHDL/<version>/lib

The directory structure will look like this:

.. tree::
   :root-icon: 📁
   :node-icon: 📁
   :leaf-icon: 📄
   :icons:     > 📁

   - :file:`C:\\Tools`
     - :file:`GHDL`
       - :file:`<version>`                 | installation directory (``--prefix``)
         > :file:`bin`                     | GHDL's executables, e.g. :file:`ghdl.exe`
         > :file:`include`                 | C header files, e.g. for VPI
         - :file:`lib`                     | shared libraries and the copied DLLs
           - :file:`libghdl-<version>.dll` | shared library loaded by ``pyGHDL``
           > :file:`ghdl`                  | analyzed VHDL libraries (:envvar:`GHDL_PREFIX`)
       - :file:`sources`                   | clone of GHDL's Git repository
         > :file:`build`                   | build directory
         > :file:`pyGHDL`                  | sources of the Python package
         > :file:`src`                     | sources of GHDL and ``libghdl``

.. rubric:: Installing pyGHDL

As a final setup step, pyGHDL needs to be installed via PIP by executing some commands in PowerShell. The dependencies
of pyGHDL will take care of installing all necessary requirements like pyVHDLModel. A pyGHDL installed from sources
doesn't contain ``libghdl``, so :envvar:`GHDL_PREFIX` needs to be set - see
:ref:`GETTINGSTARTED/GHDLAsParser/UsingLibghdlWithPython`.

.. admonition:: PowerShell

   .. code-block:: powershell

      cd C:\Tools\GHDL\sources
      pip install .

.. rubric:: Updating GHDL and libghdl

If GHDL gets updated through new commits, start the UCRT64 console and execute these instructions to build a latest
:file:`libghdl-<version>.dll`:

.. admonition:: Bash

   .. code-block:: bash

      # Update Git repository
      cd /c/Tools/GHDL/sources/build
      git pull

      # Recompile GHDL
      make

      # Overwrite file in installation directory
      make install

.. rubric:: Updating pyGHDL

Repeat the installation step of pyGHDL (``pip install .`` in :file:`C:\\Tools\\GHDL\\sources`).


.. _GETTINGSTARTED/GHDLAsParser/InstallationAndSetup/OnLinux:

On Linux
--------

.. rubric:: Installing pyGHDL

The wheels are made for x86-64 and a glibc of version 2.38 or newer, e.g. Ubuntu 24.04 or Debian 13. Many distributions
don't allow PIP to install packages into the system's Python installation, so a virtual environment is used.

.. tab-set::

   .. tab-item:: Release
      :sync: Release

      .. code-block:: bash

         # Create and activate a virtual environment
         python3 -m venv ghdl-venv
         source ghdl-venv/bin/activate

         # Install pyGHDL with libghdl and pyVHDLModel
         python3 -m pip install pyGHDL

   .. tab-item:: Nightly Build
      :sync: Nightly

      .. code-block:: bash

         # Create and activate a virtual environment
         python3 -m venv ghdl-venv
         source ghdl-venv/bin/activate

         # Install the latest nightly build of pyGHDL with libghdl and pyVHDLModel
         python3 -m pip install --pre pyGHDL

.. rubric:: Installing GHDL (optional)

.. tab-set::

   .. tab-item:: Ubuntu Archive
      :sync: Archive

      GHDL's release page provides archives for the latest Ubuntu LTS releases. The packages needed at runtime are
      listed in the archive's file :file:`ubuntu.requirements`.

      .. code-block:: bash

         # Unpack the downloaded archive
         mkdir -p ~/Tools/GHDL
         tar -xzf ghdl-mcode-<version>-ubuntu<release>-x86_64.tar.gz -C ~/Tools/GHDL
         cd ~/Tools/GHDL/ghdl-mcode-<version>-ubuntu<release>-x86_64

         # Install runtime dependencies
         sudo apt-get install $(cat ubuntu.requirements)

         # Add GHDL to PATH
         export PATH="${PWD}/bin:${PATH}"

   .. tab-item:: Debian/Ubuntu Package
      :sync: Debian

      .. code-block:: bash

         sudo apt-get install ghdl

   .. tab-item:: Fedora Package
      :sync: Fedora

      .. code-block:: bash

         sudo dnf install ghdl

.. hint::

   Distributions usually package an older version of GHDL. Its ``libghdl`` isn't found by ``pyGHDL``, as it is installed
   into the distribution's library directory, e.g. :file:`/usr/lib/x86_64-linux-gnu` on Debian. Install the pyGHDL
   wheel, which brings its own ``libghdl``. Arch Linux offers GHDL in the *Arch User Repository* (AUR) only.

.. rubric:: Building from Sources

On other platforms, e.g. a distribution with an older glibc, GHDL and ``libghdl`` are built from sources. The following
steps are explained for Debian and Ubuntu; other distributions need the same tools, e.g. GCC with Ada support (GNAT).

.. admonition:: Bash

   .. code-block:: bash

      # Install build dependencies
      sudo apt-get install git make gcc g++ gnat zlib1g-dev

      # Clone GHDL repository
      mkdir -p ~/Tools/GHDL
      cd ~/Tools/GHDL
      git clone https://github.com/ghdl/ghdl.git sources

      # Create build directory and configure GHDL
      mkdir -p sources/build
      cd sources/build
      ../configure --prefix=${HOME}/Tools/GHDL/<version>

      # Build GHDL and install to ``prefix``
      make
      make install

      # Add GHDL to PATH, so pyGHDL finds libghdl
      export PATH="${HOME}/Tools/GHDL/<version>/bin:${PATH}"

      # Create and activate a virtual environment, then install the matching pyGHDL
      python3 -m venv ~/Tools/GHDL/venv
      source ~/Tools/GHDL/venv/bin/activate
      python3 -m pip install ~/Tools/GHDL/sources

The ``mcode`` backend is only available for x86 and x86-64. On other architectures, e.g. ARM, install LLVM and add
``--with-llvm-config`` when configuring GHDL.

The directory structure will look like this:

.. tree::
   :root-icon: 📁
   :node-icon: 📁
   :leaf-icon: 📄
   :icons:     > 📁

   - :file:`~/Tools/GHDL`
     - :file:`<version>`                | installation directory (``--prefix``)
       > :file:`bin`                    | GHDL's executables, e.g. :file:`ghdl`
       > :file:`include`                | C header files, e.g. for VPI
       - :file:`lib`                    | shared libraries
         - :file:`libghdl-<version>.so` | shared library loaded by ``pyGHDL``
         > :file:`ghdl`                 | analyzed VHDL libraries (:envvar:`GHDL_PREFIX`)
     - :file:`sources`                  | clone of GHDL's Git repository
       > :file:`build`                  | build directory
       > :file:`pyGHDL`                 | sources of the Python package
       > :file:`src`                    | sources of GHDL and ``libghdl``
     > :file:`venv`                     | virtual environment with pyGHDL and pyVHDLModel


.. _GETTINGSTARTED/GHDLAsParser/InstallationAndSetup/OnMacOS:

On macOS
--------

GHDL doesn't provide pyGHDL wheels for macOS. Its release page offers archives for Apple Silicon (``aarch64``) with the
``llvm`` and ``llvm-jit`` backends. These contain ``libghdl``, so only ``pyGHDL`` needs to be installed from sources.
Archives for Intel-based Macs aren't provided anymore; there, GHDL needs to be
`built from sources <https://ghdl.github.io/ghdl/development/building/index.html>`__.

.. attention::

   Homebrew's cask `ghdl <https://formulae.brew.sh/cask/ghdl>`__ is disabled since September 2026, because it fails the
   check of macOS' *Gatekeeper*. For the same reason, macOS might refuse to run the binaries of a downloaded archive.

.. rubric:: Installing GHDL

.. admonition:: Bash

   .. code-block:: bash

      # Unpack the downloaded archive
      mkdir -p ~/Tools/GHDL
      tar -xzf ghdl-llvm-jit-<version>-macos<release>-aarch64.tar.gz -C ~/Tools/GHDL

      # Add GHDL to PATH, so pyGHDL finds libghdl
      export PATH="${HOME}/Tools/GHDL/ghdl-llvm-jit-<version>-macos<release>-aarch64/bin:${PATH}"

The directory structure will look like this:

.. tree::
   :root-icon: 📁
   :node-icon: 📁
   :leaf-icon: 📄
   :icons:     > 📁

   - :file:`~/Tools/GHDL`
     - :file:`<archive>`                   | installation directory (name of the archive)
       > :file:`bin`                       | GHDL's executables, e.g. :file:`ghdl`
       > :file:`include`                   | C header files, e.g. for VPI
       - :file:`lib`                       | shared libraries
         - :file:`libghdl-<version>.dylib` | shared library loaded by ``pyGHDL``
         > :file:`ghdl`                    | analyzed VHDL libraries (:envvar:`GHDL_PREFIX`)

.. rubric:: Installing pyGHDL

pyGHDL is installed from GHDL's Git repository, using the commit GHDL was built from.

.. admonition:: Bash

   .. code-block:: bash

      # Create and activate a virtual environment
      python3 -m venv ~/Tools/GHDL/venv
      source ~/Tools/GHDL/venv/bin/activate

      # Install pyGHDL matching the installed GHDL
      python3 -m pip install "git+https://github.com/ghdl/ghdl.git@$(ghdl version hash)"


.. _GETTINGSTARTED/GHDLAsParser/InstallationAndSetup/VerifyingTheInstallation:

Verifying the Installation
--------------------------

If GHDL is installed, it prints its version, the Git hash it was built from and its backend:

.. code-block:: bash

   ghdl --version
   ghdl version hash

The following lines print the versions of ``pyGHDL`` and ``pyVHDLModel`` and which ``libghdl`` is loaded:

.. code-block:: Python

   import pyGHDL, pyVHDLModel
   from pyGHDL.libghdl import libghdl

   print(pyGHDL.__version__, pyVHDLModel.__version__)  # 6.1.0 0.44.0
   print(libghdl)                                      # <CDLL '.../pyGHDL/lib/libghdl-6_1_0.so', ...>

If no matching ``libghdl`` is found, the import raises a ``LibGHDLException`` listing the locations searched.


.. _GETTINGSTARTED/GHDLAsParser/UsingLibghdlWithPython:

Using libghdl with Python
=========================

``pyGHDL.libghdl`` searches :file:`libghdl-<version>` in this order:

1. next to the directory given by environment variable :envvar:`GHDL_PREFIX`,
2. relative to the :program:`ghdl` executable given by environment variable ``GHDL``, or to its directory given by
   ``VUNIT_GHDL_PATH``,
3. in the installed ``pyGHDL`` package (wheels),
4. relative to the :program:`ghdl` executable found in :envvar:`PATH`.

So a wheel needs no environment variable, and neither does a pyGHDL installed from sources, if the matching GHDL is in
:envvar:`PATH`. Otherwise, set :envvar:`GHDL_PREFIX` to the directory :file:`lib/ghdl` in GHDL's installation directory:

.. tab-set::

   .. tab-item:: Linux/macOS
      :sync: Linux

      .. code-block:: bash

         export GHDL_PREFIX=${HOME}/Tools/GHDL/<version>/lib/ghdl

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         $env:GHDL_PREFIX = "C:\Tools\GHDL\<version>\lib\ghdl"

.. attention::

   ``libghdl`` reads the VHDL libraries ``std`` and ``ieee`` from the directory given by :envvar:`GHDL_PREFIX`, also if
   ``libghdl`` itself is loaded from a wheel. Don't set the variable to a GHDL installation of another version.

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
