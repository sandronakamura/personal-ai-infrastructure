"""Offline acceptance tests. Only disposable projects, library copies and profiles.

Run: python -B scripts/ai/validate-ai-infra.py
No application imports, tool CLIs, network, real projects or personal registry.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
import time
import ctypes
import re


ROOT = Path(__file__).resolve().parents[2]
POWERSHELL = shutil.which('powershell')
REVIEWERS = ('codebase-explorer', 'security-reviewer', 'qa-auditor', 'ui-ux-designer')
IMPLEMENTERS = ('application-implementer', 'frontend-implementer', 'test-engineer')
LEGACY_COMPONENTS = ('tech-lead-codex', 'tech-lead-claude', *REVIEWERS, *IMPLEMENTERS, 'shared-instructions')
ALL_COMPONENTS = (*LEGACY_COMPONENTS, 'universal-skills')
SKILLS = ('integration-reliability', 'data-persistence-integrity',
          'requirements-workflow-analysis', 'testing-strategy', 'operations-release-safety')


def snapshot(root, *, include_recovery=False):
    # Journal and retained backups are intentional NEW control artifacts. Existing
    # business files still compare byte-for-byte; dedicated tests validate these
    # artifacts, their hashes, physical backups and preservation separately.
    def visible(p):
        parts = p.relative_to(root).parts
        for i, part in enumerate(parts[:-1]):
            if part == '.ai-infra' and parts[i + 1] in ('transactions', 'recovery'):
                return include_recovery
        return include_recovery or not (p.name.startswith('pending-') and p.suffix == '.txt')
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob('*') if p.is_file() and visible(p)}


@unittest.skipUnless(POWERSHELL and os.name == 'nt', 'Windows PowerShell required')
class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ai-infra-synthetic-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.distribution = self.base / 'distribution'
        script_dir = self.distribution / 'scripts' / 'ai'
        script_dir.mkdir(parents=True)
        self.script = script_dir / 'ai-infra.ps1'
        shutil.copy2(ROOT / 'scripts/ai/ai-infra.ps1', self.script)
        shutil.copytree(ROOT / 'ai-infra', self.distribution / 'ai-infra')
        self.profile = self.base / 'profile'
        self.profile.mkdir()
        self.registry = self.profile / '.ai-infra' / 'projects.json'
        # Normalize fixture names too: Windows TEMP may contain 8.3 aliases.
        self.base = self.base.resolve()
        self.project = self.base / 'project one'
        self.project.mkdir()
        # Isolate OS/runtime caches as well as product configuration. Some hosts
        # omit LOCALAPPDATA, causing PowerShell's cache to fall back into cwd.
        runtime = self.base / 'runtime'
        for name in ('roaming', 'local', 'tmp'):
            (runtime / name).mkdir(parents=True, exist_ok=True)
        self.env = dict(os.environ, USERPROFILE=str(self.profile),
                        HOME=str(self.profile), HOMEDRIVE=self.profile.drive,
                        HOMEPATH=str(self.profile)[len(self.profile.drive):],
                        APPDATA=str(runtime / 'roaming'), LOCALAPPDATA=str(runtime / 'local'),
                        TEMP=str(runtime / 'tmp'), TMP=str(runtime / 'tmp'),
                        PSModuleAnalysisCachePath=str(runtime / 'ModuleAnalysisCache'))
        # Canaries: real Skills/configs are never examined or touched by tests.
        skill_names = ('integration-reliability', 'data-persistence-integrity',
                       'requirements-workflow-analysis', 'testing-strategy',
                       'operations-release-safety')
        canary_paths = [f'{tool}/skills/{name}/SKILL.md'
                        for tool in ('.agents', '.claude') for name in skill_names]
        canary_paths += ['.codex/config.toml', '.claude/settings.json']
        for name in canary_paths:
            p = self.profile / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('synthetic preservation canary\n', encoding='utf-8')
        self.canaries = snapshot(self.profile)
        self.canary_metadata = {name: ((self.profile / name).stat().st_mtime_ns,
                                      (self.profile / name).stat().st_file_attributes)
                                for name in self.canaries}

    def tearDown(self):
        after = snapshot(self.profile)
        for name, content in self.canaries.items():
            self.assertEqual(after[name], content, name)
            value = (self.profile / name).stat()
            self.assertEqual((value.st_mtime_ns, value.st_file_attributes), self.canary_metadata[name])
        self.assertEqual({name: content for name, content in after.items()
                          if name.split('/')[0] in ('.agents', '.codex', '.claude')}, self.canaries)

    def run_manager(self, operation=None, *args, project=True, expected=0,
                    explicit_registry=True):
        command = [POWERSHELL, '-NoProfile', '-File', str(self.script)]
        if operation:
            command.append(operation)
        if project:
            command.extend(['-ProjectPath', str(self.project)])
        if explicit_registry:
            command.extend(['-RegistryPath', str(self.registry)])
        command.extend(str(x) for x in args)
        result = subprocess.run(command, env=self.env, capture_output=True,
                                text=True, encoding='utf-8', errors='replace',
                                timeout=30)
        self.assertEqual(result.returncode, expected,
                         f'{command}\n{result.stdout}\n{result.stderr}')
        return result.stdout

    def manifest(self):
        return json.loads((self.project / '.ai-infra/project.json').read_text())

    def enable(self, *args):
        return self.run_manager('enable', '-Apply', *args)

    def test_empty_project_activation_and_hashes(self):
        self.enable()
        manifest = self.manifest()
        self.assertTrue(manifest['enabled'])
        self.assertEqual(len(manifest['files']), 28)
        self.assertNotIn(b'\x00', (self.project / 'AGENTS.md').read_bytes())
        for entry in manifest['files']:
            self.assertEqual(entry['hash'], hashlib.sha256(
                (self.project / entry['path']).read_bytes()).hexdigest())
        self.assertEqual(len(list((self.project / '.codex/agents').glob('*.toml'))), 7)
        self.assertEqual(len(list((self.project / '.claude/agents').glob('*.md'))), 7)
        self.run_manager('doctor')

    def test_existing_agents_requires_review_preserves_exact_prefix(self):
        document = self.project / 'AGENTS.md'
        original = b'\xef\xbb\xbf# Local instructions\r\nKeep this exact prefix.\r\n'
        document.write_bytes(original)
        before = snapshot(self.project)
        self.run_manager('enable', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project), before)
        self.assertFalse(self.registry.exists())
        plan = self.run_manager('enable')
        self.assertIn('+++ planned/AGENTS.md', plan)
        self.enable('-ReviewInstructions')
        self.assertTrue(document.read_bytes().startswith(original))
        self.assertEqual(document.read_text(encoding='utf-8-sig').count('ai-infra:begin'), 1)

    def test_existing_claude_preserved_and_reviewed(self):
        document = self.project / 'CLAUDE.md'
        original = '# Project context\n@local-policy.md\n'.encode()
        document.write_bytes(original)
        self.run_manager('enable', '-Apply', expected=2)
        self.assertEqual(document.read_bytes(), original)
        self.enable('-ReviewInstructions')
        self.assertTrue(document.read_bytes().startswith(original))

    def test_conflicting_names_block_entire_plan(self):
        agent = self.project / '.claude/agents/qa-auditor.md'
        agent.parent.mkdir(parents=True)
        agent.write_text('User-owned agent')
        before = snapshot(self.project)
        self.run_manager('enable', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project), before)
        self.assertFalse(self.registry.exists())

    def test_default_checks_whatif_and_explicit_apply(self):
        self.run_manager(project=True, expected=1)
        self.run_manager('enable')
        self.run_manager('enable', '-WhatIf')
        self.run_manager('enable', '-Apply', '-WhatIf')
        self.assertEqual(snapshot(self.project), {})
        self.assertFalse(self.registry.exists())
        self.enable()
        project, profile = snapshot(self.project), snapshot(self.profile)
        for operation in ('disable', 'update'):
            self.run_manager(operation)
            self.run_manager(operation, '-Apply', '-WhatIf')
        self.assertEqual(snapshot(self.project), project)
        self.assertEqual(snapshot(self.profile), profile)

    def test_disable_preserves_every_managed_file_and_drift(self):
        self.enable()
        user_agent = self.project / '.codex/agents/qa-auditor.toml'
        user_agent.write_text('user customization')
        before = snapshot(self.project)
        self.run_manager('disable', '-Apply')
        after = snapshot(self.project)
        self.assertEqual(set(before), set(after))
        for name in before:
            if name != '.ai-infra/project.json':
                self.assertEqual(before[name], after[name])
        self.assertFalse(self.manifest()['enabled'])
        self.run_manager('status', expected=1)  # drift remains visible

    def test_update_clean_templates_and_disabled_state(self):
        self.enable()
        template = self.distribution / 'ai-infra/templates/codex/agents/qa-auditor.toml'
        template.write_text(template.read_text() + '\n# New universal revision\n')
        (self.distribution / 'ai-infra/version.txt').write_text('1.1.1\n')
        self.run_manager('doctor', expected=1)
        before = snapshot(self.project)
        output = self.run_manager('update')
        self.assertIn('+# New universal revision', output)
        self.assertEqual(snapshot(self.project), before)
        self.run_manager('update', '-Apply')
        self.assertEqual((self.project / '.codex/agents/qa-auditor.toml').read_bytes(), template.read_bytes())
        self.assertEqual(self.manifest()['version'], '1.1.1')
        self.run_manager('disable', '-Apply')
        self.run_manager('update', '-Apply')
        self.assertFalse(self.manifest()['enabled'], 'update must not re-enable disabled infrastructure')

    def test_update_preserves_customizations_and_blocks_all_writes(self):
        self.enable()
        agent = self.project / '.codex/agents/qa-auditor.toml'
        agent.write_text(agent.read_text() + '\n# User customization\n')
        before, profile = snapshot(self.project), snapshot(self.profile)
        output = self.run_manager('update', '-Apply', expected=2)
        self.assertIn('-# User customization', output)
        self.assertEqual(snapshot(self.project), before)
        self.assertEqual(snapshot(self.profile), profile)
        self.run_manager('doctor', expected=1)

    def test_missing_managed_file_does_not_silently_recreate(self):
        self.enable()
        (self.project / '.claude/agents/qa-auditor.md').unlink()
        before = snapshot(self.project)
        self.run_manager('update', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project), before)

    def test_invalid_paths_and_self_workspace_rejected(self):
        for invalid in ('relative', 'U:\\forbidden', '\\\\server\\share',
                        'C:\\', str(self.base / 'missing-project'),
                        str(self.base / 'x' / '..' / 'project one'),
                        str(self.base / 'project one') + ':stream',
                        str(self.base / 'NUL'), str(self.distribution)):
            with self.subTest(path=invalid):
                result = subprocess.run(
                    [POWERSHELL, '-NoProfile', '-File', str(self.script),
                     'enable', '-ProjectPath', invalid, '-RegistryPath',
                     str(self.registry), '-Apply'], env=self.env,
                    capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 2, result.stdout)
        self.assertFalse(self.registry.exists())
        self.assertEqual(snapshot(self.project), {})

    def test_registry_multiple_projects_and_list_does_not_follow_paths(self):
        self.enable()
        second = self.base / 'project two'
        second.mkdir()
        self.project = second
        self.enable()
        entries = json.loads(self.registry.read_text())['projects']
        self.assertEqual(len(entries), 2)
        self.assertNotEqual(entries[0]['id'], entries[1]['id'])
        allowed = {'path','id','enabled','version','components','files','updatedAt'}
        self.assertTrue(all(set(entry) == allowed for entry in entries))
        # Registry metadata can refer to an unavailable project; list must not visit it.
        entries[0]['path'] = 'U:\\metadata-only-never-access'
        self.registry.write_text(json.dumps({'schemaVersion': 1, 'projects': entries}))
        self.run_manager('list', project=False)

    def test_idempotence_and_reenable(self):
        self.enable()
        for op in ('enable', 'update'):
            before, profile = snapshot(self.project), snapshot(self.profile)
            self.run_manager(op, '-Apply')
            self.assertEqual(snapshot(self.project), before)
            self.assertEqual(snapshot(self.profile), profile)
        self.run_manager('disable', '-Apply')
        before, profile = snapshot(self.project), snapshot(self.profile)
        self.run_manager('disable', '-Apply')
        self.assertEqual(snapshot(self.project), before)
        self.assertEqual(snapshot(self.profile), profile)
        self.enable()
        self.assertTrue(self.manifest()['enabled'])

    def test_component_selection_and_deselection_preserve_files(self):
        # A single tool is independently selectable. Specialisms remain opt-in.
        self.enable('-Components', 'tech-lead-codex')
        self.assertFalse((self.project / '.claude/agents').exists())
        self.assertFalse((self.project / '.codex/agents').exists())
        self.assertEqual(self.manifest()['components'], ['tech-lead-codex'])
        # PowerShell -File cannot bind several separate argv tokens to string[].
        # Use a shell array for this one test, with literal paths passed via env.
        self.env['AI_INFRA_TEST_SCRIPT'] = str(self.script)
        self.env['AI_INFRA_TEST_PROJECT'] = str(self.project)
        self.env['AI_INFRA_TEST_REGISTRY'] = str(self.registry)
        result = subprocess.run([POWERSHELL, '-NoProfile', '-Command',
            "& $env:AI_INFRA_TEST_SCRIPT enable -ProjectPath $env:AI_INFRA_TEST_PROJECT "
            "-RegistryPath $env:AI_INFRA_TEST_REGISTRY "
            "-Components @('tech-lead-codex','qa-auditor') -Apply"],
            env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        agent = self.project / '.codex/agents/qa-auditor.toml'
        self.assertTrue(agent.exists())
        content = agent.read_bytes()
        self.enable('-Components', 'tech-lead-codex')
        self.assertEqual(agent.read_bytes(), content)
        self.assertNotIn('qa-auditor', self.manifest()['components'])

    def select_components(self, components, *args, expected=0):
        self.env.update(AI_INFRA_TEST_SCRIPT=str(self.script),
                        AI_INFRA_TEST_PROJECT=str(self.project),
                        AI_INFRA_TEST_REGISTRY=str(self.registry))
        # Only fixed catalog names and switches supplied by the test code.
        self.assertTrue(set(components) <= set(ALL_COMPONENTS))
        self.assertTrue(set(args) <= {'-Apply', '-WhatIf'})
        selection = ','.join("'" + name + "'" for name in components)
        command = ("& $env:AI_INFRA_TEST_SCRIPT enable -ProjectPath $env:AI_INFRA_TEST_PROJECT "
                   "-RegistryPath $env:AI_INFRA_TEST_REGISTRY -Components @(" + selection + ") "
                   + ' '.join(args))
        result = subprocess.run([POWERSHELL, '-NoProfile', '-Command', command],
                                env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_each_implementer_individually_selectable_and_logically_disabled(self):
        for role in IMPLEMENTERS:
            with self.subTest(role=role):
                self.project = self.base / role
                self.project.mkdir()
                self.select_components(['tech-lead-codex', 'tech-lead-claude', role], '-Apply')
                manifest = self.manifest()
                self.assertEqual(set(manifest['components']), {'tech-lead-codex', 'tech-lead-claude', role})
                self.assertEqual(len(manifest['files']), 6)
                for tool, suffix in [('codex', 'toml'), ('claude', 'md')]:
                    self.assertEqual([p.name for p in (self.project / f'.{tool}/agents').iterdir()],
                                     [f'{role}.{suffix}'])
                self.run_manager('doctor')
                before = snapshot(self.project)
                self.run_manager('disable', '-Apply')
                self.assertFalse(self.manifest()['enabled'])
                for name, content in before.items():
                    if name != '.ai-infra/project.json':
                        self.assertEqual(snapshot(self.project)[name], content)

    def test_new_agent_name_conflicts_and_drift_never_overwritten(self):
        for role in IMPLEMENTERS:
            with self.subTest(role=role):
                self.project = self.base / role
                self.project.mkdir()
                target = self.project / f'.codex/agents/{role}.toml'
                target.parent.mkdir(parents=True)
                target.write_bytes(b'user-owned new agent name')
                before, profile = snapshot(self.project), snapshot(self.profile)
                self.run_manager('enable', '-Apply', expected=2)
                self.assertEqual(snapshot(self.project), before)
                self.assertEqual(snapshot(self.profile), profile)
                target.unlink()  # Remove only the conflict created by this fixture.
                self.enable()
                target.write_bytes(b'customized installed implementer')
                before, profile = snapshot(self.project), snapshot(self.profile)
                self.run_manager('update', '-Apply', expected=2)
                self.assertEqual(snapshot(self.project), before)
                self.assertEqual(snapshot(self.profile), profile)

    def test_legacy_selection_upgrade_and_explicit_new_agent_opt_in(self):
        legacy = [name for name in LEGACY_COMPONENTS if name not in IMPLEMENTERS]
        self.select_components(legacy, '-Apply')
        # Model a valid old installation with exact old-template hashes.
        old_template = self.distribution / 'ai-infra/templates/codex/agents/codebase-explorer.toml'
        installed = self.project / '.codex/agents/codebase-explorer.toml'
        installed.write_bytes(installed.read_bytes() + b'\n# synthetic legacy revision\n')
        path = self.project / '.ai-infra/project.json'
        manifest = self.manifest()
        manifest['version'] = '1.0.0'
        for entry in manifest['files']:
            entry['hash'] = hashlib.sha256((self.project / entry['path']).read_bytes()).hexdigest()
        path.write_text(json.dumps(manifest))
        registry = json.loads(self.registry.read_text())
        registry['projects'][0] = dict(path=str(self.project), **{k:v for k,v in manifest.items() if k != 'schemaVersion'})
        self.registry.write_text(json.dumps(registry))
        root_documents = {name: (self.project / name).read_bytes() for name in ('AGENTS.md', 'CLAUDE.md')}
        before, profile = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
        self.run_manager('update', '-Apply', '-WhatIf')
        self.assertEqual(snapshot(self.project, include_recovery=True), before)
        self.assertEqual(snapshot(self.profile, include_recovery=True), profile)
        self.run_manager('update', '-Apply')
        self.assertEqual(self.manifest()['version'], '1.2.0')
        self.assertEqual(set(self.manifest()['components']), set(legacy))
        self.assertEqual(len(self.manifest()['files']), 12)
        self.assertEqual(installed.read_bytes(), old_template.read_bytes())
        before, profile = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
        self.select_components(ALL_COMPONENTS, '-Apply', '-WhatIf')
        self.assertEqual(snapshot(self.project, include_recovery=True), before)
        self.assertEqual(snapshot(self.profile, include_recovery=True), profile)
        self.select_components(ALL_COMPONENTS, '-Apply')
        self.assertEqual(len(self.manifest()['files']), 28)
        for name, content in root_documents.items():
            self.assertEqual((self.project / name).read_bytes(), content)
        for entry in self.manifest()['files']:
            self.assertEqual(entry['hash'], hashlib.sha256((self.project / entry['path']).read_bytes()).hexdigest())
        self.run_manager('doctor')

    def test_new_agent_manifest_requirements_cannot_be_hidden(self):
        self.enable()
        path = self.project / '.ai-infra/project.json'
        original = self.manifest()
        for role in IMPLEMENTERS:
            manifest = dict(original, files=[e for e in original['files']
                                            if e['path'] != f'.codex/agents/{role}.toml'])
            path.write_text(json.dumps(manifest))
            before = snapshot(self.project, include_recovery=True)
            self.run_manager('update', '-Apply', expected=2)
            self.assertEqual(snapshot(self.project, include_recovery=True), before)

    def test_110_upgrade_preserves_selection_roots_and_opt_in_is_idempotent(self):
        # Synthetic schema-1 installation, with ten 1.1.0 components and owned
        # historical bytes; this is not a claim of extension/runtime migration.
        self.select_components(LEGACY_COMPONENTS, '-Apply')
        manifest = self.manifest()
        manifest['version'] = '1.1.0'
        for entry in manifest['files']:
            if entry['path'].startswith(('.codex/', '.claude/', '.ai-infra/instructions/')):
                target = self.project / entry['path']
                target.write_bytes(target.read_bytes() + b'\n# synthetic 1.1.0 revision\n')
                entry['hash'] = hashlib.sha256(target.read_bytes()).hexdigest()
        (self.project / '.ai-infra/project.json').write_text(json.dumps(manifest))
        registry = json.loads(self.registry.read_text())
        registry['projects'][0] = dict(path=str(self.project),
            **{key: value for key, value in manifest.items() if key != 'schemaVersion'})
        self.registry.write_text(json.dumps(registry))
        roots = {name: (self.project / name).read_bytes() for name in ('AGENTS.md', 'CLAUDE.md')}
        self.run_manager('disable', '-Apply')
        before = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
        self.run_manager('update', '-Apply', '-WhatIf')
        self.assertEqual(before, (snapshot(self.project, include_recovery=True),
                                  snapshot(self.profile, include_recovery=True)))
        self.run_manager('update', '-Apply')
        self.assertEqual(self.manifest()['version'], '1.2.0')
        self.assertEqual(set(self.manifest()['components']), set(LEGACY_COMPONENTS))
        self.assertFalse(self.manifest()['enabled'])
        self.assertFalse((self.project / '.agents/skills').exists())
        self.assertFalse((self.project / '.claude/skills').exists())
        self.assertEqual(len(self.manifest()['files']), 18)
        self.select_components(ALL_COMPONENTS, '-Apply')
        self.assertTrue(self.manifest()['enabled'])
        self.assertEqual(len(self.manifest()['files']), 28)
        for name, content in roots.items():
            self.assertEqual((self.project / name).read_bytes(), content)
        before = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
        metadata = {p: (p.stat().st_mtime_ns, p.stat().st_file_attributes)
                    for root in (self.project, self.profile) for p in root.rglob('*')}
        for operation in ('enable', 'update'):
            self.run_manager(operation, '-Apply')
        self.assertEqual(before, (snapshot(self.project, include_recovery=True),
                                  snapshot(self.profile, include_recovery=True)))
        self.assertEqual(metadata, {p: (p.stat().st_mtime_ns, p.stat().st_file_attributes) for p in metadata})
        self.run_manager('doctor')

    def test_skills_tool_selection_deselection_and_hash_ownership(self):
        self.assertFalse((self.project / '.git').exists(), 'fixture is deliberately non-Git')
        for lead, native in (('tech-lead-codex', '.agents'), ('tech-lead-claude', '.claude')):
            with self.subTest(tool=lead):
                self.project = self.base / lead
                self.project.mkdir()
                self.select_components([lead, 'universal-skills'], '-Apply')
                self.assertEqual(len(self.manifest()['files']), 9)
                managed = {entry['path']: entry['hash'] for entry in self.manifest()['files']}
                for name in SKILLS:
                    relative = f'{native}/skills/{name}/SKILL.md'
                    content = (self.project / relative).read_bytes()
                    self.assertEqual(content, (self.distribution / f'ai-infra/templates/skills/{name}/SKILL.md').read_bytes())
                    self.assertEqual(managed[relative], hashlib.sha256(content).hexdigest())
                other = '.claude' if native == '.agents' else '.agents'
                self.assertFalse((self.project / other / 'skills').exists())
                before = {name: value for name, value in snapshot(self.project).items() if '/skills/' in name}
                self.select_components([lead], '-Apply')
                self.assertEqual(before, {name: value for name, value in snapshot(self.project).items() if '/skills/' in name})
                self.assertNotIn('universal-skills', self.manifest()['components'])
                self.run_manager('doctor')

    def test_unmanaged_skill_conflicts_block_even_identical_content(self):
        for native in ('.agents', '.claude'):
            for identical in (False, True):
                with self.subTest(native=native, identical=identical):
                    self.project = self.base / (native[1:] + str(identical))
                    self.project.mkdir()
                    target = self.project / f'{native}/skills/{SKILLS[0]}/SKILL.md'
                    target.parent.mkdir(parents=True)
                    content = ((self.distribution / f'ai-infra/templates/skills/{SKILLS[0]}/SKILL.md').read_bytes()
                               if identical else b'user-owned skill')
                    target.write_bytes(content)
                    before = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
                    self.run_manager('enable', '-Apply', expected=2)
                    self.assertEqual(before, (snapshot(self.project, include_recovery=True),
                                              snapshot(self.profile, include_recovery=True)))
                    self.assertFalse(self.registry.exists())

    def test_skill_customization_blocks_update_and_disable_preserves_it(self):
        self.enable()
        target = self.project / f'.agents/skills/{SKILLS[0]}/SKILL.md'
        target.write_bytes(target.read_bytes() + b'\nUser-owned customization\n')
        before = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
        self.assertIn('User-owned customization', self.run_manager('update', '-Apply', expected=2))
        self.assertEqual(before, (snapshot(self.project, include_recovery=True),
                                  snapshot(self.profile, include_recovery=True)))
        self.run_manager('doctor', expected=1)
        content, metadata = target.read_bytes(), target.stat()
        self.run_manager('disable', '-Apply')
        self.assertFalse(self.manifest()['enabled'])
        self.assertEqual(target.read_bytes(), content)
        self.assertEqual((target.stat().st_mtime_ns, target.stat().st_file_attributes),
                         (metadata.st_mtime_ns, metadata.st_file_attributes))

    def test_skill_update_rollback_and_recovery_after_crash(self):
        self.enable()
        template = self.distribution / f'ai-infra/templates/skills/{SKILLS[0]}/SKILL.md'
        template.write_bytes(template.read_bytes() + b'\nSynthetic skill update\n')
        before, profile = snapshot(self.project), snapshot(self.profile)
        self.registry.chmod(stat.S_IREAD)
        try:
            self.run_manager('update', '-Apply', expected=2)
        finally:
            self.registry.chmod(stat.S_IREAD | stat.S_IWRITE)
        self.assertEqual(snapshot(self.project), before)
        self.assertEqual(snapshot(self.profile), profile)
        process, _ = self.pause_fixture('            Write-Atomic $item.Path $item.After', 'update', '$i -eq 1')
        self.kill_fixture(process)
        self.assert_recovery_roundtrip(before, profile)
        self.run_manager('update', '-Apply')
        for native in ('.agents', '.claude'):
            self.assertEqual((self.project / f'{native}/skills/{SKILLS[0]}/SKILL.md').read_bytes(), template.read_bytes())
        self.run_manager('doctor')

    def test_skill_metadata_cannot_hide_paths_or_expand_fixed_allowlist(self):
        self.enable()
        path = self.project / '.ai-infra/project.json'
        original = self.manifest()
        skill_path = f'.agents/skills/{SKILLS[0]}/SKILL.md'
        for replacement in (None, '.agents/skills/unmanaged/SKILL.md', '.agents/skills/../secret/SKILL.md'):
            manifest = json.loads(json.dumps(original))
            if replacement is None:
                manifest['files'] = [entry for entry in manifest['files'] if entry['path'] != skill_path]
            else:
                next(entry for entry in manifest['files'] if entry['path'] == skill_path)['path'] = replacement
            path.write_text(json.dumps(manifest))
            before = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
            self.run_manager('update', '-Apply', expected=2)
            self.assertEqual(before, (snapshot(self.project, include_recovery=True),
                                      snapshot(self.profile, include_recovery=True)))

    def test_tampered_manifest_cannot_read_unmanaged_paths(self):
        self.enable()
        path = self.project / '.ai-infra/project.json'
        manifest = self.manifest()
        manifest['files'][0]['path'] = '../outside.txt'
        path.write_text(json.dumps(manifest))
        before = snapshot(self.project)
        self.run_manager('update', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project), before)

    def test_manifest_cannot_hide_required_files(self):
        self.enable()
        path = self.project / '.ai-infra/project.json'
        manifest = self.manifest()
        manifest['files'] = [entry for entry in manifest['files']
                             if entry['path'] != '.claude/agents/qa-auditor.md']
        path.write_text(json.dumps(manifest))
        before = snapshot(self.project)
        self.run_manager('doctor', expected=2)
        self.assertEqual(snapshot(self.project), before)

    def test_malformed_registry_blocks_before_project_writes(self):
        self.registry.parent.mkdir()
        self.registry.write_text('{not JSON')
        self.run_manager('enable', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project), {})

    def test_default_registry_respects_synthetic_profile(self):
        self.run_manager('enable', '-Apply', explicit_registry=False)
        self.assertTrue(self.registry.exists())
        self.assertEqual(json.loads(self.registry.read_text())['projects'][0]['path'], str(self.project))

    def test_non_directory_parent_blocks_before_writes(self):
        (self.project / '.codex').write_text('user-owned ordinary file')
        before = snapshot(self.project)
        self.run_manager('enable', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project), before)
        self.assertFalse(self.registry.exists())

    def test_instruction_edit_after_install_is_preserved(self):
        self.enable()
        instructions = self.project / 'AGENTS.md'
        instructions.write_text(instructions.read_text() + '\nNew local rule\n')
        before = snapshot(self.project)
        self.run_manager('update', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project), before)
        self.run_manager('disable', '-Apply')
        self.assertEqual(instructions.read_bytes(), before['AGENTS.md'])

    def test_foreign_registry_fields_are_rejected(self):
        self.enable()
        registry = json.loads(self.registry.read_text())
        registry['projects'][0]['extra_content'] = 'unapproved synthetic field'
        self.registry.write_text(json.dumps(registry))
        before = snapshot(self.project)
        self.run_manager('update', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project), before)

    def test_stale_registry_is_diagnosed_and_repaired(self):
        self.enable()
        registry = json.loads(self.registry.read_text())
        registry['projects'][0]['enabled'] = False
        self.registry.write_text(json.dumps(registry))
        self.run_manager('doctor', expected=1)
        before = snapshot(self.project)
        self.run_manager('update', '-Apply')
        self.assertEqual(snapshot(self.project), before)
        self.run_manager('doctor')

    def test_io_failure_rolls_back_new_installation(self):
        self.registry.parent.mkdir()
        self.registry.write_text(json.dumps({'schemaVersion': 1, 'projects': []}))
        before = snapshot(self.profile)
        self.registry.chmod(stat.S_IREAD)
        try:
            self.run_manager('enable', '-Apply', expected=2)
        finally:
            self.registry.chmod(stat.S_IREAD | stat.S_IWRITE)
        self.assertEqual(snapshot(self.project), {})
        self.assertEqual(snapshot(self.profile), before)

    def test_io_failure_rolls_back_updates(self):
        self.enable()
        template = self.distribution / 'ai-infra/templates/codex/agents/qa-auditor.toml'
        template.write_text(template.read_text() + '\n# revision needing rollback\n')
        before, profile = snapshot(self.project), snapshot(self.profile)
        self.registry.chmod(stat.S_IREAD)
        try:
            self.run_manager('update', '-Apply', expected=2)
        finally:
            self.registry.chmod(stat.S_IREAD | stat.S_IWRITE)
        self.assertEqual(snapshot(self.project), before)
        self.assertEqual(snapshot(self.profile), profile)

    def modify_template(self):
        path = self.distribution / 'ai-infra/templates/codex/agents/qa-auditor.toml'
        path.write_text(path.read_text() + '\n# synthetic hardening revision\n')
        return self.project / '.codex/agents/qa-auditor.toml'

    def pause_fixture(self, marker, operation='enable', condition='$true', extra=(),
                      *, native=False, after=False, ready_timeout=60):
        """Instrument ONLY a disposable script copy; no production test bypass."""
        signal = self.base / 'paused.signal'
        resume = self.base / 'resume.signal'
        signal.unlink(missing_ok=True)
        resume.unlink(missing_ok=True)
        self.env.update(AI_FIXTURE_SIGNAL=str(signal), AI_FIXTURE_RESUME=str(resume))
        original_bytes = self.script.read_bytes()
        original = original_bytes.decode('utf-8')
        self.assertIn(marker, original)
        gate = (f"if ({condition}) {{ [IO.File]::WriteAllText($env:AI_FIXTURE_SIGNAL,'ready'); "
                "while (-not [IO.File]::Exists($env:AI_FIXTURE_RESUME)) { Start-Sleep -Milliseconds 25 } }\n")
        if native:
            gate = (f'if ({condition}) {{ File.WriteAllText(Environment.GetEnvironmentVariable("AI_FIXTURE_SIGNAL"),"ready"); '
                    'while (!File.Exists(Environment.GetEnvironmentVariable("AI_FIXTURE_RESUME"))) '
                    '{ System.Threading.Thread.Sleep(25); } }\n')
        replacement = marker + '\n' + gate if after else gate + marker
        self.script.write_bytes(original.replace(marker, replacement, 1).encode('utf-8'))
        # A full installation now publishes 30 entries. Allow a bounded 60s
        # readiness budget for native compilation and all preceding flushes.
        # Timeout remains failure; never leave that child/hook to poison the
        # next subtest or silently retry an interrupted operation.
        log = self.base / f'pause-{time.monotonic_ns()}.log'
        process = None
        def stop_child():
            if process is not None:
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=30)
        try:
            with log.open('wb') as output:
                process = subprocess.Popen([POWERSHELL, '-NoProfile', '-File', str(self.script),
                    operation, '-ProjectPath', str(self.project), '-RegistryPath', str(self.registry),
                    '-Apply', *extra], env=self.env, stdout=output, stderr=subprocess.STDOUT)
            self.addCleanup(stop_child)
            deadline = time.monotonic() + ready_timeout
            while not signal.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(.025)
            if not signal.exists():
                observed = process.poll()
                stop_child()
                diagnostic = log.read_text(encoding='utf-8', errors='replace')[-6000:]
                self.fail(f'Fixture failed to pause: {observed}; readiness budget {ready_timeout}s\n{diagnostic}')
        finally:
            # New invocations always use the genuine implementation, including
            # when startup/readiness fails before returning a process handle.
            self.script.write_bytes(original_bytes)
        return process, resume

    def assert_journal_integrity(self):
        self.assertEqual(len(self.pending()), 1)
        txn = self.registry.parent / 'transactions' / self.pending()[0].read_text()
        journal = json.loads((txn / 'journal.json').read_text())
        self.assertEqual(journal['project'], str(self.project))
        self.assertEqual(journal['registry'], str(self.registry))
        for index, entry in enumerate(journal['entries']):
            for suffix in ('before', 'after'):
                if entry[suffix] is not None:
                    self.assertEqual(hashlib.sha256((txn / f'{index}.{suffix}').read_bytes()).hexdigest(),
                                     entry[suffix])
            backup_root = self.registry.parent if Path(entry['path']) == self.registry else self.project / '.ai-infra'
            backup = backup_root / 'recovery' / f"{journal['id']}-{index}.bak"
            if backup.exists():
                self.assertEqual(hashlib.sha256(backup.read_bytes()).hexdigest(), entry['before'])
        return txn, journal

    def kill_fixture(self, process):
        process.kill()  # TerminateProcess, not a caught PowerShell exception.
        self.assertIsNotNone(process.wait(timeout=30))
        self.assertNotEqual(process.returncode, 0)

    def assert_recovery_roundtrip(self, before, profile):
        # Abrupt death bypasses Write-Atomic's finally: retain staged files as
        # evidence, but accept ONLY exact temporary names and journalled bytes.
        txn, journal = self.assert_journal_integrity()
        staged = {}
        for name, content in snapshot(self.project).items():
            if name not in before and re.fullmatch(r'\.ai-infra-[0-9a-f]{32}\.tmp', Path(name).name):
                self.assertTrue(any(Path(entry['path']).parent == (self.project / name).parent and
                                    entry['after'] == hashlib.sha256(content).hexdigest()
                                    for entry in journal['entries']))
                staged[name] = content
        # Diagnostic retries must leave even control artifacts untouched.
        project_all = snapshot(self.project, include_recovery=True)
        profile_all = snapshot(self.profile, include_recovery=True)
        for _ in range(2):
            self.run_manager('doctor', '-Recover', expected=1)
        self.assertEqual(snapshot(self.project, include_recovery=True), project_all)
        self.assertEqual(snapshot(self.profile, include_recovery=True), profile_all)
        self.run_manager('doctor', '-Recover', '-Apply')
        self.assertEqual(snapshot(self.project), dict(before, **staged))
        self.assertEqual(snapshot(self.profile), profile)
        self.assertFalse(self.pending())
        recovered = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
        for extra in ((), ('-Apply',), ('-Apply',)):
            self.assertIn('No pending transaction', self.run_manager('doctor', '-Recover', *extra))
        self.assertEqual((snapshot(self.project, include_recovery=True),
                          snapshot(self.profile, include_recovery=True)), recovered)
        self.run_manager('doctor')

    def publication_pause(self, point):
        self.env['AI_FIXTURE_TARGET'] = str(self.project / '.codex/agents/qa-auditor.toml')
        condition = ('!String.IsNullOrEmpty(temp) && String.Equals(path,'
                     'Environment.GetEnvironmentVariable("AI_FIXTURE_TARGET"),StringComparison.OrdinalIgnoreCase)')
        markers = {
            'snapshot': ('       if(!String.IsNullOrEmpty(temp)) {', False),
            'backup': ('       Rename(h,backup);', True),
            'before_publish': ('   if(!String.IsNullOrEmpty(temp)) File.Move(temp,path);', False),
            'published': ('   if(!String.IsNullOrEmpty(temp)) File.Move(temp,path);', True),
        }
        if point == 'guard':
            return self.pause_fixture('            $null = $guards.Add([AiInfraNative]::Guard($item.Path, $item.After))',
                                      'update', '$i -eq 0')
        marker, after = markers[point]
        return self.pause_fixture(marker, 'update', condition, native=True, after=after)

    def check_publication_crash(self, point):
        self.enable()
        target = self.modify_template()
        metadata = target.stat()
        before, profile = snapshot(self.project), snapshot(self.profile)
        process, _ = self.publication_pause(point)
        if point == 'snapshot':
            with self.assertRaises(PermissionError):
                target.write_bytes(b'editor must be refused while original handle is open')
        elif point in ('backup', 'before_publish'):
            self.assertFalse(target.exists())
        else:
            self.assertNotEqual(target.read_bytes(), before[target.relative_to(self.project).as_posix()])
        self.kill_fixture(process)
        self.assert_journal_integrity()
        self.assert_recovery_roundtrip(before, profile)
        self.assertEqual((target.stat().st_mtime_ns, target.stat().st_file_attributes),
                         (metadata.st_mtime_ns, metadata.st_file_attributes))

    def test_crash_after_native_snapshot_validation(self):
        self.check_publication_crash('snapshot')

    def test_crash_after_original_backup_rename(self):
        self.check_publication_crash('backup')

    def test_crash_before_new_destination_publication(self):
        self.check_publication_crash('before_publish')

    def test_crash_after_new_destination_publication(self):
        self.check_publication_crash('published')

    def test_crash_before_new_destination_guard(self):
        self.check_publication_crash('guard')

    def test_external_creation_in_publication_gap_preserved(self):
        self.enable()
        target = self.modify_template()
        original = target.read_bytes()
        process, resume = self.publication_pause('before_publish')
        self.assertFalse(target.exists())
        external = b'outside atomic-save editor owns this name\n'
        target.write_bytes(external)
        resume.touch()
        self.assertEqual(process.wait(timeout=30), 2)
        self.assertEqual(target.read_bytes(), external)
        self.assert_journal_integrity()
        self.assertTrue(any(p.read_bytes() == original for p in (self.project / '.ai-infra/recovery').glob('*.bak')))
        before = snapshot(self.project, include_recovery=True)
        self.run_manager('doctor', '-Recover', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project, include_recovery=True), before)

    def test_external_edit_after_publish_before_guard_preserved_on_crash(self):
        self.enable()
        target = self.modify_template()
        process, _ = self.publication_pause('guard')
        external = b'edited after publication and before guard\n'
        target.write_bytes(external)
        self.kill_fixture(process)
        self.assert_journal_integrity()
        self.run_manager('doctor', '-Recover', '-Apply', expected=2)
        self.assertEqual(target.read_bytes(), external)
        self.assertTrue(self.pending())

    def test_published_guard_blocks_writer_until_metadata_publication(self):
        self.enable()
        target = self.modify_template()
        before, profile = snapshot(self.project), snapshot(self.profile)
        process, _ = self.pause_fixture('            Write-Atomic $item.Path $item.After', 'update', '$i -eq 1')
        with self.assertRaises(PermissionError):
            target.write_bytes(b'writer must be refused by the published guard')
        self.kill_fixture(process)
        self.assert_recovery_roundtrip(before, profile)

    def prepare_multi_file_recovery(self):
        self.enable()
        self.recovery_targets = []
        for role in ('codebase-explorer', 'security-reviewer', 'qa-auditor'):
            template = self.distribution / f'ai-infra/templates/codex/agents/{role}.toml'
            template.write_text(template.read_text() + '\n# multi-file recovery fixture\n')
            self.recovery_targets.append(self.project / f'.codex/agents/{role}.toml')
        self.recovery_metadata = {p: (p.stat().st_mtime_ns, p.stat().st_file_attributes)
                                  for p in self.recovery_targets}
        before, profile = snapshot(self.project), snapshot(self.profile)
        process, _ = self.pause_fixture('            Write-Atomic $item.Path $item.After', 'update', '$i -eq 3')
        self.kill_fixture(process)
        self.assert_journal_integrity()
        for p in self.recovery_targets:
            self.assertNotEqual(p.read_bytes(), before[p.relative_to(self.project).as_posix()])
        return before, profile

    def check_partial_recovery(self, point):
        before, profile = self.prepare_multi_file_recovery()
        if point == 'undo':
            marker = "            Write-Atomic $item.Path $null $current ($item.Backup + '.undo-' + [guid]::NewGuid().ToString('N'))"
            condition, after = '$true', True
        elif point == 'restored':
            marker = '            Write-Atomic $item.Backup $null $item.Before $item.Path'
            condition, after = '$true', True
        else:
            marker = '        $item = $Journal.Items[$i]'
            condition, after = '$i -eq 1', False
        process, _ = self.pause_fixture(marker, 'doctor', condition, ('-Recover',), after=after)
        last = self.recovery_targets[-1]
        if point == 'undo':
            self.assertFalse(last.exists())
            self.assertTrue(list((self.project / '.ai-infra/recovery').glob('*.undo-*')))
        else:
            self.assertEqual(last.read_bytes(), before[last.relative_to(self.project).as_posix()])
            self.assertNotEqual(self.recovery_targets[0].read_bytes(),
                                before[self.recovery_targets[0].relative_to(self.project).as_posix()])
        self.kill_fixture(process)
        self.assert_journal_integrity()
        self.assert_recovery_roundtrip(before, profile)
        for p, metadata in self.recovery_metadata.items():
            self.assertEqual((p.stat().st_mtime_ns, p.stat().st_file_attributes), metadata)

    def test_crash_recovery_after_installed_version_moved_to_undo(self):
        self.check_partial_recovery('undo')

    def test_crash_recovery_after_original_restored(self):
        self.check_partial_recovery('restored')

    def test_crash_recovery_between_multiple_file_restorations(self):
        self.check_partial_recovery('between')

    def test_crash_during_automatic_rollback(self):
        self.enable()
        self.modify_template()
        before, profile = snapshot(self.project), snapshot(self.profile)
        self.registry.chmod(stat.S_IREAD)
        try:
            process, _ = self.pause_fixture(
                "            Write-Atomic $item.Path $null $current ($item.Backup + '.undo-' + [guid]::NewGuid().ToString('N'))",
                'update', after=True)
            self.assertTrue(list((self.project / '.ai-infra/recovery').glob('*.undo-*')))
            self.kill_fixture(process)
        finally:
            self.registry.chmod(stat.S_IREAD | stat.S_IWRITE)
        self.assert_journal_integrity()
        self.assert_recovery_roundtrip(before, profile)

    def test_project_mutex_with_independent_personal_registries(self):
        self.enable()
        self.modify_template()
        other_registry = self.base / 'other synthetic profile/.ai-infra/projects.json'
        before = snapshot(self.project)
        process, resume = self.pause_fixture('    Start-Journal', 'update')
        output = self.run_manager('disable', '-Apply', '-RegistryPath', other_registry,
                                  explicit_registry=False, expected=2)
        self.assertIn('Another manager operation', output)
        self.assertFalse(other_registry.parent.exists())
        self.assertEqual(snapshot(self.project), before)
        resume.touch()
        self.assertEqual(process.wait(timeout=30), 0)
        self.run_manager('doctor')

    def test_distinct_short_path_alias_when_available(self):
        buf = ctypes.create_unicode_buffer(32768)
        count = ctypes.windll.kernel32.GetShortPathNameW(str(self.project), buf, len(buf))
        if not count or buf.value.casefold() == str(self.project).casefold():
            self.skipTest('Volume did not provide a distinct 8.3 alias; no filesystem configuration changed')
        self.enable()
        original = self.project
        self.project = Path(buf.value)
        self.run_manager('update', '-Apply')
        entries = json.loads(self.registry.read_text())['projects']
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]['path'], str(original))
        self.project = original
        self.run_manager('doctor')

    def test_corrupt_journal_blocks_all_recovery_writes(self):
        before, profile = self.prepare_multi_file_recovery()
        txn, journal = self.assert_journal_integrity()
        path = txn / 'journal.json'
        original = path.read_bytes()
        invalid_path = json.loads(original)
        invalid_path['entries'][0]['path'] = str(self.base / 'outside allowlist.txt')
        for content in (b'{truncated', json.dumps(invalid_path).encode()):
            with self.subTest(content=content[:20]):
                path.write_bytes(content)
                all_before = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
                self.run_manager('doctor', '-Recover', '-Apply', expected=2)
                self.assertEqual((snapshot(self.project, include_recovery=True),
                                  snapshot(self.profile, include_recovery=True)), all_before)
        path.write_bytes(original)  # Only the synthetic corruption is reverted.
        after = txn / '0.after'
        saved_after = after.read_bytes()
        after.write_bytes(b'corrupted planned snapshot')
        all_before = snapshot(self.project, include_recovery=True), snapshot(self.profile, include_recovery=True)
        self.run_manager('doctor', '-Recover', '-Apply', expected=2)
        self.assertEqual((snapshot(self.project, include_recovery=True),
                          snapshot(self.profile, include_recovery=True)), all_before)
        after.write_bytes(saved_after)
        self.assert_recovery_roundtrip(before, profile)

    def check_active_disable_encoding(self, content):
        self.enable()
        self.assertTrue(self.manifest()['enabled'])
        for name in ('.codex/agents/qa-auditor.toml', '.claude/agents/qa-auditor.md', 'AGENTS.md', 'CLAUDE.md'):
            (self.project / name).write_bytes(content)
        before = snapshot(self.project)
        metadata = {p: (p.stat().st_mtime_ns, p.stat().st_file_attributes) for p in self.project.rglob('*')
                    if p.is_file() and p != self.project / '.ai-infra/project.json'}
        directories = {p.relative_to(self.project) for p in self.project.rglob('*') if p.is_dir()}
        output = self.run_manager('disable', '-Apply')
        self.assertIn('DIFF UNAVAILABLE', output)
        manifest = self.manifest()
        self.assertFalse(manifest['enabled'])
        record = json.loads(self.registry.read_text())['projects'][0]
        self.assertEqual(record, dict(path=str(self.project), **{k: v for k, v in manifest.items() if k != 'schemaVersion'}))
        self.assertEqual(set(snapshot(self.project)), set(before))
        for name, value in before.items():
            if name != '.ai-infra/project.json':
                self.assertEqual((self.project / name).read_bytes(), value)
        for p, attrs in metadata.items():
            self.assertEqual((p.stat().st_mtime_ns, p.stat().st_file_attributes), attrs)
        self.assertTrue(directories.issubset({p.relative_to(self.project) for p in self.project.rglob('*') if p.is_dir()}))

    def test_active_to_disabled_invalid_utf8_independent_installation(self):
        self.check_active_disable_encoding(b'\xff\xfe\xfa')

    def test_active_to_disabled_utf16_independent_installation(self):
        self.check_active_disable_encoding('UTF16 local customization'.encode('utf-16'))

    def test_active_to_disabled_binary_independent_installation(self):
        self.check_active_disable_encoding(bytes(range(256)))

    def pending(self):
        return list(self.registry.parent.glob('pending-*.txt'))

    def test_concurrent_edit_after_validation_before_plan(self):
        self.enable()
        target = self.modify_template()
        before_manifest = (self.project / '.ai-infra/project.json').read_bytes()
        process, resume = self.pause_fixture('    $selected = if ($Components)', 'update')
        target.write_bytes(b'outside editor customization\n')
        resume.touch()
        self.assertEqual(process.wait(timeout=30), 2)
        self.assertEqual(target.read_bytes(), b'outside editor customization\n')
        self.assertEqual((self.project / '.ai-infra/project.json').read_bytes(), before_manifest)

    def test_concurrent_edit_immediately_before_publication(self):
        self.enable()
        target = self.modify_template()
        original = target.read_bytes()
        process, resume = self.pause_fixture('            Write-Atomic $item.Path $item.After', 'update')
        target.write_bytes(b'concurrent edit at publication\n')
        resume.touch()
        self.assertEqual(process.wait(timeout=30), 2)
        self.assertEqual(target.read_bytes(), b'concurrent edit at publication\n')
        self.assertTrue(self.pending(), 'Conflict must retain recovery evidence')
        self.run_manager('doctor', '-Recover', '-Apply', expected=2)
        self.assertEqual(target.read_bytes(), b'concurrent edit at publication\n')
        self.assertTrue(any(p.read_bytes() == original for p in
                            self.registry.parent.glob('transactions/*/*.before')))

    def test_two_processes_same_project_lock(self):
        self.enable()
        self.modify_template()
        process, resume = self.pause_fixture('    Start-Journal', 'update')
        output = self.run_manager('update', '-Apply', expected=2)
        self.assertIn('Another manager operation', output)
        resume.touch()
        self.assertEqual(process.wait(timeout=30), 0)
        self.run_manager('doctor')

    def test_abrupt_termination_and_recovery_at_multiple_steps(self):
        # Actual TerminateProcess via Popen.kill; recovery is a NEW PowerShell.
        for step in (0, 5, 12, 13, 18, 19, 28, 29):
            with self.subTest(step=step):
                self.project = self.base / f'crash project {step}'
                self.project.mkdir()
                process, _ = self.pause_fixture('            Write-Atomic $item.Path $item.After',
                                                condition=f'$i -eq {step}')
                process.kill()
                process.wait(timeout=30)
                self.assertTrue(self.pending())
                before = snapshot(self.project, include_recovery=True)
                self.run_manager('doctor', expected=1)
                self.run_manager('doctor', '-Recover', expected=1)
                self.run_manager('doctor', '-Recover', '-Apply', '-WhatIf', expected=1)
                self.assertEqual(snapshot(self.project, include_recovery=True), before)
                self.run_manager('doctor', '-Recover', '-Apply')
                self.assertEqual(snapshot(self.project), {})
                self.assertFalse(self.pending())
                self.enable()
                self.run_manager('doctor')

    def test_recovery_interrupted_then_resumed(self):
        self.enable()
        self.modify_template()
        before, profile = snapshot(self.project), snapshot(self.profile)
        process, _ = self.pause_fixture('            Write-Atomic $item.Path $item.After',
                                        'update', '$i -eq 1')
        process.kill()
        process.wait(timeout=30)
        process, _ = self.pause_fixture('            Write-Atomic $item.Path $null $current',
                                        'doctor', extra=('-Recover',))
        process.kill()
        process.wait(timeout=30)
        self.run_manager('doctor', '-Recover', '-Apply')
        self.assertEqual(snapshot(self.project), before)
        self.assertEqual(snapshot(self.profile), profile)

    def test_recovery_backup_validation_and_corrupt_registry_diagnostics(self):
        self.enable()
        self.modify_template()
        process, _ = self.pause_fixture('            Write-Atomic $item.Path $item.After',
                                        'update', '$i -eq 1')
        process.kill()
        process.wait(timeout=30)
        txn = self.registry.parent / 'transactions' / self.pending()[0].read_text()
        backup = txn / '0.before'
        original = backup.read_bytes()
        backup.write_bytes(b'invalid snapshot')
        before = snapshot(self.project, include_recovery=True)
        self.run_manager('doctor', '-Recover', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project, include_recovery=True), before)
        backup.write_bytes(original)
        physical_backup = next((self.project / '.ai-infra/recovery').glob('*.bak'))
        physical_original = physical_backup.read_bytes()
        physical_backup.write_bytes(b'invalid original-file backup')
        before = snapshot(self.project, include_recovery=True)
        self.run_manager('doctor', '-Recover', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project, include_recovery=True), before)
        physical_backup.write_bytes(physical_original)
        physical_backup.rename(physical_backup.with_suffix('.held'))
        before = snapshot(self.project, include_recovery=True)
        self.run_manager('doctor', '-Recover', '-Apply', expected=2)
        self.assertEqual(snapshot(self.project, include_recovery=True), before)

    def test_recovery_preserves_edit_after_recovery_validation(self):
        self.enable()
        target = self.modify_template()
        process, _ = self.pause_fixture('            Write-Atomic $item.Path $item.After',
                                        'update', '$i -eq 1')
        process.kill()
        process.wait(timeout=30)
        process, resume = self.pause_fixture('    for ($i=$Journal.Items.Count-1; $i -ge 0; $i--) {',
                                             'doctor', extra=('-Recover',))
        target.write_bytes(b'editor change after recovery validation\n')
        resume.touch()
        self.assertEqual(process.wait(timeout=30), 2)
        self.assertEqual(target.read_bytes(), b'editor change after recovery validation\n')
        self.assertTrue(self.pending())

    def test_corrupt_registry_doctor_preserves_valid_manifest(self):
        self.enable()
        manifest = (self.project / '.ai-infra/project.json').read_bytes()
        for content in ('{invalid JSON', '{"schemaVersion":99,"projects":[]}'):
            self.registry.write_text(content)
            output = self.run_manager('doctor', expected=1)
            self.assertIn('REGISTRY DAMAGED', output)
            self.assertIn('"enabled":', output)
            self.assertEqual(self.registry.read_text(), content)
            self.assertEqual((self.project / '.ai-infra/project.json').read_bytes(), manifest)
            self.run_manager('disable', '-Apply', expected=2)

    def test_disable_invalid_utf8_utf16_binary(self):
        self.enable()
        for relative in ('.codex/agents/qa-auditor.toml', 'AGENTS.md'):
            target = self.project / relative
            for content in (b'\xff\xfe\xfa', 'UTF16 customization'.encode('utf-16'), bytes(range(256))):
                with self.subTest(path=relative, content=content[:8]):
                    target.write_bytes(content)
                    before = snapshot(self.project)
                    output = self.run_manager('disable', '-Apply')
                    self.assertIn('DIFF UNAVAILABLE', output)
                    self.assertFalse(self.manifest()['enabled'])
                    for name, value in before.items():
                        if name != '.ai-infra/project.json':
                            self.assertEqual(snapshot(self.project)[name], value)

    def test_whatif_modified_template_preserves_metadata_and_directories(self):
        self.enable()
        self.modify_template()
        def metadata(root):
            return {p.relative_to(root).as_posix():
                    (p.stat().st_mtime_ns, p.stat().st_file_attributes, p.is_dir())
                    for p in root.rglob('*')}
        before, attrs = snapshot(self.project, include_recovery=True), metadata(self.project)
        profile = snapshot(self.profile, include_recovery=True)
        profile_attrs = metadata(self.profile)
        output = self.run_manager('update', '-Apply', '-WhatIf')
        self.assertIn('synthetic hardening revision', output)
        self.assertEqual(snapshot(self.project, include_recovery=True), before)
        self.assertEqual(snapshot(self.profile, include_recovery=True), profile)
        self.assertEqual(metadata(self.project), attrs)
        self.assertEqual(metadata(self.profile), profile_attrs)

    def test_equivalent_path_identity_and_no_duplicate_registration(self):
        self.enable()
        original = self.project
        buf = ctypes.create_unicode_buffer(32768)
        count = ctypes.windll.kernel32.GetShortPathNameW(str(original), buf, len(buf))
        self.assertTrue(count)
        self.project = Path(buf.value.upper())
        self.run_manager('update', '-Apply')
        entries = json.loads(self.registry.read_text())['projects']
        self.assertEqual(len(entries), 1)
        self.project = original
        self.run_manager('doctor')

    def test_junction_reparse_target_and_ancestor_rejected(self):
        # Link AND destination are disposable local fixtures; never a control
        # bypass or an alias into a real project. No privileges are changed.
        destination = self.base / 'synthetic junction destination'
        destination.mkdir()
        junction = self.project / '.codex'
        self.env.update(AI_FIXTURE_LINK=str(junction), AI_FIXTURE_DEST=str(destination))
        result = subprocess.run([POWERSHELL, '-NoProfile', '-Command',
            "New-Item -ItemType Junction -Path $env:AI_FIXTURE_LINK "
            "-Value $env:AI_FIXTURE_DEST -ErrorAction Stop | Out-Null"],
            env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.addCleanup(lambda: junction.exists() and junction.rmdir())
        before = snapshot(destination)
        self.run_manager('enable', '-Apply', expected=2)
        self.assertEqual(snapshot(destination), before)
        original = self.project
        self.project = junction
        self.run_manager('enable', '-Apply', expected=2)
        self.project = original
        self.assertFalse(self.registry.exists())

    def test_symlink_rejected(self):
        destination = self.base / 'synthetic symlink destination'
        destination.mkdir()
        link = self.project / '.claude'
        try:
            link.symlink_to(destination, target_is_directory=True)
        except OSError as error:
            self.skipTest(f'OS declined fixture symlink; no privilege changes: {error.winerror}')
        self.addCleanup(lambda: link.is_symlink() and link.unlink())
        self.run_manager('enable', '-Apply', expected=2)
        self.assertEqual(snapshot(destination), {})
        self.assertFalse(self.registry.exists())

    def test_subst_alias_rejected(self):
        self.skipTest('Drive alias creation is outside authorized fixture surface; QueryDosDevice gate inspected')

    def test_retained_backup_hashes_and_original_metadata(self):
        self.enable()
        target = self.modify_template()
        original, metadata = target.read_bytes(), target.stat()
        self.run_manager('update', '-Apply')
        backups = [p for p in (self.project / '.ai-infra/recovery').glob('*.bak')
                   if p.read_bytes() == original]
        self.assertTrue(backups)
        self.assertEqual(backups[0].stat().st_mtime_ns, metadata.st_mtime_ns)
        self.assertEqual(backups[0].stat().st_file_attributes, metadata.st_file_attributes)
        journals = list(self.registry.parent.glob('transactions/*/journal.json'))
        self.assertGreaterEqual(len(journals), 2)
        for path in journals:
            journal = json.loads(path.read_text())
            for index, entry in enumerate(journal['entries']):
                for suffix in ('before', 'after'):
                    if entry[suffix] is not None:
                        self.assertEqual(hashlib.sha256((path.parent / f'{index}.{suffix}').read_bytes()).hexdigest(), entry[suffix])

    def test_metadata_types_dates_and_duplicates_fail_closed(self):
        self.enable()
        path = self.project / '.ai-infra/project.json'
        original = self.manifest()
        for field, value in (('components', 'tech-lead-codex'),
                             ('components', ['tech-lead-codex', 'tech-lead-codex']),
                             ('updatedAt', 'not an ISO timestamp'),
                             ('files', original['files'][0])):
            with self.subTest(field=field, value=value):
                modified = dict(original, **{field: value})
                path.write_text(json.dumps(modified))
                before = snapshot(self.project, include_recovery=True)
                self.run_manager('disable', '-Apply', expected=2)
                self.assertEqual(snapshot(self.project, include_recovery=True), before)
        path.write_text(json.dumps(original))
        registry = json.loads(self.registry.read_text())
        duplicate = dict(registry['projects'][0], path=str(self.base / 'unvisited duplicate id'))
        registry['projects'].append(duplicate)
        self.registry.write_text(json.dumps(registry))
        self.run_manager('list', project=False, expected=2)

    def test_repeated_invocations_in_same_powershell_session(self):
        self.env.update(AI_FIXTURE_SCRIPT=str(self.script), AI_FIXTURE_PROJECT=str(self.project),
                        AI_FIXTURE_REGISTRY=str(self.registry))
        command = ("$ErrorActionPreference='Stop'; "
            "& $env:AI_FIXTURE_SCRIPT enable -ProjectPath $env:AI_FIXTURE_PROJECT "
            "-RegistryPath $env:AI_FIXTURE_REGISTRY -Apply; if ($LASTEXITCODE) { exit $LASTEXITCODE }; "
            "& $env:AI_FIXTURE_SCRIPT status -ProjectPath $env:AI_FIXTURE_PROJECT "
            "-RegistryPath $env:AI_FIXTURE_REGISTRY; if ($LASTEXITCODE) { exit $LASTEXITCODE }; "
            "Write-Output 'SAME SESSION VERIFIED'")
        result = subprocess.run([POWERSHELL, '-NoProfile', '-Command', command], env=self.env,
                                capture_output=True, text=True, errors='replace', timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('SAME SESSION VERIFIED', result.stdout)
        self.assertTrue(self.manifest()['enabled'])

class TemplateTests(unittest.TestCase):
    def test_universal_templates_and_guards(self):
        import tomllib
        for path in (ROOT / 'ai-infra/templates').rglob('*'):
            if not path.is_file():
                continue
            content = path.read_text(encoding='utf-8')
            self.assertNotIn('OMNI', content)
            self.assertNotIn('docs/ai/', content)
            if path.suffix == '.toml':
                parsed = tomllib.loads(content)
                self.assertTrue(parsed['features']['shell_tool'])
                self.assertIn('project.json', parsed['developer_instructions'])
            if path.parent.name == 'agents' and path.suffix == '.md':
                self.assertIn('tools: Read, Grep, Glob', content)
                self.assertIn('project.json', content)


    def agent_pair(self, role):
        import tomllib
        codex = tomllib.loads((ROOT / f'ai-infra/templates/codex/agents/{role}.toml').read_text(encoding='utf-8'))
        text = (ROOT / f'ai-infra/templates/claude/agents/{role}.md').read_text(encoding='utf-8')
        # Validate our intentionally limited YAML subset: scalar keys, JSON-quoted
        # descriptions and a comma-separated tools scalar. Reject duplicates,
        # malformed delimiters, unexpected fields and YAML executable tags.
        self.assertTrue(text.startswith('---\n'))
        header, body = text[4:].split('\n---\n', 1)
        front = {}
        for line in header.splitlines():
            key, value = line.split(':', 1)
            self.assertNotIn(key, front)
            self.assertRegex(key, r'^[a-zA-Z]+$')
            value = value.strip()
            front[key] = json.loads(value) if value.startswith('"') else value
        self.assertEqual(set(front), {'name', 'description', 'tools', 'model'})
        self.assertEqual(front['name'], role)
        self.assertEqual(codex['name'], role)
        self.assertTrue(front['description'])
        self.assertTrue(codex['description'])
        self.assertEqual(front['model'], 'inherit')
        self.assertNotIn('model', codex)
        self.assertNotIn('model_reasoning_effort', codex)
        self.assertEqual(set(codex), {'name', 'description', 'developer_instructions', 'features'})
        for prohibited in ('sandbox_mode', 'approval_policy', 'permissionMode', 'bypassPermissions', 'dontAsk'):
            self.assertNotIn(prohibited, front)
            self.assertNotIn(prohibited, codex)
        if role in IMPLEMENTERS:
            self.assertEqual(codex['developer_instructions'].strip(), body.strip())
        return codex, front, body

    def test_seven_agent_schemas_and_role_tool_allowlists(self):
        for role in (*REVIEWERS, *IMPLEMENTERS):
            with self.subTest(role=role):
                codex, front, body = self.agent_pair(role)
                tools = [value.strip() for value in front['tools'].split(',')]
                expected = ['Read', 'Grep', 'Glob']
                if role in IMPLEMENTERS:
                    expected += ['Edit', 'Write', 'Bash']
                self.assertEqual(tools, expected)
                self.assertNotIn('Agent', tools)
                self.assertTrue(codex['features']['shell_tool'])
                self.assertNotRegex(body, r'(?m)^permissionMode:')
                self.assertNotIn('bypassPermissions', body)
                self.assertNotIn('dontAsk', body)

    def test_reviewers_preserve_specialisms_and_analysis_only_handoff(self):
        expected = {
            'codebase-explorer': ('execution path', 'architecture', 'dependencies', 'symbols'),
            'security-reviewer': ('authorization', 'trust boundaries', 'sensitive data', 'logging'),
            'qa-auditor': ('existing tests', 'regression', 'synthetic', 'commands'),
            'ui-ux-designer': ('hierarchy', 'interaction states', 'accessibility', 'responsiveness', 'design system'),
        }
        for role in REVIEWERS:
            codex, front, body = self.agent_pair(role)
            for content in (codex['developer_instructions'], body):
                for phrase in (*expected[role], 'Never write', 'Never implement', 'modify files',
                               'push or subdelegate', 'Handoff to the Tech Lead', 'recommendations',
                               'project.json', 'missing, invalid, disabled'):
                    self.assertIn(phrase, content)
                self.assertNotIn('read-only/never gate', content)
                normalized = ' '.join(content.lower().split())
                self.assertNotIn('mandatory references in full', normalized)
                for field in ('only references needed', 'conclusion', 'evidence',
                              'impact', 'material limitations', 'verified findings'):
                    self.assertIn(field, normalized)
            self.assertEqual(codex['features'], dict(shell_tool=True, apps=False,
                             plugins=False, memories=False, request_permissions_tool=False))
            self.assertIn('behavioral, not isolation', codex['developer_instructions'])

    def test_implementer_responsibilities_approval_and_handoff_contract(self):
        expected = {
            'application-implementer': ('backend', 'APIs', 'Server Actions', 'persistence', 'service refactoring', 'Do not change frontend'),
            'frontend-implementer': ('interfaces', 'components', 'accessibility', 'design system', 'visual identity', 'Do not change business rules'),
            'test-engineer': ('unit', 'integration', 'E2E', 'synthetic data', 'Never modify production functionality', 'destructive tests'),
        }
        for role in IMPLEMENTERS:
            codex, front, body = self.agent_pair(role)
            for phrase in (*expected[role], 'explicitly approved tasks in Phase B',
                           "user's explicit approval", 'exclusive file ownership',
                           'without writing', 'Never subdelegate', 'Do not commit, push, deploy',
                           'Handoff to the Tech Lead', 'exit codes', 'acceptance criteria',
                           'permissions and sandbox', 'project.json'):
                self.assertIn(phrase, body)

    def test_tech_leads_define_two_phases_approval_and_exclusive_ownership(self):
        shared = (ROOT / 'ai-infra/templates/instructions/AGENTS.md').read_text(encoding='utf-8')
        claude = (ROOT / 'ai-infra/templates/instructions/CLAUDE.md').read_text(encoding='utf-8')
        shared = ' '.join(shared.split())
        claude = ' '.join(claude.split())
        for phrase in ('Phase A', 'Phase B', 'Do not modify files or fixtures',
                       'only after explicit user approval', 'Silence, elapsed time',
                       'small change', 'objective, scope', 'affected files, solution, complexity',
                       'dependencies, risks, tests and acceptance', 'one owner per file',
                       'Parallelize only', 'independent reviewers', 'approved regressions',
                       'inherit', 'behavioral', 'Production, publication', 'stronger model'):
            self.assertIn(phrase, shared)
        self.assertLess(shared.index('## Phase A'), shared.index('## Explicit human approval'))
        self.assertLess(shared.index('## Explicit human approval'), shared.index('## Phase B'))
        for phrase in ('Phase A', 'Phase B', 'explicit user approval', 'exclusive file ownership',
                       'independent reviewers', 'No specialist receives Agent', 'model: inherit'):
            self.assertIn(phrase, claude)
        self.assertNotIn('sole writer', claude)
        self.assertNotIn('approval_policy=never', shared)

    def test_manager_catalog_contains_all_ten_components(self):
        script = (ROOT / 'scripts/ai/ai-infra.ps1').read_text(encoding='utf-8')
        for name in ALL_COMPONENTS:
            self.assertIn("'" + name + "'", script)
        self.assertEqual((ROOT / 'ai-infra/version.txt').read_text().strip(), '1.2.0')
        for tool, suffix in [('codex', 'toml'), ('claude', 'md')]:
            self.assertEqual({p.stem for p in (ROOT / f'ai-infra/templates/{tool}/agents').glob(f'*.{suffix}')},
                             set(REVIEWERS + IMPLEMENTERS))

    def test_transparency_requires_evidence_through_both_phases(self):
        text = (ROOT / 'ai-infra/templates/instructions/AGENTS.md').read_text(encoding='utf-8')
        for state in ('Selecionado', 'Iniciado', 'Em execução', 'Concluído',
                      'Parcialmente concluído', 'Bloqueado', 'Não utilizado'):
            self.assertIn(state, text)
        for identifier in ('[Tech Lead — Codex]', '[Tech Lead — Claude Code]'):
            self.assertIn(identifier, text)
        for column in ('Especialista', 'Responsabilidade', 'Status real', 'Contribuição'):
            self.assertIn(column, text)
        self.assertRegex(text.lower(), r'first (?:response|reply)|primeira resposta')
        self.assertRegex(' '.join(text.lower().split()), r'before.*approval|antes.*aprova')
        self.assertIn('apply the same visible lifecycle after approval throughout implementation, tests and independent review',
                      ' '.join(text.lower().split()))

    def test_universal_skill_templates_are_selective_guarded_and_overlay_free(self):
        directory = ROOT / 'ai-infra/templates/skills'
        self.assertEqual({path.name for path in directory.iterdir()}, set(SKILLS))
        for name in SKILLS:
            with self.subTest(skill=name):
                text = (directory / name / 'SKILL.md').read_text(encoding='utf-8')
                self.assertTrue(text.startswith('---\n'))
                self.assertIn('name: ' + name, text)
                self.assertRegex(text, r'(?m)^description: .+')
                self.assertIn('.ai-infra/project.json', text)
                self.assertIn('universal-skills', text)
                self.assertIn('tech-lead-codex', text)
                self.assertIn('tech-lead-claude', text)
                self.assertNotIn('OMNI', text)
                self.assertNotIn('skill-context', text)
                self.assertNotIn('docs/ai/', text)
                self.assertGreater(len(text.splitlines()), 12)

    def test_daily_preflight_covers_nongit_network_and_preservation(self):
        text = ' '.join((ROOT / 'ai-infra/templates/instructions/AGENTS.md').read_text(encoding='utf-8').split())
        lower = text.lower()
        for phrase in ('preflight', 'git', 'unc', 'mapped', 'identity', 'detached', 'protected', 'existing'):
            self.assertIn(phrase, lower)
        self.assertRegex(lower, r'without git|non-git|no git')
        self.assertRegex(lower, r'no.*git init|never.*git init|do not.*git init|do not.*initialize git')
        self.assertNotIn('workspace-preflight.ps1', lower)
        self.assertRegex(lower, r'no.*mandatory.*python|python.*optional|does not require.*python|no.*python.*required')
        self.assertRegex(lower, r'administrative.*manager|manager.*administrative')

    def test_cost_aware_orchestration_preserves_gates_and_bounded_delegation(self):
        shared = ' '.join((ROOT / 'ai-infra/templates/instructions/AGENTS.md')
                          .read_text(encoding='utf-8').split())
        # Contract regression: cover every requested rule without executing a model.
        rules = (
            r'Resolve simple tasks directly without subagents',
            r'Work alone by default',
            r'One simultaneous specialist is the default',
            r'without a fixed exception cap',
            r'Never summon an agent merely to write a report or confirm work the Tech Lead can verify',
            r'Reuse completed investigation and evidence',
            r'Repeat a read, query or test only when inputs changed',
            r'Keep handoffs short: conclusion, evidence, impact, recommendation',
            r'Load only pertinent Skills',
            r'Never start implementers before approval of concrete scope',
            r'Apply Test Impact Analysis before choosing tests',
            r'Documentation-only changes need no product regression',
            r'Template changes use `TemplateTests` plus directly affected tests',
            r'Run the complete suite only when impact and risk justify it',
            r'The implementer cannot review its own work as independent',
            r'Use at most four user-visible milestones',
            r'Never automatically increase model capability or reasoning effort',
            r'Never invent token metrics or claim measured savings without evidence',
            r'If the runtime reports a nearby or reached usage limit, checkpoint and stop',
        )
        for number, rule in enumerate(rules, 1):
            with self.subTest(rule=number):
                self.assertRegex(shared, rule)
        for safeguard in (
                'Keep explicit approval',
                'cost does not waive either',
                'Models and permissions remain inherited',
                'Preserve earlier evidence',
                'Do not retry, start agents or raise model/effort',
                'If saving is unavailable, return the checkpoint in chat'):
            with self.subTest(safeguard=safeguard):
                self.assertIn(safeguard, shared)

    def test_context_is_progressive_and_has_one_operational_source(self):
        root_agents = ' '.join((ROOT / 'AGENTS.md').read_text(encoding='utf-8').split())
        root_claude = ' '.join((ROOT / 'CLAUDE.md').read_text(encoding='utf-8').split())
        shared = ' '.join((ROOT / 'ai-infra/templates/instructions/AGENTS.md')
                          .read_text(encoding='utf-8').split())
        claude = ' '.join((ROOT / 'ai-infra/templates/instructions/CLAUDE.md')
                          .read_text(encoding='utf-8').split())
        workflow = ' '.join((ROOT / 'docs/ai/WORKFLOW-1.2.0.md')
                            .read_text(encoding='utf-8').split())
        manager = ' '.join((ROOT / 'docs/ai/AI-PROJECT-MANAGER.md')
                           .read_text(encoding='utf-8').split())

        for entry in (root_agents, root_claude, claude):
            with self.subTest(entry=entry[:80]):
                self.assertNotRegex(entry.lower(),
                                    r'read.{0,80}(?:readme|workflow).{0,50}(?:every task|in full|before project work)')
        self.assertIn('Consult README, workflow history, specialist contracts and Skills only when the task needs them',
                      root_agents)
        self.assertIn('Do not read README, workflow history, every agent contract or every Skill wholesale by default',
                      shared)
        self.assertIn('single source for safety, Phase A and Phase B', claude)
        self.assertIn('single source of the orchestration policy', shared)
        self.assertIn('simple tasks may finish in one response', shared.lower())
        self.assertIn('contrato normativo para agentes e Tech Leads', workflow)
        self.assertIn('única fonte: o template compartilhado', manager)
        entry_references = {
            'AGENTS.md': 'ai-infra/templates/instructions/AGENTS.md',
            'CLAUDE.md': '@AGENTS.md',
            'ai-infra/templates/instructions/CLAUDE.md': '.ai-infra/instructions/AGENTS.md',
        }
        for relative, reference in entry_references.items():
            with self.subTest(entry=relative):
                text = ' '.join((ROOT / relative).read_text(encoding='utf-8').split())
                self.assertIn(reference, text)
                self.assertNotRegex(text, r'one simultaneous specialist|Documentation-only changes need no product regression|Run the complete suite only when impact and risk justify it')
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        self.assertIn('template compartilhado', readme)
        self.assertNotIn('no máximo dois simultâneos', readme)
        self.assertNotRegex(shared, r'at most two specialists|full regression once at the end')
        # Approval, permissions, reviewer tools, inherited models and existing
        # catalog coverage remain independently checked by the original tests.

    def test_native_bridges_and_no_universal_readonly_delegation_gate(self):
        script = (ROOT / 'scripts/ai/ai-infra.ps1').read_text(encoding='utf-8')
        self.assertIn("@('AGENTS.md','CLAUDE.md')", script)
        self.assertIn('read .ai-infra/instructions/AGENTS.md', script)
        self.assertIn('also read .ai-infra/instructions/CLAUDE.md', script)
        for path in (ROOT / 'ai-infra/templates').rglob('*'):
            if not path.is_file():
                continue
            text = ' '.join(path.read_text(encoding='utf-8').split())
            self.assertNotRegex(text.lower(), r'only delegate.*read-only|require.*sandbox_mode.?=.?.?read-only')
            self.assertNotIn('approval_policy=never', text)
        # These checks prove declared contracts only, not extension loading,
        # real delegation, model obedience, UNC access or per-agent isolation.



if __name__ == '__main__':
    unittest.main(verbosity=2)
