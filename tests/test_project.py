import csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_project import build,ROOT

def test_model_has_single_direction_shared_dimensions(tmp_path):
    m=build(output=tmp_path)
    assert len(m['relationships'])==6
    assert all(r['crossFilteringBehavior']=='oneDirection' for r in m['relationships'])
    assert all(r['toTable'].startswith('dim_') for r in m['relationships'])

def test_source_dimension_keys_and_fact_references():
    for dimension,key in [('dim_product','product_id'),('dim_store','store_id')]:
        with (ROOT/f'data/{dimension}.csv').open() as f: keys=[r[key] for r in csv.DictReader(f)]
        assert len(keys)==len(set(keys))
        for fact in ['fact_sales','fact_returns']:
            with (ROOT/f'data/{fact}.csv').open() as f: assert all(r[key] in keys for r in csv.DictReader(f))

def test_date_table_includes_returns_and_roles_cover_regions(tmp_path):
    m=build(output=tmp_path)
    assert 'MAX(fact_returns[return_date])' in m['tables'][-1]['partitions'][0]['source']['expression']
    with (ROOT/'data/dim_store.csv').open() as f: regions={r['region'] for r in csv.DictReader(f)}
    assert {r['name'] for r in m['roles']}==regions

def test_every_report_metric_exists_in_model(tmp_path):
    m=build(output=tmp_path)
    measures={x['name'] for x in m['tables'][2]['measures']}
    for path in tmp_path.rglob('visual.json'):
        data=json.loads(path.read_text())
        for role in data['visual']['query']['queryState'].values():
            for p in role['projections']:
                if 'Measure' in p['field']: assert p['field']['Measure']['Property'] in measures
