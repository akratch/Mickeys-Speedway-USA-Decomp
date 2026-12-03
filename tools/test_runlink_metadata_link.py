#!/usr/bin/env python3
"""Narrow fixed-layout script, wrapper, and provenance refusal regressions."""
import json
from pathlib import Path
from types import SimpleNamespace
import subprocess
import tempfile
import unittest
from unittest import mock

import runlink_metadata_link as link
import proof_provenance as pp
import function_preflight as fp
from test_runlink_pack import words


class MetadataLinkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.names = sorted(link.TOP | {"overlays/o001/overlay_001_reloc1.bin"})

    def script(self, names=None):
        return ('SECTIONS {\n .code : { build/src/real.c.o(.text); }\n' +
                ''.join(f'  build/assets/{n}.o(.data);\n' for n in (names or self.names)) +
                '  build/assets/real_data.bin.o(.data);\n}\n')

    def test_mapping_changes_only_each_expected_metadata_selector(self):
        source = self.script()
        actual = link.mapped_script(source, self.names)
        for name in self.names:
            actual = actual.replace(f'build/runlink/generated/{name}.o', f'build/assets/{name}.o')
        self.assertEqual(actual, source)
        self.assertIn('build/src/real.c.o(.text)', actual)
        self.assertIn('build/assets/real_data.bin.o(.data)', actual)

    def test_missing_duplicate_wrong_section_or_extra_metadata_refuses(self):
        source = self.script()
        old = 'build/assets/main_reloc_table.bin.o'
        cases = [source.replace(old, 'build/assets/missing.bin.o'),
                 source + f'  {old}(.data);\n', source.replace(old+'(.data)', old+'(.text)'),
                 source + '  build/assets/overlays/o002/overlay_002_reloc2.bin.o(.data);\n']
        for text in cases:
            with self.subTest(text=text), self.assertRaises(link.MetadataLinkError):
                link.mapped_script(text, self.names)

    def test_subalignment_requires_the_recorded_elf_map_and_script(self):
        for final in (False, True):
            with self.subTest(final=final):
                elf = 'build/mickey.us.elf' if final else link.BOOT_ELF
                mapping = 'build/mickey.us.map' if final else link.BOOT_MAP
                log = self.root / (link.FINAL_LOG if final else link.BOOT_LOG)
                script = self.root / (link.FINAL_SCRIPT if final else 'mickey.us.ld')
                log.parent.mkdir(parents=True, exist_ok=True)
                command = (f'command: tools/link_diagnose.sh tools/binutils/mips64-elf-ld '
                           f'-T {script.relative_to(self.root)} -T undefined_funcs_auto.us.txt '
                           '-T undefined_syms_auto.us.txt -T libultra_undefined_syms.us.txt '
                           f'-T overlay_undefined_syms.us.txt -Map {mapping} --no-check-sections -o {elf}\n')
                body = ' .overlay_003 0xF0000000 : AT(overlay_003_ROM_START) SUBALIGN(4)\n'
                bss = ' .overlay_003_bss (NOLOAD) : SUBALIGN(8)\n'
                script.write_text(body + bss)
                files = (script, self.root/elf, self.root/mapping)
                for path in files[1:]:
                    path.write_bytes(path.name.encode())

                def layout_record():
                    return link.LINK_LAYOUT_PREFIX + ' '.join(map(link.digest, files)) + '\n'

                log.write_text(command + layout_record())
                result, held = link.linked_overlay_subalignments(self.root, *files[1:])
                self.assertEqual(result, {'.overlay_003': 4, '.overlay_003_bss': 8})
                self.assertEqual(held, {path.resolve(): link.digest(path) for path in (*files, log)})
                self.assertEqual(link.linked_overlay_subalignments(self.root, self.root/elf, log), ({}, {}))

                for path in files:
                    original = path.read_bytes()
                    path.write_bytes(original + b' changed')
                    with self.assertRaisesRegex(link.MetadataLinkError, 'missing or stale'):
                        link.linked_overlay_subalignments(self.root, *files[1:])
                    path.write_bytes(original)
                log.write_text(command)
                with self.assertRaisesRegex(link.MetadataLinkError, 'missing or stale'):
                    link.linked_overlay_subalignments(self.root, *files[1:])
                log.write_text(command.replace(' --no-check-sections', '') + layout_record())
                with self.assertRaisesRegex(link.MetadataLinkError, 'unbound ordinary'):
                    link.linked_overlay_subalignments(self.root, *files[1:])
                for malformed in (body + body, body.replace('SUBALIGN(4)', 'SUBALIGN(3)')):
                    script.write_text(malformed)
                    log.write_text(command + layout_record())
                    with self.assertRaises(link.MetadataLinkError):
                        link.linked_overlay_subalignments(self.root, *files[1:])

    def test_binary_wrapper_preserves_payload_and_all_symbol_names(self):
        tool = link.REPO / 'tools/binutils/mips64-elf-objcopy'
        if not tool.is_file():
            self.skipTest('configured binutils not installed')
        directory = self.root / 'tools/binutils'; directory.mkdir(parents=True)
        (directory / tool.name).symlink_to(tool)
        name = 'overlays/o001/overlay_001_reloc1.bin'
        data = words(0x12, 0x34, 0x56, 0x78)
        for prefix in ('assets', link.META):
            p = self.root / prefix / name;p.parent.mkdir(parents=True, exist_ok=True);p.write_bytes(data)
        old = self.root / ('build/assets/' + name + '.o');old.parent.mkdir(parents=True)
        subprocess.run([str(tool), '-I', 'binary', '-O', 'elf32-bigmips', '-B', 'mips',
                        'assets/'+name, str(old)], cwd=self.root, check=True)
        link.wrapper(self.root, name)
        new = self.root / ('build/runlink/generated/' + name + '.o')
        self.assertEqual(old.read_bytes(), new.read_bytes())

    def manifest(self):
        for name in (link.BOOT_ELF, link.BOOT_MAP):
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'fixture')
        for name in ('tools/runlink_pack.py', 'tools/overlay_tables.py', 'tools/trap_names.py', 'tools/runlink_metadata_link.py'):
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((link.REPO/name).read_bytes())
        files={}
        for name in self.names:
            p=self.root/link.META/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'table')
            files[name]={'size':5,'sha256':link.digest(p)}
        ledger=self.root/link.META/'borrowing.json'
        ledger.write_text(json.dumps({'totals':{'borrowed_records':1},'borrowed':{'placeholder':{'count':1}}}))
        canonical=self.root/'config/runlink-residuals.us.json';canonical.parent.mkdir(parents=True);canonical.write_bytes(ledger.read_bytes())
        return {'schema':'mickey-generated-metadata-v1',
                'proof':{'raw_equal':True,'raw_differing_bytes':0,'differences':0,'source_only':False,'relayout':False},
                'inputs':{name:{'size':7,'sha256':link.digest(self.root/name)} for name in (link.BOOT_ELF,link.BOOT_MAP)},
                'implementation':{name:link.digest(self.root/name) for name in ('tools/runlink_pack.py','tools/overlay_tables.py','tools/trap_names.py')},
                'files':files,'metadata_files':len(files),
                'borrowing':{'path':'borrowing.json','sha256':link.digest(ledger),'borrowed_records':1,'entries_by_kind':{'placeholder':1}}}

    def test_manifest_requires_bootstrap_and_actual_hashes(self):
        original=self.manifest();marker=self.root/link.MANIFEST
        marker.write_text(json.dumps(original))
        self.assertEqual(link.validate_manifest(self.root),original)
        for mutate in ('canonical','payload','input','implementation','borrowing'):
            with self.subTest(mutate=mutate):
                m=json.loads(json.dumps(original))
                if mutate=='canonical':m['inputs']['build/mickey.us.elf']=m['inputs'].pop(link.BOOT_ELF)
                elif mutate=='payload':m['files'][self.names[0]]['sha256']='bad'
                elif mutate=='input':m['inputs'][link.BOOT_ELF]['sha256']='bad'
                elif mutate=='implementation':m['implementation']['tools/runlink_pack.py']='bad'
                else:m['borrowing']['sha256']='bad'
                marker.write_text(json.dumps(m))
                with self.assertRaises(link.MetadataLinkError):link.validate_manifest(self.root)

    def test_a_foreign_producer_cannot_authenticate_itself_with_a_hash(self):
        m=self.manifest();path=self.root/'tools/runlink_pack.py'
        path.write_bytes(path.read_bytes()+b'\n# different producer\n')
        m['implementation']['tools/runlink_pack.py']=link.digest(path)
        (self.root/link.MANIFEST).write_text(json.dumps(m))
        with self.assertRaisesRegex(link.MetadataLinkError,'differs from the loaded'):
            link.validate_manifest(self.root)

    def test_provenance_snapshots_missing_fixed_artifacts_and_new_payloads(self):
        (self.root/'Makefile').write_text(link.MARKER+' build/runlink/metadata/manifest.json\n')
        paths=link.provenance_paths(self.root)
        self.assertIn(self.root/link.FINAL_PROOF,paths)
        self.assertIn(self.root/link.RECEIPT,paths)
        m=self.manifest();(self.root/link.MANIFEST).write_text(json.dumps(m))
        paths=link.provenance_paths(self.root)
        self.assertIn(self.root/link.META/self.names[0],paths)
        self.assertIn(self.root/('build/runlink/generated/'+self.names[0]+'.o'),paths)
        self.assertIn(self.root/link.BOOT_ELF,paths)

    def test_mutation_during_link_proof_is_refused(self):
        for change in ('bootstrap', 'final', 'map', 'log', 'prepared', 'manifest'):
            with self.subTest(change=change):
                paths={self.root/n for n in (link.BOOT_ELF, 'build/mickey.us.elf',
                    'build/mickey.us.map', link.RECEIPT, link.BOOT_LOG, link.FINAL_LOG)}
                for path in paths:
                    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'same')
                manifest={'files':{n:{'size':4} for n in self.names},
                          'inputs':{link.BOOT_ELF:{'sha256':link.digest(self.root/link.BOOT_ELF)}}}
                if change=='manifest':manifest['inputs'][link.BOOT_ELF]['sha256']='wrong'
                rows=[SimpleNamespace(file='build/runlink/generated/'+n+'.o',insec='.data',size=4)
                      for n in self.names]
                def read_map(path):
                    if change=='map':path.write_bytes(b'replaced')
                    return rows
                def read_elf(path):
                    data=path.read_bytes()
                    if path==self.root/'build/mickey.us.elf':
                        target={'bootstrap':self.root/link.BOOT_ELF,'final':path,
                                'log':self.root/link.FINAL_LOG,'prepared':self.root/link.RECEIPT}.get(change)
                        if target is not None:target.write_bytes(b'replaced')
                    return SimpleNamespace(data=data,sections=[],symbols=[])
                with mock.patch.object(link,'provenance_paths',return_value=paths), \
                        mock.patch.object(link,'check_prepared',return_value=(manifest,{'borrowed_records':1},mock.Mock())), \
                        mock.patch.object(link,'link_command',return_value=['ld']), \
                        mock.patch.object(link.rp,'parse_map',side_effect=read_map), \
                        mock.patch.object(link.rp,'Elf',side_effect=read_elf):
                    with self.assertRaisesRegex(link.MetadataLinkError,'changed during proof'):
                        link.prove(self.root)

    def test_encoded_role_final_refusal_precedes_proof_publication(self):
        paths={self.root/n for n in (link.BOOT_ELF, 'build/mickey.us.elf',
            'build/mickey.us.map', link.RECEIPT, link.BOOT_LOG, link.FINAL_LOG)}
        for path in paths:
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'same')
        manifest={'files':{n:{'size':4} for n in self.names},
                  'inputs':{link.BOOT_ELF:{'sha256':link.digest(self.root/link.BOOT_ELF)}}}
        rows=[SimpleNamespace(file='build/runlink/generated/'+n+'.o',insec='.data',size=4)
              for n in self.names]
        with mock.patch.object(link,'provenance_paths',return_value=paths), \
                mock.patch.object(link,'check_prepared',return_value=(manifest,{'borrowed_records':1},mock.Mock())), \
                mock.patch.object(link,'link_command',return_value=['ld']), \
                mock.patch.object(link.rp,'parse_map',return_value=rows), \
                mock.patch.object(link.rp,'Elf',return_value=SimpleNamespace(data=b'same',sections=[],symbols=[])), \
                mock.patch.object(pp,'canonical_encoded_word_readback',side_effect=pp.MetadataProofError('owner/expression changed')) as check:
            with self.assertRaisesRegex(link.MetadataLinkError,'encoded-address final readback'):
                link.prove(self.root)
            check.assert_called_once_with(self.root)
            self.assertFalse((self.root/link.FINAL_PROOF).exists())

    def test_provenance_returns_the_validated_snapshot_without_rehashing(self):
        path=self.root/'input';path.write_bytes(b'changed after validation')
        with mock.patch.object(link,'enabled',return_value=True), \
                mock.patch.object(link,'_prove',return_value=({}, {path:'validated digest'}, mock.Mock())):
            self.assertEqual(link.provenance_context(self.root),{'input':'validated digest'})

    def test_provenance_observation_reuses_readback_and_rejects_changed_inputs(self):
        paths = {self.root / name for name in (
            link.BOOT_ELF, 'build/mickey.us.elf', 'build/mickey.us.map',
            link.RECEIPT, link.BOOT_LOG, link.FINAL_LOG,
        )}
        for path in paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'fixture')
        manifest = {
            'files': {name: {'size': 4} for name in self.names},
            'inputs': {link.BOOT_ELF: {'sha256': link.digest(self.root / link.BOOT_ELF)}},
        }
        rows = [SimpleNamespace(file='build/runlink/generated/' + name + '.o', insec='.data', size=4)
                for name in self.names]
        source = self.root / 'src/overlays/o075/unit.c'
        source.parent.mkdir(parents=True)
        source.write_text('void entry(void) {}\n')
        registry = self.root / 'config/runlink-edited.us.json'
        registry.parent.mkdir()
        registry.write_text(json.dumps({
            'schema': 'mickey-source-module-abi-v1', 'default_selected': [75],
            'compatibility': {'exports': [], 'entries': []},
            'modules': [{'module': 75, 'source': 'src/overlays/o075/unit.c', 'build': 'registered',
                         'exports': [{'row': 0, 'name': 'entry', 'kind': 'function'}],
                         'entries': {'init': 'entry', 'resume': None}}],
        }))
        projection, _ = link.registry_projection(self.root)
        (self.root / 'config/runlink-ort.us.txt').write_text(projection)
        abi_current = link.canonical_registry_current(self.root)
        paths.add(source)
        check_encoded = mock.Mock()
        with mock.patch.object(link, 'enabled', return_value=True), \
                mock.patch.object(link, 'provenance_paths', return_value=paths), \
                mock.patch.object(link, 'check_prepared', return_value=(manifest, {'borrowed_records': 1}, abi_current)), \
                mock.patch.object(link, 'link_command', return_value=['ld']), \
                mock.patch.object(link.rp, 'parse_map', return_value=rows), \
                mock.patch.object(link.rp, 'Elf', return_value=SimpleNamespace(data=b'fixture', sections=[], symbols=[])), \
                mock.patch.object(pp, 'canonical_encoded_word_readback', return_value=check_encoded) as readback:
            link.prove(self.root)
            context, require_current = pp.generated_metadata_observation(self.root)
            require_current()
            self.assertEqual(context[link.BOOT_ELF], link.digest(self.root / link.BOOT_ELF))
            self.assertEqual(readback.call_count, 2)  # Publication and one read-only observation.
            self.assertEqual(check_encoded.call_count, 3)

            check_encoded.side_effect = pp.MetadataProofError('held encoded inputs changed')
            with self.assertRaisesRegex(pp.MetadataProofError, 'held encoded inputs changed'):
                require_current()
            check_encoded.side_effect = None

            paths.add(self.root / 'new-input')
            with self.assertRaisesRegex(pp.MetadataProofError, 'metadata link inputs changed'):
                require_current()
            paths.remove(self.root / 'new-input')

            original = source.stat()
            moved_directory = source.parent.with_name('moved')
            source.parent.rename(moved_directory)
            source.parent.symlink_to(moved_directory, target_is_directory=True)
            self.assertEqual(source.stat().st_ino, original.st_ino)
            self.assertEqual(source.stat().st_ctime_ns, original.st_ctime_ns)
            with self.assertRaisesRegex(pp.MetadataProofError, 'symlink'):
                require_current()
            source.parent.unlink()
            moved_directory.rename(source.parent)

            target = self.root / 'build/mickey.us.elf'
            target.unlink()
            target.write_bytes(b'fixture')
            with self.assertRaisesRegex(pp.MetadataProofError, 'metadata link inputs changed'):
                require_current()
            self.assertEqual(readback.call_count, 2)

    def test_released_metadata_observation_uses_the_proof_error_contract(self):
        from proof_artifacts import CaptureArtifacts

        artifacts = CaptureArtifacts()
        with mock.patch.object(link, 'provenance_observation', return_value=({}, artifacts.require_open)):
            _, require_current = pp.generated_metadata_observation(self.root)
        require_current()
        artifacts.close()
        with self.assertRaisesRegex(pp.MetadataProofError, 'proof capture has been released'):
            require_current()

    def test_freshness_hash_failure_cannot_be_hidden_by_make_question_success(self):
        target=self.root/'target.elf';target.write_bytes(b'fixture')
        with mock.patch.object(fp,'TARGET_ELF',target), mock.patch.object(fp,'REPO',self.root), \
                mock.patch.object(pp,'generated_metadata_observation',side_effect=pp.MetadataProofError('tampered')), \
                mock.patch.object(fp,'_run') as query:
            with self.assertRaisesRegex(fp.StaleEvidenceError,'tampered'):
                fp._require_fresh_target(target,label='canonical',non_matching=False,build_logic_inputs=())
            query.assert_not_called()


