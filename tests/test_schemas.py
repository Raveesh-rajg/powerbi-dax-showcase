import json
from pathlib import Path
from jsonschema import Draft7Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7
ROOT=Path(__file__).resolve().parents[1]

def test_report_files_match_official_schemas():
    schemas=json.loads((ROOT/'tests/schemas/microsoft.json').read_text())
    registry=Registry().with_resources((url,Resource.from_contents(value,default_specification=DRAFT7)) for url,value in schemas.items())
    for path in (ROOT/'ExecutiveRevenue').rglob('*'):
        if not path.is_file(): continue
        content=json.loads(path.read_text())
        if '$schema' not in content: continue
        schema=schemas[content['$schema']]
        validator=Draft7Validator(schema,registry=registry)
        errors=list(validator.iter_errors(content))
        assert not errors, f'{path}: {[e.message for e in errors]}'
