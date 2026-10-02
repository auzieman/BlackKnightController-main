"""Regression coverage for rejected Swarm updates preserving the current service."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

class RolloutTests(unittest.TestCase):
    def test_rejected_update_does_not_roll_back_previous_success(self):
        source = Path(__file__).resolve().parents[1] / 'pipelines/lab-kubernetes-inventory'
        spec = {'Spec': {'TaskTemplate': {'ContainerSpec': {'Configs': [
            {'ConfigID': 'opaque-id', 'ConfigName': 'previous-working-adapter',
             'File': {'Name': '/app/services/kubernetes_inventory.py'}}
        ]}}}}
        calls = []
        def fake_run(args, **kwargs):
            calls.append(args)
            data = b''
            if args[1:3] == ['service', 'inspect']:
                data = json.dumps([spec]).encode()
            elif args[1:3] == ['ps', '-q']:
                data = b'web-task\n'
            elif args[1] == 'exec' and 'cat' in args:
                data = {
                    '/app/services/resource_graph.py': b'def build():\n    resources_by_kind = defaultdict(list)\n',
                    '/app/routes/beta_ui.py': b'def render():\n    elements = _beta_graph_elements(cytoscape_elements_from_resource_graph(graph), fabric_cards, pipeline_cards)\n',
                    '/app/static/beta/beta.js': b'(function () {\n})();\n'
                }[args[-1]]
            elif args[1:3] == ['service', 'update']:
                return subprocess.CompletedProcess(args, 1, b'', b'update rejected')
            return subprocess.CompletedProcess(args, 0, data, b'')
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            shutil.copyfile(source/'scripts/enable.py', base/'enable.py')
            shutil.copyfile(source/'assets/kubernetes_inventory.py', base/'kubernetes_inventory.py')
            shutil.copyfile(source/'assets/graph-inventory.js', base/'graph-inventory.js')
            with patch('subprocess.run', side_effect=fake_run):
                with self.assertRaisesRegex(RuntimeError, 'update rejected'):
                    runpy.run_path(str(base/'enable.py'), run_name='__main__')
        update = next(c for c in calls if c[1:3] == ['service', 'update'])
        self.assertEqual(update[update.index('--config-rm')+1], 'previous-working-adapter')
        self.assertFalse(any(c[1:3] == ['service', 'rollback'] for c in calls))