class AuthoredRegistryTests(unittest.TestCase):
    def setUp(self):
        import copy
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = self.root/'src/overlays/o075/unit.c'; source.parent.mkdir(parents=True)
        source.write_text('void entry(void) {}\n')
        self.document = {'schema': 'mickey-source-module-abi-v1', 'default_selected': [75],
            'compatibility': {'exports': [{'row': 0, 'name': 'resident'}],
                              'entries': [{'module': 3, 'role': 'resume', 'name': 'compatResume'}]},
            'modules': [{'module': 75, 'source': 'src/overlays/o075/unit.c', 'build': 'registered',
                         'exports': [{'row': 1, 'name': 'entry', 'kind': 'function'}],
                         'entries': {'init': 'entry', 'resume': None}}]}
        self.path = self.root/'config/runlink-edited.us.json'; self.path.parent.mkdir()
        self.write(self.document)
    def write(self, document):
        self.path.write_text(json.dumps(document))
    def test_vector_source_copy_and_cpp_stdout_are_observations_not_late_hashes(self):
        import contextlib
        import compile_recipe as batch
        from test_runlink_pack import EditedInputGroupTests
        original=EditedInputGroupTests().fixture()[0][0].data
        write=link.write_changed
        directory=self.root/'capture';directory.mkdir()
        args=['-G','0','-o','unused.o','src/overlays/o075/unit.c']
        def command(argv,**kwargs):
            if '-E' in argv:return SimpleNamespace(returncode=0,stdout=b'void entry(void) {}\n',stderr=b'')
            if '-o' in argv:
                payload=bytearray(original)
                if fault=='original-flags':payload[39]^=4
                if fault=='original-options':
                    # Rename the same-size nonALLOC string table as an unsupported
                    # options observation; the mocked static step then strips it.
                    image=link.rp.Elf('fixture',bytes(payload));section=image.section('.shstrtab')
                    names=image.section('.shstrtab');at=names['offset']+link.rp.u32(payload,link.rp.u32(payload,32)+40*section['index'])
                    payload[at:at+9]=b'.options\0'
                (self.root/argv[argv.index('-o')+1]).write_bytes(payload)
            if 'tools/static_symbols.py' in argv and fault in ('original-flags','original-options'):
                (self.root/argv[-1]).write_bytes(original)
            if 'tools/static_symbols.py' in argv and fault=='reindex':
                path=self.root/argv[-1];image=link.rp.Elf(path);payload=bytearray(image.data)
                indices=[symbol.index for symbol in image.symbols if symbol.bind==1 and symbol.size]
                a,b=(image.section('.symtab')['offset']+16*index for index in indices[:2])
                payload[a:a+16],payload[b:b+16]=payload[b:b+16],payload[a:a+16]
                path.write_bytes(payload)
            return SimpleNamespace(returncode=0,stdout=b'',stderr=b'')
        for fault in ('source','cpp','reindex','original-flags','original-options',None):
            def observed_write(path,payload):
                result=write(path,payload)
                if (fault=='source' and path.suffix=='.c') or (fault=='cpp' and path.suffix=='.i'):
                    path.write_bytes(path.read_bytes()+b' ')
                return result
            with self.subTest(fault=fault),contextlib.ExitStack() as stack:
                stack.enter_context(mock.patch.object(link,'write_changed',side_effect=observed_write))
                run=stack.enter_context(mock.patch.object(link,'run_owned',side_effect=command))
                stack.enter_context(mock.patch.object(batch,'source_dependencies',return_value={}))
                stack.enter_context(mock.patch.object(batch,'checked_tool_identity',return_value={}))
                stack.enter_context(mock.patch.object(pp,'literal_profile_inputs',return_value={}))
                stack.enter_context(mock.patch.object(link,'digest',side_effect=lambda path:
                    'tool' if str(path).endswith('tools/static_symbols.py') else __import__('hashlib').sha256(Path(path).read_bytes()).hexdigest()))
                stack.enter_context(mock.patch.object(pp,'_literal_flags',return_value=[]))
                if fault:
                    with self.assertRaisesRegex(link.rp.PackError,'copy differs|observation changed|original symbol-index|original ABI'):
                        link.edited_compile(self.root,directory,'capture','void entry(void) {}\n',
                            link.rp.OrtNames([],{}),args,[],capture_only=True)
                    if fault=='source':run.assert_not_called()
                else:
                    capture,product,closure=link.edited_compile(self.root,directory,'capture','void entry(void) {}\n',
                        link.rp.OrtNames([],{}),args,[],capture_only=True)
                    capture['capture_current']()
                    held = capture['capture_current']; original_map = capture['symbol_correspondence']
                    cpp = capture['effective_cpp']
                    capture['effective_cpp'] = (cpp[0] + b' ', cpp[1])
                    with self.assertRaises(link.rp.PackError): held()
                    capture['effective_cpp'] = cpp
                    held()
                    capture['symbol_correspondence'] = ((), (), ())
                    with self.assertRaisesRegex(link.rp.PackError, 'observation changed'):held()
                    capture['symbol_correspondence'] = original_map
                    capture['capture_current'] = lambda: None
                    with self.assertRaisesRegex(link.rp.PackError, 'observation changed'):held()
                    capture['capture_current'] = held; held()

    def test_private_alias_projection_spans_dependencies_and_loaded_holds(self):
        inventory=(('owned',(66,1,2,2,'.bss',0,4,1)),)
        payload=b'/* owned = 3; */\nowned = 0x00; // comment owned\nforeign = 7;\n'
        projected,audit=link.edited_alias_buffers((('a',payload),),inventory)
        self.assertEqual(projected[0][1],b'/* owned = 3; */\n // comment owned\nforeign = 7;\n')
        self.assertEqual(link.edited_alias_buffers((('a',b'foreign = 7;\n'),),inventory)[0][0][1],b'foreign = 7;\n')
        for bad in (b'owned = 1;\nowned = 2;', b'PROVIDE(owned = 0);', b'owned += 1;',
                    b'owned = other;',b'owned = 0;\nforeign = owned + 4;',b'"owned" = 0;',
                    b'"// owned" = 0;',b'owned = 0;\nASSERT(owned == 0, "x");'):
            with self.subTest(bad=bad),self.assertRaises(link.rp.PackError):
                link.edited_alias_buffers((('a',bad),),inventory)
        with self.assertRaises(link.rp.PackError):
            link.edited_alias_buffers((('a',b'owned = 0;'),('b',b'owned = 1;')),inventory)
        redirect=b'compatibility = owned;\n'
        self.assertEqual(link.edited_alias_buffers((('a',redirect),),inventory)[0][0][1],redirect)
        for buffers in ((('a',redirect),('b',b'owned = 0;')), (('a',b'owned = 0;'),('b',redirect))):
            with self.assertRaises(link.rp.PackError):link.edited_alias_buffers(buffers,inventory)

        names=('undefined_funcs_auto.us.txt','undefined_syms_auto.us.txt',
               'libultra_undefined_syms.us.txt','overlay_undefined_syms.us.txt')
        for name in names:(self.root/name).write_bytes(payload if name==names[-1] else b'/* unchanged */')
        directory=self.root/'projection';directory.mkdir()
        with mock.patch.object(link,'edited_original_provider_inventory',return_value=inventory) as derive:
            paths,_,held=link.edited_alias_projection(self.root,directory,{},lambda:None)
            held(); old=paths[-1].read_bytes(); paths[-1].write_bytes(b'owned = 0;')
            with self.assertRaises(link.rp.PackError):held()
            paths[-1].write_bytes(old);held()
            source=self.root/names[-1];source.write_bytes(payload+b' ')
            with self.assertRaises(link.rp.PackError):held()
            source.write_bytes(payload);held()
            derive.return_value=()
            with self.assertRaises(link.rp.PackError):held()
            derive.return_value=inventory;held()

    def test_alias_inventory_requires_original_strong_allocated_definition_and_full_join(self):
        from test_runlink_pack import ObjBuilder,GLOBAL,OBJECT
        import dataclasses
        image=link.rp.Elf('owner',ObjBuilder().section('.bss',nobits=16)
                          .sym('owned',0,4,GLOBAL,OBJECT,'.bss').build())
        symbol=next(s for s in image.symbols if s.name=='owned')
        member=dict(compiler=image,raw=image,input_origins={'.bss':0},capture_current=lambda:None,
                    symbol_correspondence=(tuple((s.index,s.index) for s in image.symbols),(),()))
        obj=dict(source_inputs=(member,),raw=image,linked=image)
        objects={66:obj};expected=link.edited_original_provider_inventory(objects)
        self.assertEqual(expected[0][0],'owned')
        for fault in ('prepared','origin','weak','ABS','UND','COMMON','nonalloc','zero'):
            original=link.rp.Elf('original',image.data);member['compiler']=original
            row=original.symbols[symbol.index]
            if fault=='prepared':member['symbol_correspondence']=((),(),())
            elif fault=='origin':member['input_origins']['.bss']=4
            elif fault=='nonalloc':original.section('.bss')['flags']=0
            else:
                fields={'weak':{'bind':2},'ABS':{'shndx':link.rp.SHN_ABS},'UND':{'shndx':0},
                        'COMMON':{'shndx':link.rp.SHN_COMMON},'zero':{'size':0}}[fault]
                original.symbols[symbol.index]=dataclasses.replace(row,**fields)
            with self.subTest(fault=fault):
                if fault in ('weak','ABS','UND','COMMON'):
                    self.assertEqual(link.edited_original_provider_inventory(objects),())
                else:
                    with self.assertRaises(link.rp.PackError):link.edited_original_provider_inventory(objects)
            member['compiler']=image;member['input_origins']['.bss']=0
            member['symbol_correspondence']=(tuple((s.index,s.index) for s in image.symbols),(),())
        with self.assertRaises(link.rp.PackError):link.edited_original_provider_inventory({66:obj,67:obj})
        self.assertEqual(link.edited_original_provider_inventory(objects),expected)

    def test_authored_vector_does_not_open_old_symbolic_lookup(self):
        with mock.patch.object(link.rp.OrtNames, 'load', side_effect=AssertionError('old lookup')):
            for old in (None, 'poisoned old authority'):
                if old is not None:
                    (self.root/'config/runlink-ort.us.txt').write_text(old)
                profiles, exports, default, observed, current = link.source_registry(self.root, self.path)
                self.assertEqual(exports.rows, ['resident', 'entry'])
                self.assertEqual(exports.entries, {(3, 'resume'): 'compatResume', (75, 'init'): 'entry'})
                self.assertEqual(default, [75]); current()
    def test_complete_canonical_registry_projects_current_logical_abi(self):
        profiles, exports, default, observed, current = link.source_registry(
            link.REPO, link.REPO/'config/runlink-edited.us.json')
        self.assertEqual(default, [75])
        self.assertEqual(profiles[2]['source'], 'src/overlays/o002/overlay_002.c')
        self.assertEqual(profiles[2]['rows']['overlay2ContainsPoint'], 1516)
        old = link.rp.OrtNames.load(link.REPO/'config/runlink-ort.us.txt')
        self.assertEqual((exports.rows, exports.entries), (old.rows, old.entries))
        self.assertEqual((len(exports.rows), len(exports.entries)), (2004, 7)); current()
    def test_malformed_and_conflicting_registry_rows_refuse(self):
        import copy
        for fault in ('duplicate_row', 'duplicate_name', 'hole', 'bool_row', 'unknown',
                      'entry_overlap', 'entry_duplicate', 'module_bool', 'source', 'kind', 'coordinate'):
            document = copy.deepcopy(self.document)
            owner = document['modules'][0]; export = owner['exports'][0]
            if fault == 'duplicate_row': export['row'] = 0
            elif fault == 'duplicate_name': export['name'] = 'resident'
            elif fault == 'hole': export['row'] = 2
            elif fault == 'bool_row': export['row'] = True
            elif fault == 'unknown': document['compatibility']['offset'] = 0
            elif fault == 'entry_overlap': document['compatibility']['entries'][0]['module'] = 75
            elif fault == 'entry_duplicate': document['compatibility']['entries'] *= 2
            elif fault == 'module_bool': owner['module'] = True
            elif fault == 'source': owner['source'] = 'src/overlays/o034/unit.c'
            elif fault == 'kind': export['kind'] = 'address'
            else: export['target_offset'] = 0
            self.write(document)
            with self.subTest(fault=fault), self.assertRaises(link.rp.PackError):
                link.source_registry(self.root, self.path)
        self.write(self.document)
        text = self.path.read_text(); self.path.write_text(text.replace('"default_selected": [75]',
            '"default_selected": [75], "default_selected": [75]'))
        with self.assertRaisesRegex(link.rp.PackError, 'duplicate registry'):
            link.source_registry(self.root, self.path)
    def test_loaded_observation_joins_prehold_before_json_parse(self):
        expected = link.digest(self.path); self.path.write_text(self.path.read_text()+' ')
        with mock.patch.object(link.json, 'loads') as parse:
            with self.assertRaisesRegex(link.rp.PackError, 'prehold'):
                link.source_registry(self.root, self.path, expected)
            parse.assert_not_called()
    def test_loaded_vector_profile_default_and_file_mutations_refuse(self):
        import copy
        for kind in ('vector', 'lookup', 'profile', 'entry', 'default', 'file'):
            self.write(self.document)
            profiles, exports, default, observed, current = link.source_registry(self.root, self.path)
            if kind == 'vector': exports.rows[0] = 'forged'
            elif kind == 'lookup': exports.by_name['resident'] = 1
            elif kind == 'profile': profiles[75]['source'] = 'src/overlays/o075/forged.c'
            elif kind == 'entry': exports.entries[75, 'init'] = 'forged'
            elif kind == 'default': default.append(75)
            else: self.path.write_text(self.path.read_text()+' ')
            with self.subTest(kind=kind), self.assertRaisesRegex(link.rp.PackError, 'changed'):
                current()
        self.write(self.document); link.source_registry(self.root, self.path)[-1]()
    def test_derived_projection_poison_and_symlink_refuse(self):
        text, current = link.registry_projection(self.root)
        path = self.root/'derived/names.txt'
        link.held_registry_projection(path, text); before = path.stat().st_mtime_ns
        link.held_registry_projection(path, text); self.assertEqual(before, path.stat().st_mtime_ns)
        path.write_text('forged')
        with self.assertRaisesRegex(link.rp.PackError, 'changed derived'):
            link.held_registry_projection(path, text)
        path.unlink(); path.symlink_to(self.path)
        with self.assertRaisesRegex(link.rp.PackError, 'symlink'):
            link.held_registry_projection(path, text)
    def test_cli_writer_and_checker_have_no_world_or_rom_authority(self):
        args = SimpleNamespace(root=str(self.root), write=True)
        with mock.patch.object(link.rp, 'World', side_effect=AssertionError('old World')):
            self.assertEqual(link.rp.cmd_ort(args), 0)
            path = self.root/'config/runlink-ort.us.txt'; payload = path.read_bytes()
            # A real producer may be newer even when the derived bytes agree.
            import os
            os.utime(path, ns=(1, 1))
            self.assertEqual(link.rp.cmd_ort(args), 0)
            self.assertGreater(path.stat().st_mtime_ns, 1)
            self.assertEqual(path.read_bytes(), payload)
            before = path.stat().st_mtime_ns
            args.write = False; self.assertEqual(link.rp.cmd_ort(args), 0)
            self.assertEqual(before, path.stat().st_mtime_ns)
            path.write_text('poisoned'); self.assertEqual(link.rp.cmd_ort(args), 1)
    def test_cli_writer_refuses_registry_change_before_publication_and_recovers(self):
        args = SimpleNamespace(root=str(self.root), write=True)
        path = self.root/'config/runlink-ort.us.txt'; path.write_text('old projection')
        text, current = link.registry_projection(self.root)
        write = Path.write_bytes
        def changed(temporary, payload):
            result = write(temporary, payload)
            if temporary.name == path.name:
                self.path.write_text(self.path.read_text()+' ')
            return result
        with mock.patch.object(Path, 'write_bytes', changed):
            with self.assertRaisesRegex(link.rp.PackError, 'changed'):
                link.rp.cmd_ort(args)
        self.assertEqual(path.read_text(), 'old projection')
        self.assertFalse(list(path.parent.glob('.ort-*')))
        self.write(self.document)
        self.assertEqual(link.rp.cmd_ort(args), 0)
        self.assertEqual(path.read_text(), text)

    def test_cli_writer_failed_replace_and_late_output_change_refuse(self):
        args = SimpleNamespace(root=str(self.root), write=True)
        path = self.root/'config/runlink-ort.us.txt'; path.write_text('old projection')
        with mock.patch.object(Path, 'replace', side_effect=OSError('publication refused')):
            with self.assertRaisesRegex(OSError, 'publication refused'):
                link.rp.cmd_ort(args)
        self.assertEqual(path.read_text(), 'old projection')
        self.assertFalse(list(path.parent.glob('.ort-*')))
        replace = Path.replace
        def changed(temporary, output):
            result = replace(temporary, output)
            output.write_text('replaced after publication')
            return result
        with mock.patch.object(Path, 'replace', changed):
            with self.assertRaisesRegex(link.rp.PackError, 'published projection changed'):
                link.rp.cmd_ort(args)
        self.assertEqual(link.rp.cmd_ort(args), 0)
        self.assertEqual(path.read_text(), link.registry_projection(self.root)[0])

    def test_ordered_vector_uses_closed_members_and_holds_order(self):
        import copy
        second = 'src/overlays/o075/second.c'; (self.root/second).write_text('void second(void) {}\n')
        doc = copy.deepcopy(self.document); module = doc['modules'][0]
        module['inputs'] = [dict(source=module.pop('source'),build=module.pop('build')),
                            dict(source=second,build='complete-overlay')]
        self.write(doc)
        profiles, exports, default, observed, current = link.source_registry(self.root,self.path)
        self.assertEqual([m['source'] for m in link.edited_input_declarations(profiles[75])],
                         ['src/overlays/o075/unit.c',second])
        current(); profiles[75]['inputs'] = tuple(reversed(profiles[75]['inputs']))
        with self.assertRaisesRegex(link.rp.PackError,'changed'):current()
        for kind in ('empty','duplicate','mixed','foreign','profile','integer-word'):
            bad=copy.deepcopy(doc);row=bad['modules'][0]
            if kind=='empty':row['inputs']=[]
            elif kind=='duplicate':row['inputs'][1]=dict(row['inputs'][0])
            elif kind=='mixed':row.update(source='src/overlays/o075/unit.c',build='registered')
            elif kind=='foreign':row['inputs'][1]['source']='src/overlays/o076/second.c'
            elif kind=='profile':row['inputs'][1]['build']='unchecked'
            else:row['integer_word_profile']='isolated-full-expression'
            self.write(bad)
            with self.subTest(kind=kind),self.assertRaises(link.rp.PackError):
                link.source_registry(self.root,self.path)
        self.write(doc);link.source_registry(self.root,self.path)[-1]()

    def test_canonical_loaded_registry_hold_refuses_late_changes(self):
        text, current = link.registry_projection(self.root)
        (self.root/'config/runlink-ort.us.txt').write_text(text)
        held = link.canonical_registry_current(self.root)
        self.path.write_text(self.path.read_text()+' ')
        with self.assertRaisesRegex(link.rp.PackError, 'changed'):
            held()


