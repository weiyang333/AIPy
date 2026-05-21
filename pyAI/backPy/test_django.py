import sys
print("Python version:", sys.version)
print("Python path:", sys.path)
try:
    import django
    print("Django version:", django.__version__)
except ImportError as e:
    print("Import error:", e)
