import ast
import importlib
import unittest
from pathlib import Path


MODEL_ROOT = Path(__file__).resolve().parents[1] / 'Modelos'


class ArchitectureTests(unittest.TestCase):
    def test_each_domain_class_has_its_own_module(self):
        classes = []
        for path in MODEL_ROOT.rglob('*.py'):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            definitions = [node for node in tree.body if isinstance(node, ast.ClassDef)]
            self.assertLessEqual(len(definitions), 1, str(path))
            for node in definitions:
                classes.append(node.name)
                module = '.'.join(path.relative_to(MODEL_ROOT.parent).with_suffix('').parts)
                self.assertTrue(hasattr(importlib.import_module(module), node.name))
        self.assertEqual(len(classes), 39)
        self.assertEqual(len(set(classes)), 39)

    def test_domain_does_not_depend_on_outer_layers(self):
        forbidden = {'Business', 'Vista', 'Persistencia', 'pygame', 'networkx'}
        for path in MODEL_ROOT.rglob('*.py'):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split('.')[0], forbidden, str(path))
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split('.')[0], forbidden, str(path))

    def test_internal_runtime_imports_have_no_cycles(self):
        dependencies = {}
        for path in MODEL_ROOT.rglob('*.py'):
            if path.name == '__init__.py':
                continue
            module = '.'.join(path.relative_to(MODEL_ROOT.parent).with_suffix('').parts)
            tree = ast.parse(path.read_text(encoding='utf-8'))
            dependencies[module] = {
                node.module for node in tree.body
                if isinstance(node, ast.ImportFrom)
                and node.module and node.module.startswith('Modelos.')
            }
        visited = set()
        active = set()

        def visit(module):
            self.assertNotIn(module, active, f'Circular runtime dependency: {module}')
            if module in visited:
                return
            active.add(module)
            for dependency in dependencies.get(module, set()):
                self.assertIn(dependency, dependencies)
                visit(dependency)
            active.remove(module)
            visited.add(module)

        for module in dependencies:
            visit(module)


if __name__ == '__main__':
    unittest.main()
