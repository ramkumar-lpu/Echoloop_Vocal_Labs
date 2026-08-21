import sys
mods = [m for m in sys.modules.keys() if 'backend' in m]
for m in mods:
    del sys.modules[m]

# Import step by step
print("Step 1: importing backend.api.evaluations")
from backend import api
print("Step 2: importing backend.api.evaluations.router")
from backend.api import evaluations
print(f"Router: {evaluations.router}")

print("Step 3: importing backend.main")
from backend.main import app
print(f"App routes ({len(app.routes)}):")
for i, r in enumerate(app.routes):
    if hasattr(r, 'methods') and hasattr(r, 'path'):
        print(f'    {i}: {r.methods} {r.path}')

# Check if evaluation routes are somewhere
all_paths = []
for r in app.routes:
    if hasattr(r, 'methods') and hasattr(r, 'path'):
        all_paths.append(r.path)
print(f'\nAll path values: {all_paths}')