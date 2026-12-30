import struct
import tempfile
import unittest
from pathlib import Path
import zipfile

from build_release import dll_inventory, verify_x64_pe, verify_bundle, portable_zip, MAIN_DLL


def pe_fixture(path, machine=0x8664):
    # Minimal header fixture for validation tests, not an executable.
    content = bytearray(80)
    content[:2] = b'MZ'
    struct.pack_into('<I', content, 0x3c, 64)
    content[64:68] = b'PE\x00\x00'
    struct.pack_into('<H', content, 68, machine)
    path.write_bytes(content)


class ReleaseBuilderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.dlls = self.root / 'dllfiles'
        self.dlls.mkdir()
        self.bundle = self.root / 'TempMonitor'
        self.bundle.mkdir()

    def sample(self):
        (self.dlls / MAIN_DLL).write_bytes(b'fixture')
        (self.dlls / 'native').mkdir()
        (self.dlls / 'native' / 'companion.dll').write_bytes(b'companion')
        (self.dlls / 'runtime.json').write_text('{}')
        (self.dlls / '.gitkeep').touch()
        return dll_inventory(self.dlls)

    def test_missing_and_empty_main_dll(self):
        with self.assertRaises(ValueError):
            dll_inventory(self.dlls)
        (self.dlls / MAIN_DLL).touch()
        with self.assertRaises(ValueError):
            dll_inventory(self.dlls)

    def test_inventory_preserves_nested_companions(self):
        inventory = self.sample()
        self.assertEqual(inventory, [Path(MAIN_DLL), Path('native/companion.dll'), Path('runtime.json')])
        (self.dlls / 'empty.dll').touch()
        with self.assertRaises(ValueError):
            dll_inventory(self.dlls)

    def test_pe_rejects_non_windows_and_32_bit(self):
        path = self.bundle / 'TempMonitor.exe'
        path.write_bytes(b'not PE')
        with self.assertRaises(ValueError):
            verify_x64_pe(path)
        pe_fixture(path, 0x14c)
        with self.assertRaises(ValueError):
            verify_x64_pe(path)
        pe_fixture(path)
        verify_x64_pe(path)

    def test_bundle_requires_matching_dlls_and_python_runtime(self):
        inventory = self.sample()
        pe_fixture(self.bundle / 'TempMonitor.exe')
        with self.assertRaises(ValueError):
            verify_bundle(self.bundle, self.dlls, inventory)
        for relative in inventory:
            target = self.bundle / '_internal/dllfiles' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((self.dlls / relative).read_bytes())
        with self.assertRaises(ValueError):
            verify_bundle(self.bundle, self.dlls, inventory)
        (self.bundle / '_internal/python312.dll').write_bytes(b'fixture')
        verify_bundle(self.bundle, self.dlls, inventory)
        (self.bundle / '_internal/dllfiles/native/companion.dll').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            verify_bundle(self.bundle, self.dlls, inventory)

    def test_portable_zip_contains_application_folder_and_nested_files(self):
        (self.bundle / 'TempMonitor.exe').write_bytes(b'fixture')
        (self.bundle / '_internal').mkdir()
        (self.bundle / '_internal/runtime.dll').write_bytes(b'fixture')
        destination = self.root / 'portable.zip'
        portable_zip(self.bundle, destination)
        with zipfile.ZipFile(destination) as zipped:
            self.assertIsNone(zipped.testzip())
            self.assertEqual(set(zipped.namelist()), {'TempMonitor/TempMonitor.exe',
                'TempMonitor/_internal/runtime.dll'})
        self.assertFalse(destination.with_suffix('.tmp').exists())