class EditedReceiptTests(unittest.TestCase):
    def test_vector_imports_require_actual_group_provider_or_external_abi(self):
        from test_runlink_pack import EditedInputGroupTests
        inputs,aggregate,linked,mapping,names=EditedInputGroupTests().bss_fixture()
        exports=link.rp.OrtNames(['caller'],{})
        with self.assertRaisesRegex(link.MetadataLinkError,'caller.*state'):
            link.edited_validate_imports(inputs[0],exports,'input0')
        providers=link.rp.edited_group_providers(inputs,exports,['caller'])
        link.edited_validate_imports(inputs[0],exports,'input0',{row[0] for row in providers})
        providers=link.rp.edited_group_providers(inputs[:1],exports,['caller'])
        with self.assertRaisesRegex(link.MetadataLinkError,'caller.*state'):
            link.edited_validate_imports(inputs[0],exports,'input0',{row[0] for row in providers})

    def test_explicit_catalog_validates_owner_rows_source_kind_and_selection(self):
        import copy
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for number in (34, 75):
                source = root / f'src/overlays/o{number:03d}/unit.c'
                source.parent.mkdir(parents=True); source.write_text('void entry(void) {}\n')
            exports = link.rp.OrtNames(['entry34', 'entry75'], {})
            document = {'schema': 'mickey-source-module-abi-v1', 'default_selected': [75],
                'compatibility': {'exports': [], 'entries': []},
                'modules': [{'module': n, 'source': f'src/overlays/o{n:03d}/unit.c',
                             'exports': [{'name': 'entry'+str(n), 'row': i, 'kind': 'function'}],
                             'entries': {'init': None, 'resume': None}, 'build': 'registered'} for i, n in enumerate((34, 75))]}
            path = root / 'catalog.json'; path.write_text(json.dumps(document))
            self.assertEqual(set(link.edited_catalog(root, path, [34, 75])[0]), {34, 75})
            self.assertEqual(set(link.edited_catalog(root, path)[0]), {75})
            document['modules'][0]['integer_word_profile'] = 'isolated-full-expression'
            path.write_text(json.dumps(document))
            self.assertEqual(link.edited_catalog(root,path,[34])[0][34]['integer_word_profile'],
                             'isolated-full-expression')
            for invalid in (None, False, 1, [], 'unknown'):
                document['modules'][0]['integer_word_profile'] = invalid
                path.write_text(json.dumps(document))
                with self.subTest(profile=invalid), self.assertRaisesRegex(link.rp.PackError,'integer-word profile'):
                    link.edited_catalog(root,path,[34])
            del document['modules'][0]['integer_word_profile']
            path.write_text(json.dumps(document))
            for kind in ('row', 'duplicate', 'kind', 'source', 'field'):
                changed = copy.deepcopy(document)
                if kind == 'row': changed['modules'][0]['exports'][0]['row'] = 1
                elif kind == 'duplicate': changed['modules'].append(changed['modules'][0])
                elif kind == 'kind': changed['modules'][0]['exports'][0]['kind'] = 'opaque'
                elif kind == 'source': changed['modules'][0]['source'] = 'src/overlays/o075/unit.c'
                else: changed['modules'][0]['bss_size'] = 0
                path.write_text(json.dumps(changed))
                with self.subTest(kind=kind), self.assertRaises(link.rp.PackError):
                    link.edited_catalog(root, path, [34])
            path.write_text(json.dumps(document))
            for selected in ([34, 34], [108], []):
                with self.subTest(selected=selected), self.assertRaises(link.rp.PackError):
                    link.edited_catalog(root, path, selected)

    def test_new_tail_registry_preserves_original_abi_and_rejects_holes(self):
        import copy
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'src/overlays/o108/tail.c'
            source.parent.mkdir(parents=True); source.write_text('void init(void) {}\n')
            original = link.rp.OrtNames(['resident', 'existing'], {})
            item = {'module': 108, 'source': 'src/overlays/o108/tail.c',
                    'build': 'complete-overlay', 'entries': {'init': 'init', 'resume': None},
                    'exports': [{'name': 'init', 'row': 2, 'kind': 'function'},
                                {'name': 'state', 'row': 3, 'kind': 'object'}]}
            document = {'schema': 'mickey-source-module-abi-v1',
                        'compatibility': {'exports': [{'row': 0, 'name': 'resident'},
                                                       {'row': 1, 'name': 'existing'}], 'entries': []},
                        'default_selected': [108], 'modules': [item]}
            path = root / 'tail.json'; path.write_text(json.dumps(document))
            selected = link.edited_catalog(root, path)[0]
            registry = link.edited_source_exports(selected, original, 107)
            self.assertEqual(registry.rows, ['resident', 'existing', 'init', 'state'])
            self.assertEqual(original.rows, ['resident', 'existing'])
            for fault in ('hole', 'old_row', 'old_name', 'duplicate', 'profile'):
                changed = copy.deepcopy(document)
                export = changed['modules'][0]['exports'][0]
                if fault == 'hole': export['row'] = 4
                elif fault == 'old_row': export['row'] = 0
                elif fault == 'old_name': export['name'] = 'resident'
                elif fault == 'duplicate': changed['modules'][0]['exports'].append(dict(export))
                else: changed['modules'][0]['build'] = 'arbitrary-flags'
                path.write_text(json.dumps(changed))
                with self.subTest(fault=fault), self.assertRaises(link.rp.PackError):
                    link.edited_catalog(root, path)
            selected[109] = selected.pop(108)
            with self.assertRaisesRegex(link.rp.PackError, 'dense tail'):
                link.edited_source_exports(selected, original, 107)
            selected[108] = selected.pop(109); selected[108]['build'] = 'registered'
            with self.assertRaisesRegex(link.rp.PackError, 'explicit complete-overlay'):
                link.edited_source_exports(selected, original, 107)

    def test_removed_target_refusal_names_actual_function_or_initializer(self):
        symbol = SimpleNamespace(shndx=link.rp.SHN_UNDEF, name='tailState')
        rel = SimpleNamespace(sym=symbol, offset=4)
        function = SimpleNamespace(type=link.rp.STT_FUNC, size=16, section='.text', value=0, name='caller')
        for section, caller in (('.text', 'caller'), ('.data', '.data input'), ('.rodata', '.rodata input')):
            raw = SimpleNamespace(symbols=[function], rels=lambda name: [rel] if name == section else [])
            with self.subTest(section=section), self.assertRaisesRegex(link.MetadataLinkError,
                    'moduleX ' + caller.replace('.', r'\.') + ': undeclared/removed target tailState'):
                link.edited_validate_imports(raw, link.rp.OrtNames([], {}), 'moduleX')
            link.edited_validate_imports(raw, link.rp.OrtNames(['tailState'], {}), 'moduleX')

    def test_current_outside_program_closure_omits_metadata_and_fill(self):
        source = ('  build/src/overlays/o034/unit.c.o(.text);\n'
                  '  build/assets/overlays/o034/overlay_034_reloc1.bin.o(.data);\n'
                  '  build/assets/main_reloc_table.bin.o(.data);\n'
                  '  build/assets/rom_fill.bin.o(.data);\n'
                  '  build/assets/opaque.bin.o(.data);\n')
        self.assertEqual(link.edited_program_selectors(source),
                         ['build/assets/opaque.bin.o', 'build/src/overlays/o034/unit.c.o'])

    def test_publication_rewalk_refuses_new_same_bytes_shadow_header(self):
        import compile_recipe as batch
        root=link.REPO;(root/'build').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='static-shadow-',dir=root/'build') as directory:
            folder=Path(directory);source=folder/'source.c';source.write_text('#include <types.h>\n')
            first,second=folder/'first',folder/'second';first.mkdir();second.mkdir()
            lower=second/'types.h';lower.write_text('typedef long Counter;\n')
            args=['-nostdinc','-I',first.relative_to(root).as_posix(),'-I',second.relative_to(root).as_posix()]
            closures={1:batch.source_dependencies(source,tuple(args))};products={1:(source.with_suffix('.o'),)}
            self.assertTrue(link.edited_source_closures_current(products,closures,{1:args}))
            (first/'types.h').write_bytes(lower.read_bytes())
            self.assertFalse(link.edited_source_closures_current(products,closures,{1:args}))

    def test_compiler_identity_keeps_define_include_order_without_private_paths(self):
        first=['-c','-DCOUNT=8','-DCOUNT=7','-I','include','-32','-o','build/private/a.o','source.c']
        other=first[:-3]+['-o','build/different/b.o','other.c']
        self.assertEqual(link.edited_compiler_flags(first),link.edited_compiler_flags(other))
        changed=list(first);changed[1:3]=reversed(changed[1:3])
        self.assertNotEqual(link.edited_compiler_flags(first),link.edited_compiler_flags(changed))

    def test_complete_source_recipe_is_required(self):
        source = 'src/overlays/o034/unit.c'; target = 'build/'+source+'.o'
        compile_line = f'wrapper tools/ido/cc -- as -- -c -o {target} {source}\n'
        complete = compile_line + f'python3 tools/link_overlay_module.py {target} --directory build/module\n'
        with mock.patch.object(link.subprocess, 'check_output', return_value=complete) as make:
            self.assertEqual(link.edited_recipe(Path('.'), source)[0][-1], source)
            self.assertNotIn('EDITED_COMPLETE_SOURCE=' + source, make.call_args.args[0])
            self.assertEqual(link.edited_recipe(Path('.'), source, 'complete-overlay')[0][-1], source)
            self.assertIn('EDITED_COMPLETE_SOURCE=' + source, make.call_args.args[0])
        for command in (compile_line, complete + complete):
            with mock.patch.object(link.subprocess, 'check_output', return_value=command):
                with self.assertRaisesRegex(link.rp.PackError, 'complete-module'):
                    link.edited_recipe(Path('.'), source)

    def test_actual_zero_storage_write_only_descriptor_needs_no_nobits_reserve(self):
        descriptor = {'type': 1, 'flags': 1, 'size': 0, 'align': 1, 'addr': 2336}
        self.assertTrue(link.edited_bss_valid(None, 0, 2336))
        self.assertTrue(link.edited_bss_valid(descriptor, 0, 2336))
        self.assertFalse(link.edited_bss_valid(descriptor, 1, 2336))
        self.assertFalse(link.edited_bss_valid({**descriptor, 'flags': 3}, 0, 2336))
        self.assertFalse(link.edited_bss_valid({**descriptor, 'flags': 5}, 0, 2336))
        self.assertFalse(link.edited_bss_valid({**descriptor, 'size': 4}, 0, 2336))
        self.assertFalse(link.edited_bss_valid({**descriptor, 'addr': 2340}, 0, 2336))
        allocated = {'type': link.rp.SHT_NOBITS, 'flags': 3, 'size': 32, 'align': 16, 'addr': 2336}
        self.assertTrue(link.edited_bss_valid(allocated, 32, 2336))

    def test_edited_output_cannot_alias_source_or_another_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'build/edited-runlink').mkdir(parents=True)
            (root / 'src').mkdir()
            (root / 'build/edited-runlink/link').symlink_to(root / 'src', target_is_directory=True)
            with self.assertRaises(link.rp.PackError):
                link.edited_directory(root, 'src')
            with self.assertRaisesRegex(link.rp.PackError, 'symlink'):
                link.edited_directory(root, 'build/edited-runlink/link/output')

    def test_eager_encoder_cannot_claim_a_later_first_proof_disk_hash(self):
        from runlink import codec, rules
        link.edited_loaded_identity()
        original = link.digest
        for module in (codec, rules):
            def changed(path):
                return 'replaced after import' if Path(path) == Path(module.__file__) else original(path)
            with self.subTest(module=module.__name__), mock.patch.object(link, 'digest', side_effect=changed):
                with self.assertRaisesRegex(link.rp.PackError, 'loaded edited'):
                    link.edited_loaded_identity()

    def test_selected_profile_rejects_wrong_duplicate_or_missing_owner_rows(self):
        import copy
        spec = json.loads((link.REPO / 'tests/fixtures/editable_layout/manifest.json').read_text())
        exports = link.rp.OrtNames.load(link.REPO / 'config/runlink-ort.us.txt')
        import check_editable_layout as pilot
        pilot.edited_fixture_declaration(spec, exports)
        for kind in ('row', 'duplicate', 'missing', 'schema', 'source', 'function'):
            changed = copy.deepcopy(spec)
            if kind == 'row': changed['existing_exports'][0]['row'] += 1
            elif kind == 'duplicate': changed['existing_exports'].append(changed['existing_exports'][0])
            elif kind == 'missing': changed['existing_exports'].pop()
            elif kind == 'schema': changed['schema'] = 'unknown'
            elif kind == 'source': changed['source'] = 'src/other.c'
            else: changed['mutated_function'] = 'other'
            with self.subTest(kind=kind), self.assertRaises(link.rp.PackError):
                pilot.edited_fixture_declaration(changed, exports)

    def test_preloaded_linker_projection_code_cannot_acquire_a_first_call_pin(self):
        import sys
        with mock.patch.object(link, '_EDITED_PROJECT_PIN', None), \
             mock.patch.dict(sys.modules, {'yaml': SimpleNamespace(__file__='preloaded.py')}):
            with self.assertRaisesRegex(link.rp.PackError, 'preloaded'):
                link.edited_projection_tools()

    def test_current_receipt_refuses_missing_changed_or_mutating_provider(self):
        import hashlib
        import compile_recipe as batch
        import check_editable_layout as pilot
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parent = root / 'build/edited-runlink'; directory = parent / 'control-one'
            directory.mkdir(parents=True)
            provider = root / 'provider.o'; provider.write_bytes(b'actual input')
            output = directory / 'final.bin'; output.write_bytes(b'validated')
            expected = pilot.artifact_hashes(directory)
            request = {'outside_rom': 'first.z64', 'selected_modules': [75], 'declaration_sha256': 'catalogA',
                       'compiler_flags': {'75': ['-c','-DCOUNT=8','-32']},
                       'integer_word_profiles': {'75': None}}
            receipt = {'schema': 'mickey-edited-source-build-v2', 'variant': 'control', 'request': request,
                       'artifacts': expected, 'inputs': {'provider.o': link.digest(provider)},
                       'provider_holds': {}, 'toolchain': {}, 'projection_toolchain': {},
                       'resident_source_context': {}, 'outside_selectors': [],
                       'outside_input_context': {'files': {}, 'assembly': {}}, 'source_cpp': {}, 'arguments': {}}
            payload = link.json_bytes(receipt); (directory / 'receipt.json').write_bytes(payload)
            (parent / 'control-current.json').write_bytes(link.json_bytes({'path': 'build/edited-runlink/control-one',
                'receipt_sha256': hashlib.sha256(payload).hexdigest()}))
            with mock.patch.object(batch, 'checked_tool_identity', return_value={}), \
                 mock.patch.object(link, 'edited_projection_tools', return_value={}), \
                 mock.patch.object(link, 'edited_source_context', return_value={}):
                self.assertEqual(link.edited_current(root, parent, 'control', request), receipt)
                (root / 'second.z64').write_bytes(b'different valid outside request')
                self.assertIsNone(link.edited_current(root, parent, 'control', {'outside_rom': 'second.z64'}))
                self.assertIsNone(link.edited_current(root, parent, 'control', {**request, 'selected_modules': [34]}))
                self.assertIsNone(link.edited_current(root, parent, 'control', {**request, 'declaration_sha256': 'catalogB'}))
                self.assertIsNone(link.edited_current(root,parent,'control',
                    {**request,'integer_word_profiles':{'75':'isolated-full-expression'}}))
                self.assertIsNone(link.edited_current(root, parent, 'control',
                    {**request, 'compiler_flags': {'75': ['-c','-DCOUNT=7','-32']}}))
                provider.write_bytes(b'changed')
                self.assertIsNone(link.edited_current(root, parent, 'control', request))
                provider.unlink()
                self.assertIsNone(link.edited_current(root, parent, 'control', request))
                provider.write_bytes(b'actual input')
                output.unlink()
                self.assertIsNone(link.edited_current(root, parent, 'control', request))
                output.write_bytes(b'validated')
                original = pilot.artifact_hashes
                def replace_after_validation(path):
                    result = original(path)
                    if output.read_bytes() == b'validated':
                        output.write_bytes(b'unvalidated replacement')
                    return result
                with mock.patch.object(pilot, 'artifact_hashes', side_effect=replace_after_validation):
                    self.assertIsNone(link.edited_current(root, parent, 'control', request))


