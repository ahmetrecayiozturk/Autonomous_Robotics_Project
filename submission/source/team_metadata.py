"""Read the public presentation roster and optional academic student numbers."""

import json
from pathlib import Path


def load_team():
    source = Path(__file__).parent
    metadata = json.loads((source / 'team.json').read_text(encoding='utf-8'))
    academic = source / 'team-academic.json'
    student_ids = json.loads(academic.read_text(encoding='utf-8')) if academic.is_file() else {}
    for student in metadata['students']:
        student['student_id'] = student_ids.get(student['name'])
    return metadata
