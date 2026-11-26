"""Update generated tables inside the complete manuscript sources."""
from pathlib import Path


def update_generated_block(document, name, body):
    """Replace one marked block without changing the surrounding manuscript."""
    document = Path(document)
    text = document.read_text()
    begin = '% BEGIN GENERATED: ' + name + '\n'
    end = '% END GENERATED: ' + name + '\n'
    if text.count(begin) != 1 or text.count(end) != 1:
        raise ValueError('Expected one generated block %s in %s' % (name, document))
    prefix, _, remainder = text.partition(begin)
    _, separator, suffix = remainder.partition(end)
    if not separator:
        raise ValueError('Reversed generated block markers for ' + name)
    updated = prefix + begin + body.rstrip('\n') + '\n' + end + suffix
    if updated != text:
        document.write_text(updated)