class EditedCompilationGuardTests(unittest.TestCase):
    def test_pruned_tail_uses_only_fresh_surviving_capture(self):
        seen = []
        def record(label):
            return {'capture_current': lambda: seen.append(label)}

        objects = {1: record("before"), 2: record("peer")}
        products = {1: object(), 2: object()}
        arguments = {1: ["-32"], 2: ["-32"]}
        closures = {1: {}, 2: {}}
        before = link.edited_compilation_guard(objects, products, arguments, closures, {})
        self.assertEqual(seen, ["before", "peer"])

        for mapping in (objects, products, arguments, closures):
            del mapping[2]
        objects[1], products[1], closures[1] = record("after"), object(), {}
        with self.assertRaisesRegex(link.rp.PackError, 'selection changed'):
            before()

        seen.clear()
        current = link.edited_compilation_guard(objects, products, arguments, closures, {})
        current()
        self.assertEqual(seen, ["after", "after"])
        products[1] = object()
        with self.assertRaisesRegex(link.rp.PackError, 'recipe or closure replaced'):
            current()

    def test_vector_and_scalar_lexical_checks_stay_bound(self):
        checked = []
        closures = {1: ({},), 2: {}}
        objects = {1: {'source_closures': closures[1]},
                   2: {'capture_current': lambda: checked.append("object"),
                       'ascii_literal_current': lambda: checked.append("literal")}}
        products = {1: object(), 2: object()}
        arguments = {1: [["-32"]], 2: ["-32"]}
        vector = {1: lambda: checked.append("vector")}
        current = link.edited_compilation_guard(objects, products, arguments, closures, vector)
        self.assertEqual(checked, ["vector", "object", "literal"])
        objects[2]['ascii_literal_current'] = lambda: None
        with self.assertRaisesRegex(link.rp.PackError, 'scalar capture replaced'):
            current()


