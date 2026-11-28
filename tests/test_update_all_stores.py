import unittest
import os
import json
import hashlib
import importlib.util

class TestUpdateAllStores(unittest.TestCase):
    def get_content_hashes(self):
        hashes = {}
        for root, _, files in os.walk('content'):
            for f in files:
                path = os.path.join(root, f)
                with open(path, 'rb') as file:
                    hashes[path] = hashlib.md5(file.read()).hexdigest()
        return hashes

    def test_reproducibility(self):
        # Import the script
        spec = importlib.util.spec_from_file_location("update_all_stores", "scripts/update_all_stores.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        
        qs1, ex1 = mod.build()
        c_qs1 = mod.build_classic()
        
        qs2, ex2 = mod.build()
        c_qs2 = mod.build_classic()
        
        self.assertEqual(json.dumps(qs1, sort_keys=True), json.dumps(qs2, sort_keys=True))
        self.assertEqual(json.dumps(ex1, sort_keys=True), json.dumps(ex2, sort_keys=True))
        self.assertEqual(json.dumps(c_qs1, sort_keys=True), json.dumps(c_qs2, sort_keys=True))

    def test_content_unmodified(self):
        hashes_before = self.get_content_hashes()
        
        spec = importlib.util.spec_from_file_location("update_all_stores", "scripts/update_all_stores.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        
        qs, ex = mod.build()
        c_qs = mod.build_classic()
        
        hashes_after = self.get_content_hashes()
        self.assertEqual(hashes_before, hashes_after)

if __name__ == '__main__':
    unittest.main()
