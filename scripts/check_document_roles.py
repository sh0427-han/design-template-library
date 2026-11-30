"""Verify documentation-only role migration without rewriting historical approvals."""
from pathlib import Path
import json
import subprocess
import re
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
BASELINE = 'bfeb7c6cb19a0373f6d4d1a8d54647988c79eebc'
AUTHORING_LINK = 'docs/REFERENCE_REUSE_WORKFLOW.md#첨부-강의를-새로-만들거나-수정할-때'


def preserved_body(path, content):
    # Preserve historical approval while checking the exact user-authorized revision.
    amendment = json.loads((ROOT / 'docs/user-design-amendment.json').read_text())
    if path in amendment['files']:
        import hashlib
        expected = amendment['files'][path]
        assert hashlib.sha256(content).hexdigest() == expected['after'], ('user amendment changed', path)
        content = subprocess.check_output(['git','show',f"{amendment['baseline']}:{path}"],cwd=ROOT)
        assert hashlib.sha256(content).hexdigest() == expected['before']

    manifest = json.loads((ROOT / 'docs/document-role-migration.json').read_text())
    assert manifest['baseline'] == BASELINE
    entries = {entry['path']: entry['inserted'] for entry in manifest['entries']}
    assert len(entries) == len(manifest['entries']), 'duplicate migration path'
    if path not in entries:
        return content
    insertion = entries[path].encode()
    assert content.count(insertion) == 1, ('role banner changed/missing', path)
    if path == 'README.md':
        start = b'<!-- authoring-entry:start -->\n'
        end = b'<!-- authoring-entry:end -->\n\n'
        assert content.count(start) == content.count(end) == 1, 'README authoring entry missing'
        before, _, remainder = content.partition(start)
        section, marker, after = remainder.partition(end)
        assert before == b'# Design Template Library\n\n' and marker, 'README authoring entry must lead'
        assert f'({AUTHORING_LINK})'.encode() in section, 'README authoring workflow link missing'
        content = before + after
    if path == 'TEMPLATE_CATALOG.md':
        # The starter index is an appendix to the historically approved eight-pattern catalog.
        content, marker, appendix = content.partition(b'\n<!-- starter-examples -->\n')
        assert marker and b'(templates/starters/README.md)' in appendix, 'starter catalog link missing'
    if path == 'docs/REFERENCE_REUSE_WORKFLOW.md':
        start = b'<!-- lecture-authoring:start -->\n'
        end = b'<!-- lecture-authoring:end -->\n\n'
        assert content.count(start) == content.count(end) == 1, 'lecture authoring section missing'
        before, _, remainder = content.partition(start)
        section, marker, after = remainder.partition(end)
        assert marker and section, 'lecture authoring section is empty or unclosed'
        content = before + after
    return content.replace(insertion, b'', 1)


def main():
    agent_entry, marker, _ = (ROOT / 'AGENTS.md').read_text(encoding='utf-8').partition('\n## Repository scope')
    assert marker and f'({AUTHORING_LINK})' in agent_entry, 'AGENTS authoring link must precede repository scope'
    manifest = json.loads((ROOT / 'docs/document-role-migration.json').read_text())
    for entry in manifest['entries']:
        path = entry['path']
        original = subprocess.check_output(['git', 'show', f'{BASELINE}:{path}'], cwd=ROOT)
        actual = preserved_body(path, (ROOT / path).read_bytes())
        if path == 'docs/USAGE.md':
            old = original.decode()
            commands = '\n'.join(f'python scripts/{name}.py' for name in (
                'check_sources', 'verify_character_spacing', 'validate_references',
                'check_interactive', 'verify_pretendard', 'check_documentation')) + '\n'
            assert commands in old
            expected = old.replace(commands, '', 1).replace('대표 프리뷰는',
                '공통 검증 명령은 [검토 가이드의 필수 PC 화면 절](REFERENCE_REVIEW_GUIDE.md#필수-pc-화면)에 한 곳에서 관리합니다. 위 설치 후 해당 명령을 저장소 루트에서 실행합니다.\n\n대표 프리뷰는', 1)
            prompt_heading = '\n## 요청문 예시\n'
            next_heading = '\n## 다른 저장소에 적용\n'
            before_prompt, _, old_tail = expected.partition(prompt_heading)
            _, _, after_prompt = old_tail.partition(next_heading)
            prefix, heading, tail = actual.decode().partition(prompt_heading)
            prompt, next_section, suffix = tail.partition(next_heading)
            assert heading and next_section and prefix == before_prompt and suffix == after_prompt, (
                'unmapped content change', path,
            )
            assert 'https://github.com/sh0427-han/design-template-library' in prompt
            assert f'({AUTHORING_LINK.removeprefix("docs/")})' in prompt
            review = (ROOT / 'docs/REFERENCE_REVIEW_GUIDE.md').read_text()
            assert commands in review, 'canonical commands lost'
        else:
            assert actual == original, ('original rules changed', path)
    fragments = 0
    for name in ('docs/DOCUMENTATION_MAP.md', 'docs/DOCUMENTATION_AUDIT.md',
                 'docs/USAGE.md', 'docs/reviews/document-contracts-review.md'):
        doc = ROOT / name
        for target in re.findall(r'\]\(([^\s)]+)\)', doc.read_text()):
            if '://' in target or '#' not in target:
                continue
            file, fragment = target.split('#', 1)
            destination = doc.parent / file if file else doc
            headings = [re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-')
                        for h in re.findall(r'^#+ (.+)$', destination.read_text(), re.M)]
            assert unquote(fragment) in headings, ('navigation anchor missing', name, target)
            fragments += 1
    print(f"PASS {len(manifest['entries'])} role mappings; original bodies preserved, USAGE commands retained at canonical target; {fragments} navigation fragments")


if __name__ == '__main__':
    main()