class EditedCellLifecycleTests(unittest.TestCase):
    def test_final_readback_requires_real_nobits_object_and_exact_map(self):
        import dataclasses, hashlib
        from test_runlink_pack import EditedResidentCellTests
        rp=link.rp
        context,original,configured,item=EditedResidentCellTests().fixture()
        pointee = ('pointer', ('primitive', ('short', 'unsigned')))
        witness=rp.EditedResidentCell('cell',0x80001008,original,configured,context,item,
            (), (), lambda: ({}, pointee), {}, rp._EDITED_CELL_SEAL, pointee)
        context['cells']={'cell':witness}
        final=rp.Elf('final',context['elf'].data)
        row=next(s for s in final.symbols if s.name=='cell');at=final.symbols.index(row)
        actual=dataclasses.replace(row,value=0x80001008);final.symbols[at]=actual
        link.edited_cell_readback(final,[item],context)
        for fields in ({'size':0},{'type':rp.STT_FUNC},{'shndx':rp.SHN_ABS},
                       {'shndx':rp.SHN_COMMON},{'value':0x8000100C}):
            final.symbols[at]=dataclasses.replace(actual,**fields)
            with self.subTest(fields=fields),self.assertRaises((rp.PackError,RuntimeError)):
                link.edited_cell_readback(final,[item],context)
        final.symbols[at]=actual
        with self.assertRaisesRegex(rp.PackError,'final allocated'):
            link.edited_cell_readback(final,[dataclasses.replace(item,addr=item.addr+4)],context)
        final.section('.main_bss')['type']=1
        with self.assertRaisesRegex(rp.PackError,'allocated writable'):
            link.edited_cell_readback(final,[item],context)
        final.section('.main_bss')['type']=rp.SHT_NOBITS
        context['cells']['cell']={'address':witness.address}
        with self.assertRaisesRegex(rp.PackError,'untrusted'):
            link.edited_cell_readback(final,[item],context)

    def test_initialized_cell_readback_checks_final_bytes_and_writes(self):
        from dataclasses import replace
        from test_runlink_pack import EditedResidentCellTests
        rp = link.rp
        fixture = EditedResidentCellTests().initialized_fixture
        context, original, configured, item = fixture()
        pointee = ('pointer', ('primitive', ('void',)))
        witness = rp.EditedResidentCell('cell', 0x80001008, original, configured, context, item, (), (),
                                       lambda: ({}, pointee), {}, rp._EDITED_CELL_SEAL, pointee)
        context['cells'] = {'cell': witness}
        for changes, expected in (({}, None), (dict(prefix_value=1), 'cell is not null'),
                                  (dict(prefix_relocation=0x80001008), 'relocation touches'),
                                  (dict(prefix_relocation=0x80001004, relocation_type=rp.R_MIPS_64),
                                   'relocation touches')):
            final = fixture(**changes)[0]['elf']
            symbol = next(row for row in final.symbols if row.name == 'cell')
            final.symbols[symbol.index] = replace(symbol, value=witness.address)
            if not expected:
                link.edited_cell_readback(final, [item], context)
            else:
                with self.subTest(changes=changes), self.assertRaisesRegex(rp.PackError, expected):
                    link.edited_cell_readback(final, [item], context)

    def test_warm_provider_cpp_lookup_is_checked_twice_and_recovers(self):
        import hashlib, compile_recipe as batch, check_editable_layout as pilot
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);parent=root/'build/edited-runlink';directory=parent/'control-one'
            directory.mkdir(parents=True);(directory/'payload').write_bytes(b'validated')
            receipt={'schema':'mickey-edited-source-build-v2','variant':'control','request':{},
                'artifacts':pilot.artifact_hashes(directory),'inputs':{},'provider_holds':{},
                'toolchain':{},'projection_toolchain':{},'resident_source_context':{},
                'outside_selectors':[],'outside_input_context':{'files':{},'assembly':{}},
                'source_cpp':{},'arguments':{},'provider_cell_cpp':{'provider':{
                    'source':'src/main/provider.c','arguments':['-32'],'closure':{'header.h':'held'}}}}
            payload=link.json_bytes(receipt);(directory/'receipt.json').write_bytes(payload)
            (parent/'control-current.json').write_bytes(link.json_bytes({
                'path':'build/edited-runlink/control-one','receipt_sha256':hashlib.sha256(payload).hexdigest()}))
            with mock.patch.object(batch,'checked_tool_identity',return_value={}), \
                 mock.patch.object(link,'edited_projection_tools',return_value={}), \
                 mock.patch.object(link,'edited_source_context',return_value={}):
                for observed in (({'header.h':'held'},{'header.h':'held'}),
                                 ({'header.h':'changed'},),
                                 ({'header.h':'held'},{'new-shadow.h':'changed'})):
                    with mock.patch.object(batch,'source_dependencies',side_effect=observed) as lookup:
                        result=link.edited_current(root,parent,'control',{})
                    self.assertEqual(result is not None,len(observed)==2 and observed[0]==observed[1])
                with mock.patch.object(batch,'source_dependencies',return_value={'header.h':'held'}):
                    self.assertEqual(link.edited_current(root,parent,'control',{}),receipt)


