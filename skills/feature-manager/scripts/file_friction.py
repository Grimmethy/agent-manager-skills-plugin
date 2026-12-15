#!/usr/bin/env python3
"""File friction tasks. The one script is in the friction-report skill; this path only runs it (same arguments)."""
import os
import runpy

runpy.run_path(os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', 'friction-report', 'scripts', 'file_friction.py'), run_name='__main__')
