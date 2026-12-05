"""Independent source-archive rebuild and integrity checks after packaging.

This is a delivery check, outside both frozen scientific analyses. It performs
no model inference, numerical experiment, or statistical estimation.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# ICAISC prefers around 12 pages; adopt 12 including references as our ceiling.
# The published instructions do not identify a hard conference maximum.
MAX_MANUSCRIPT_PAGES = 12


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def command(args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True, stderr=subprocess.STDOUT)


def pdf_check(path, authors, anonymous):
    text = command(['pdftotext', str(path), '-'])
    for author in authors:
        for value in (author['name'], author['email']):
            assert (value in text) != anonymous, (path.name, value, anonymous)
    for token in ('TODO', 'TBD', 'INSERT RESULTS', 'Layout Check'):
        assert token not in text, (path.name, token)
    info = command(['pdfinfo', str(path)])
    pages = int(re.search(r'^Pages:\s+(\d+)', info, re.MULTILINE).group(1))
    assert 1 <= pages <= MAX_MANUSCRIPT_PAGES, (path.name, pages, '12-page manuscript ceiling')
    font_lines = command(['pdffonts', str(path)]).splitlines()[2:]
    assert font_lines, path.name
    for row in font_lines:
        fields = row.split()
        # Last fields are emb/sub/uni and the two object-ID integers.
        assert fields[-5] == 'yes', (path.name, row)
        assert 'Type 3' not in row, (path.name, row)
    return {'pages': pages, 'sha256': digest(path),
            'author_mode': 'anonymous' if anonymous else 'named',
            'fonts_embedded_and_scalable': True, 'within_page_ceiling': True}, text


def check_records(archive_path, folder):
    expected = {str(p.relative_to(ROOT.parent)): digest(p)
                for p in folder.rglob('*') if p.is_file()}
    observed = set()
    with tarfile.open(archive_path, 'r:gz') as archive:
        for member in archive:
            if not member.isfile():
                assert member.isdir(), member.name
                continue
            assert member.name in expected and member.name not in observed, member.name
            stream = archive.extractfile(member)
            h = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                h.update(block)
            assert h.hexdigest() == expected[member.name], member.name
            observed.add(member.name)
    assert observed == expected.keys(), archive_path.name
    return {'files': len(observed), 'exact_file_coverage_and_content': True}


def check_source_layout(folder):
    tex_files = sorted(p.name for p in folder.glob('*.tex'))
    bib_files = sorted(p.name for p in folder.glob('*.bib'))
    assert tex_files == ['main.tex'], tex_files
    assert bib_files == ['references.bib'], bib_files
    for name in tex_files:
        source = (folder / name).read_text()
        assert not re.search(r'\\(?:input|include)\b', source), name
        assert 'supplement' not in source.lower(), name
        assert '\\ifanonymous' in source and '\\institute{' in source, name
        for bibliography in re.findall(r'\\bibliography\{([^}]+)\}', source):
            assert bibliography == 'references', (name, bibliography)
    assert '\\bibliography{references}' in (folder / 'main.tex').read_text()
    source = (folder / 'main.tex').read_text()
    required_equations = ('monitor', 'feedback', 'sharedscore', 'pace', 'reserve2',
                          'release', 'change_likelihood', 'fault_likelihood',
                          'segment', 'segment_support')
    for label in required_equations:
        assert '\\label{eq:' + label + '}' in source, label
    tables = ['followup_table_effects', 'followup_table_guards', 'followup_table_native']
    for name in tables:
        assert source.count('% BEGIN GENERATED: ' + name + '\n') == 1, name
    return {'tex_files': tex_files, 'bib_files': bib_files,
            'external_tex_includes': False, 'inline_author_blocks': True,
            'supplement_references': False, 'essential_equations': len(required_equations),
            'primary_comparison_blocks': tables}


def main():
    artifacts = ROOT / 'artifacts'
    checks = json.loads((artifacts / 'checksums.json').read_text())
    for name, expected in checks.items():
        assert digest(artifacts / name) == expected, name
    authors = json.loads((ROOT / 'paper/authors.json').read_text())['authors']
    source_layout = check_source_layout(ROOT / 'paper')
    pdfs, texts = {}, {}
    for name, anonymous in (
        ('ICAISC2027_anonymous_review.pdf', True),
        ('ICAISC2027_author_version.pdf', False),
    ):
        pdfs[name], texts[name] = pdf_check(artifacts / name, authors, anonymous)
    assert not (artifacts / 'ICAISC2027_anonymous_supplement.pdf').exists()
    for name in ('main',):
        log = (ROOT / 'paper' / (name + '.log')).read_text(errors='replace')
        assert not re.search(r'Overfull|undefined references|Citation .* undefined|Reference .* undefined', log), name
    inputs = (ROOT / 'paper/main.fls').read_text()
    for name in ('followup01_method', 'followup02_synthetic', 'followup03_real',
                 'followup04_robustness', 'followup05_traces'):
        assert name + '.pdf' in inputs, name
    assert 'supplement' not in texts['ICAISC2027_anonymous_review.pdf'].lower()

    zip_counts = {}
    stage = Path(tempfile.mkdtemp(prefix='delivery_source_check_', dir=ROOT / '.runtime'))
    for name in ('ICAISC2027_submission_sources.zip', 'ICAISC2027_reproducibility.zip'):
        with zipfile.ZipFile(artifacts / name) as archive:
            assert archive.testzip() is None, name
            entries = archive.namelist()
            assert len(entries) == len(set(entries)), name
            assert all(not Path(p).is_absolute() and '..' not in Path(p).parts for p in entries)
            zip_counts[name] = len(entries)
            if name == 'ICAISC2027_submission_sources.zip':
                assert not any('supplement' in entry.lower() for entry in entries)
                used = re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}',
                                  archive.read('main.tex').decode())
                assert digest(artifacts / name) == digest(ROOT / 'paper' / name)
                packaged = {entry for entry in entries if entry.endswith('.pdf')}
                assert packaged == set(used)
                for figure in used:
                    assert archive.read(figure) == (ROOT / 'paper' / figure).read_bytes(), figure
                archive.extractall(stage)
    assert check_source_layout(stage) == source_layout
    # Clean builds from the extracted archive use only its bundled sources/assets.
    env = os.environ.copy()
    env['TEXINPUTS'] = '.:'
    process = subprocess.run(
        ['latexmk', '-pdf', '-interaction=nonstopmode', '-halt-on-error', 'main.tex'],
        cwd=stage, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (stage / 'delivery_build.log').write_text(process.stdout)
    assert process.returncode == 0, str(stage / 'delivery_build.log')
    rebuilt, rebuilt_text = pdf_check(stage / 'main.pdf', authors, False)
    assert rebuilt_text == texts['ICAISC2027_author_version.pdf'], 'Fresh source build differs in text'
    assert rebuilt['pages'] == pdfs['ICAISC2027_author_version.pdf']['pages']
    # Verify that the same complete named main source also produces the review PDF.
    review_source = (stage / 'main.tex').read_text().replace('\\anonymousfalse', '\\anonymoustrue')
    (stage / 'review.tex').write_text(review_source)
    process = subprocess.run(
        ['latexmk', '-pdf', '-interaction=nonstopmode', '-halt-on-error', 'review.tex'],
        cwd=stage, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (stage / 'review_build.log').write_text(process.stdout)
    assert process.returncode == 0, str(stage / 'review_build.log')
    rebuilt_review, rebuilt_review_text = pdf_check(stage / 'review.pdf', authors, True)
    assert rebuilt_review_text == texts['ICAISC2027_anonymous_review.pdf']
    assert rebuilt_review['pages'] == pdfs['ICAISC2027_anonymous_review.pdf']['pages']
    for name in ('main', 'review'):
        fresh_log = (stage / (name + '.log')).read_text(errors='replace')
        assert not re.search(r'Overfull|undefined references|Citation .* undefined|Reference .* undefined', fresh_log), name

    records = {}
    for filename, folder in (
        ('ICAISC2027_run_records.tar.gz', ROOT / 'runs'),
        ('ICAISC2027_followup_run_records.tar.gz', ROOT / 'followup/runs'),
    ):
        records[filename] = check_records(artifacts / filename, folder)
    result = {
        'validated_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'scope': 'Delivery validation of both completed studies, outside their frozen scientific analyses.',
        'status': 'passed', 'pdfs': pdfs, 'zip_entries': zip_counts,
        'fresh_source_build': {'status': 'passed', 'text_identical_to_named_proof': True,
                               'main_anonymity_switch_matches_review_pdf': True,
                               'folder': str(stage.relative_to(ROOT))},
        'source_layout': source_layout,
        'page_policy': {
            'project_ceiling_including_references': MAX_MANUSCRIPT_PAGES,
            'applies_to': ['anonymous review', 'named proof', 'both fresh source builds'],
            'conference_guidance': 'Initial full papers preferably around 12 pages',
            'hard_conference_maximum_confirmed': False,
            'source': 'https://icaisc.eu/',
            'checked_on': '2026-11-26',
        },
        'submission_contains_only_main_manuscript_and_used_assets': True,
        'record_archives': records, 'packaged_sha256': checks,
        'five_followup_main_figures_and_prespecified_native_case_in_compiled_sources': True,
        'latex_overfull_boxes_or_undefined_references': False,
        'not_performed': ['conference submission', 'remote Git push',
                          'fresh model-generation reproducibility on a second host'],
    }
    (ROOT / 'runtime/delivery_validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'packaged_sha256'}, indent=2))


if __name__ == '__main__':
    main()