class EditedOutsideProviderTests(unittest.TestCase):
    def test_text_projection_keeps_only_the_ordered_c_prefix(self):
        from edited_overlay_providers import text_input_groups

        first = 'build/src/overlays/o001/first.c.o'
        second = 'build/src/overlays/o001/second.c.o'
        script = (
            '        overlay_001_TEXT_START = .;\n'
            f'        {first}(.text);\n'
            f'        {second}(.text);\n'
            '        build/asm/overlays/o001/pad.s.o(.text);\n'
            '        . = ALIGN(., 8);\n'
            '        overlay_001_TEXT_END = .;\n'
        )
        self.assertEqual(list(text_input_groups(script)), [(1, (first, second))])
        self.assertEqual(list(text_input_groups(script.replace(second, first))), [])
        self.assertEqual(list(text_input_groups(script.replace(f'{second}(.text);', '. += 32;'))), [])

    def test_storage_projection_omits_tables_and_rejects_other_module_inputs(self):
        import runlink_pack as rp
        from edited_overlay_providers import storage_layouts

        source = 'build/src/overlays/o001/first.c.o'
        script = (
            '    .overlay_001 0xF0000000 : AT(overlay_001_ROM_START) SUBALIGN(4)\n'
            '    {\n'
            f'        {source}(.data);\n'
            '    }\n'
            '    .overlay_001_bss (NOLOAD) : SUBALIGN(4)\n'
            '    {\n'
            f'        {source}(.bss);\n'
            '    }\n'
            '    .overlay_001_reloc2 : AT(overlay_001_reloc2_ROM_START) SUBALIGN(1)\n'
            '    {\n'
            '        build/assets/overlays/o001/overlay_001_reloc2.bin.o(.data);\n'
            '    }\n'
        )
        (module, _blocks, inputs), = storage_layouts(script)
        self.assertEqual(module, 1)
        self.assertEqual(inputs, {(source, '.data'), (source, '.bss')})
        with self.assertRaisesRegex(rp.PackError, 'unsupported overlay input'):
            list(storage_layouts(script.replace('/o001/first', '/o002/first')))

    def test_final_provider_join_refuses_shifted_input(self):
        import runlink_pack as rp
        from edited_overlay_providers import OverlayExport

        name = 'outsideFunction'
        input_path = 'build/src/overlays/o001/first.c.o'
        function = OverlayExport(name, 1, 0x40, 0x10, input_path, 0x20)
        symbol = rp.Symbol(1, name, rp.OVERLAY_VMA + 0x40, 0x10, rp.STB_GLOBAL, rp.STT_FUNC, 1, '.overlay_001')
        image = SimpleNamespace(symbols=[symbol])
        row = SimpleNamespace(file=input_path, outsec='.overlay_001', insec='.text', addr=rp.OVERLAY_VMA + 0x20, size=0x80)
        function.verify_final(image, [row])
        row.addr += 4
        with self.assertRaisesRegex(rp.PackError, 'final compiled overlay provider differs'):
            function.verify_final(image, [row])


