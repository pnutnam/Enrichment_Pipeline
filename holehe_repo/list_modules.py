import sys
import os
sys.path.append(os.getcwd())
# Mocking trio and httpx if they are not installed? 
# They are likely needed for imports to work if they are imported at top level in core.py.
# core.py imports trio, httpx, etc. So I need to make sure they are installed.
# I'll check if they are installed.

try:
    from holehe.core import import_submodules, get_functions
    modules = import_submodules("holehe.modules")
    websites = get_functions(modules)
    print([w.__name__ for w in websites])
except ImportError as e:
    print(f"ImportError: {e}")