class EditedStaticCppTests(unittest.TestCase):
    def test_actual_cpp_typedef_conditional_and_loaded_artifact_holds(self):
        root=link.REPO
        if not (root/'tools/ido/cc').is_file():self.skipTest('configured IDO unavailable')
        (root/'build').mkdir(exist_ok=True)
        import runlink_pack as rp
        with tempfile.TemporaryDirectory(prefix='static-cpp-',dir=root/'build') as temporary:
            directory=Path(temporary);header=directory/'types.h'
            normal=b'#if SHORT\n#define COUNT 7\n#else\n#define COUNT 8\n#endif\ntypedef long Counter;\n'
            header.write_bytes(normal)
            text='#include "types.h"\nstatic Counter index=0; static Counter states[COUNT];\nvoid step(void) { index=(index+1)&3; states[index]=index; }\n'
            base=['-c','-non_shared','-G','0','-Xcpluscomm','-nostdinc','-O2','-mips2','-32']
            def capture(label,short=0):
                args=base+['-DSHORT='+str(short),'-o','unused.o','unused.c']
                return link.edited_compile(root,directory,label,text,rp.OrtNames([],{}),args,[])[0]
            # Existing dependency reader must fail before compiling unknown inputs.
            bad='#define HEADER "types.h"\n#include HEADER\nstatic long index=0;'
            with self.assertRaisesRegex(RuntimeError,'macro include'):
                link.edited_compile(root,directory,'computed',bad,rp.OrtNames([],{}),
                                    base+['-o','unused.o','unused.c'],[])
            with tempfile.TemporaryDirectory() as outside:
                external=Path(outside)/'external-types.h';external.write_bytes(normal)
                with self.assertRaises((ValueError,RuntimeError)):
                    link.edited_compile(root,directory,'external',
                        '#include <external-types.h>\nstatic Counter index=0;',rp.OrtNames([],{}),
                        base+['-I',outside,'-o','unused.o','unused.c'],[])
            first=capture('full')
            second=capture('short',1)
            witness=first['static_source'];short=second['static_source']
            self.assertEqual([(e.semantic_size,e.allocation) for e in witness.extents],[(4,16),(32,32)])
            self.assertEqual([(e.semantic_size,e.allocation) for e in short.extents],[(4,16),(28,32)])
            self.assertNotEqual(witness.cpp_sha256,short.cpp_sha256)
            for obj in (first,second):
                for section in ('.data','.bss'):
                    rels=obj['raw'].rels('.text')
                    rel=next(r for r in rels if r.sym.section==section)
                    target=rp.edited_section_operand(obj,rel,0,'.text',rels)
                    self.assertEqual(target[0],section)
                    for addend in (4,15,16,28,32):
                        with self.assertRaises(rp.PackError):
                            rp.edited_section_operand(obj,rel,addend,'.text',rels)
            with self.assertRaises(pp.MetadataProofError):
                witness.exact_anchor(second['raw'],second['linked'],'.bss',0)
            for obj in (first,second):
                for image in (obj['raw'],obj['linked']):
                    self.assertTrue(all(s.size==0 for s in image.symbols if s.name in ('index','states')))
            header.write_bytes(normal.replace(b'typedef long Counter',b'typedef unsigned long Counter'))
            with self.assertRaisesRegex(pp.MetadataProofError,'stale'):
                witness.exact_anchor(first['raw'],first['linked'],'.data',0)
            with self.assertRaisesRegex(link.MetadataLinkError,'element type'):
                capture('wrong-type')
            header.write_bytes(normal)
            original=link.write_changed
            def replace_cpp(path,payload):
                original(path,payload)
                if str(path).endswith('-effective.i'):path.write_bytes(b'changed after parsing')
            with mock.patch.object(link,'write_changed',side_effect=replace_cpp):
                with self.assertRaisesRegex(rp.PackError,'CPP/audit'):
                    capture('changed-cpp')
            fresh=capture('recover')
            self.assertEqual(fresh['static_source'].exact_anchor(fresh['raw'],fresh['linked'],'.bss',0).semantic_size,32)
            corrupt=dict(fresh);corrupt['static_source']=fresh['static_source_audit']
            rels=fresh['raw'].rels('.text');rel=next(r for r in rels if r.sym.section=='.data')
            with self.assertRaisesRegex(rp.PackError,'untrusted'):
                rp.edited_section_operand(corrupt,rel,0,'.text',rels)
            linked_symbol=next(s for s in fresh['linked'].symbols if s.name=='index')
            linked_bytes=fresh['linked'].data
            object.__setattr__(linked_symbol,'size',4)
            self.assertEqual(fresh['linked'].data,linked_bytes)
            with self.assertRaisesRegex(rp.PackError,'surface'):
                rp.edited_section_operand(fresh,rel,0,'.text',rels)
            object.__setattr__(linked_symbol,'size',0)
            original_flags=fresh['raw'].section('.data')['flags']
            fresh['raw'].section('.data')['flags']=original_flags|4
            with self.assertRaisesRegex(rp.PackError,'surface'):
                rp.edited_section_operand(fresh,rel,0,'.text',rels)
            fresh['raw'].section('.data')['flags']=original_flags


class EditedCompilerStaticExtentTests(unittest.TestCase):
    def test_compiler_measures_statics_in_their_own_function(self):
        import runlink_pack as rp

        root = link.REPO
        if not (root / 'tools/ido/cc').is_file():
            self.skipTest('configured IDO unavailable')
        (root / 'build').mkdir(exist_ok=True)
        text = (
            'int step(void) {\n'
            '    static volatile unsigned char select = 0;\n'
            '    static volatile unsigned int frames = 0;\n'
            '    return select + frames;\n'
            '}\n'
            'int next(void) { return 7; }\n'
        )
        flags = ['-c', '-non_shared', '-G', '0', '-Xcpluscomm', '-nostdinc', '-O2', '-mips2', '-32',
                 '-o', 'unused.o', 'unused.c']
        with tempfile.TemporaryDirectory(prefix='scoped-static-', dir=root / 'build') as temporary:
            obj, _products, _closure = link.edited_compile(
                root, Path(temporary), 'read', text, rp.OrtNames(['step'], {}), flags, [])
            witness = obj['static_extent']
            observed = {extent.name: (extent.section, extent.size, extent.scope) for extent in witness.extents}
            self.assertEqual(observed, {'select': ('.data', 1, 'step'), 'frames': ('.data', 4, 'step')})
            raw, linked = obj['raw'], obj['linked']
            next_function, = [symbol for symbol in raw.symbols if symbol.name == 'next']
            rels = raw.rels('.text')
            for rel, addend in zip(rels, rp.in_place_addends(raw, '.text', rels)):
                rp.edited_section_operand(obj, rel, addend, '.text', rels)
            with self.assertRaisesRegex(rp.PackError, 'outside its compiler procedure'):
                witness.exact_anchor(raw, linked, '.data', witness.extents[0].offset, next_function.value)

    def test_typed_static_growth_preserves_original_anchors_and_rejects_stale_probes(self):
        import runlink_pack as rp

        root = link.REPO
        if not (root / 'tools/ido/cc').is_file():
            self.skipTest('configured IDO unavailable')
        (root / 'build').mkdir(exist_ok=True)
        text = (
            'typedef struct { int count; short cells[6]; } State;\n'
            'static volatile State state;\n'
            'static volatile unsigned char marks[COUNT];\n'
            'static volatile unsigned int mode = 7;\n'
            'int step(unsigned index) { return state.count + marks[index & 3] + mode; }\n'
            '#define marks state\n'
        )
        exports = rp.OrtNames(['step'], {})
        declarations = {2: {'exports': ['step'], 'kinds': {'step': 'function'},
                            'entries': {'init': None, 'resume': None}}}
        with tempfile.TemporaryDirectory(prefix='static-extent-', dir=root / 'build') as temporary:
            directory = Path(temporary)

            def compile_size(count):
                args = ['-c', '-non_shared', '-G', '0', '-Xcpluscomm', '-nostdinc', '-O2', '-mips2', '-32',
                        '-DCOUNT=' + str(count), '-o', 'unused.o', 'unused.c']
                return link.edited_compile(root, directory, 'test' + str(count), text, exports, args, [])[0]

            baseline = compile_size(4)
            grown = compile_size(25)
            for obj, count in ((baseline, 4), (grown, 25)):
                observed = {row.name: (row.section, row.size) for row in obj['static_extent'].extents}
                self.assertEqual(observed, {'state': ('.bss', 16), 'marks': ('.bss', count), 'mode': ('.data', 4)})
                product = rp.edited_module_records(2, {2: obj}, declarations, exports, None)
                self.assertEqual(len(product['joins']), len(obj['compiler'].rels('.text')))
                self.assertEqual({join['target_witness']['size'] for join in product['joins']}, {4, 16, count})
                self.assertEqual(product['module'].header.bss, obj['compiler'].size('.bss'))
                self.assertTrue(all(symbol.size == 0 for symbol in obj['linked'].symbols if symbol.name in observed))
                rels = obj['raw'].rels('.text')
                rel = next(rel for rel in rels if rel.sym.section == '.bss')
                with self.assertRaisesRegex(rp.PackError, 'exact source anchor'):
                    rp.edited_section_operand(obj, rel, 1, '.text', rels)
            self.assertGreater(grown['linked'].size('.bss'), baseline['linked'].size('.bss'))
            raw = grown['raw']
            with self.assertRaisesRegex(rp.PackError, 'untrusted static extent observation'):
                baseline['static_extent'].exact_anchor(raw, grown['linked'], '.bss', 0)
            probe = directory / grown['static_source_audit']['probe']['source']
            probe.write_bytes(probe.read_bytes() + b'\n/* changed after capture */\n')
            with self.assertRaisesRegex(rp.PackError, 'scalar compiler/CPP/module capture changed'):
                grown['capture_current']()


class EditedIntegerWordTests(unittest.TestCase):
    def test_actual_three_member_cpp_requires_profile_and_keeps_sealed_pair_consumer(self):
        import runlink_pack as rp
        from test_proof_provenance import IntegerWordSourceTests
        root=link.REPO
        if not (root/'tools/ido/cc').is_file():self.skipTest('configured IDO unavailable')
        text=IntegerWordSourceTests.ISOLATED.decode()
        args=['-c','-non_shared','-G','0','-Xcpluscomm','-nostdinc','-O2','-mips2','-32','-o','unused.o','unused.c']
        exports=rp.OrtNames(['pack'],{})
        declarations={2:{'exports':['pack'],'kinds':{'pack':'function'},'entries':{'init':None,'resume':None}}}
        with tempfile.TemporaryDirectory(dir=root/'build') as temporary:
            directory=Path(temporary)
            with self.assertRaisesRegex(link.MetadataLinkError,'integer-word source proof'):
                link.edited_compile(root,directory,'default',text,exports,args,[])
            def capture(label):
                return link.edited_compile(root,directory,label,text,exports,args,[],
                    integer_word_profile='isolated-full-expression')[0]
            obj=capture('opted')
            self.assertEqual(obj['integer_word_audit']['profile'],'isolated-full-expression')
            result=rp.edited_module_records(2,{2:obj},declarations,exports,None)
            link.edited_word_readback(result['module'],result['joins'])
            forged=dict(obj);forged['integer_word']=obj['integer_word_audit']
            with self.assertRaisesRegex(rp.PackError,'untrusted'):
                rp.edited_module_records(2,{2:forged},declarations,exports,None)
            original=link.write_changed
            for suffix in ('-effective.i','-integer-word.json'):
                def changed(path,payload):
                    original(path,payload)
                    if str(path).endswith(suffix):path.write_bytes(b'changed after validation')
                with mock.patch.object(link,'write_changed',side_effect=changed):
                    with self.assertRaisesRegex(rp.PackError,'CPP/audit'):
                        capture('mutated'+str(len(suffix)))
            self.assertEqual(len(capture('restored')['integer_word'].pairs),1)

    def test_fresh_actual_cpp_pair_consumer_forgery_and_recovery(self):
        import runlink_pack as rp
        from test_proof_provenance import IntegerWordSourceTests
        root=link.REPO
        if not (root/'tools/ido/cc').is_file():self.skipTest('configured IDO unavailable')
        text=IntegerWordSourceTests.CPP.decode()
        args=['-c','-non_shared','-G','0','-Xcpluscomm','-nostdinc','-O2','-mips2','-32','-o','unused.o','unused.c']
        exports=rp.OrtNames(['pack'],{})
        declarations={2:{'exports':['pack'],'kinds':{'pack':'function'},'entries':{'init':None,'resume':None}}}
        with tempfile.TemporaryDirectory(dir=root/'build') as temporary:
            directory=Path(temporary)
            def capture(label,source=text):
                return link.edited_compile(root,directory,label,source,exports,args,[])[0]
            obj=capture('good')
            product=rp.edited_module_records(2,{2:obj},declarations,exports,None)
            link.edited_word_readback(product['module'],product['joins'])
            encoded=[j for j in product['joins'] if j['word_encoding']]
            self.assertEqual(len(encoded),2)
            self.assertTrue(all(j['underlying_identity']==('ov',2,obj['bases']['.data']) for j in encoded))
            forged=dict(obj);forged['integer_word']=obj['integer_word_audit']
            with self.assertRaisesRegex(rp.PackError,'untrusted'):
                rp.edited_module_records(2,{2:forged},declarations,exports,None)
            old=obj['integer_word'];(directory/'good.c').write_text(text+'\n')
            with self.assertRaisesRegex(pp.MetadataProofError,'stale'):
                old.operand(obj['raw'],obj['linked'],obj['raw'].rels('.text')[0],0x80000000,False)
            original=link.write_changed
            def replace_cpp(path,payload):
                original(path,payload)
                if str(path).endswith('-effective.i'):path.write_bytes(b'changed after parsing')
            with mock.patch.object(link,'write_changed',side_effect=replace_cpp):
                with self.assertRaisesRegex(rp.PackError,'CPP/audit'):
                    capture('changed-cpp')
            fresh=capture('recovery')
            self.assertEqual(len(fresh['integer_word'].pairs),1)

    def test_decoded_signed_low_carry_wrap_and_underlying_identity(self):
        import struct,runlink_pack as rp
        from runlink import codec
        for target in (0,0x7fff,0x8000,0xffff,0x10000,0xfffffff0):
            text=16
            encoded=(target+0x80000000)&0xffffffff
            low=encoded&0xffff;high=((encoded+0x8000)>>16)&0xffff
            image=struct.pack('>4I',0x3c020000|high,0,0x24420000|low,0)
            rows=[codec.Record(text,0,5,codec.OP_LOCAL),codec.Record(text,8,6,codec.OP_LOCAL)]
            module=codec.Module(2,codec.Header(text=text,data=0,bss=0),image,[],rows)
            joins=[{'offset':site,'type':kind,'word_encoding':{'kind':'xor-signbit-word'},
                    'underlying_identity':('ov',2,(text+target)&0xffffffff)} for site,kind in ((0,5),(8,6))]
            with self.subTest(target=target):
                link.edited_word_readback(module,joins)
                for runtime_base in (0x80000000,0x80007ff0,0xfffffff0):
                    stored=((high<<16)+rp.sext16(low))&0xffffffff
                    self.assertEqual((runtime_base+text+stored)&0xffffffff,
                                     ((runtime_base+text+target)&0xffffffff)^0x80000000)
                bad=[dict(j,underlying_identity=('ov',2,joins[0]['underlying_identity'][2]+4)) for j in joins]
                with self.assertRaisesRegex(rp.PackError,'modular'):
                    link.edited_word_readback(module,bad)

if __name__=='__main__':unittest.main()
