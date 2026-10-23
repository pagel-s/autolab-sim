"""Task-neutral output schema for a model-authored scientific program.

This describes JSON structure, types, units and public command syntax. It contains
no sequence, threshold, diagnostic choice or scientific recovery policy.
"""
from .scientific_program import FIELDS


def program_json_schema():
    def obj(properties, required=None):
        return dict(type='object', properties=properties, required=required or list(properties), additionalProperties=False)
    ref = dict(type='string', pattern='^[A-Za-z][A-Za-z0-9_]{0,63}$')
    commands = [obj(dict(action=dict(const=a))) for a in
                ('weigh', 'inspect_support', 'withdraw_support', 'accept_result')]
    commands += [obj(dict(action=dict(const='move_sample'), destination=dict(type='string'))),
                 obj(dict(action=dict(const='spatial_compression'), strain=dict(type='number')))]
    comparisons = []
    for field, (unit, kind, _) in FIELDS.items():
        value = dict(type='number' if kind == 'number' else 'boolean' if kind == 'boolean' else 'string')
        if kind == 'nullable_string':
            value['type'] = ['string', 'null']
        comparisons.append(obj(dict(field=dict(const=field),
            operator=dict(enum=['eq', 'ne', 'gt', 'ge', 'lt', 'le'] if kind == 'number' else ['eq', 'ne']),
            value=value, unit=dict(const=unit))))
    condition = dict(oneOf=[obj(dict(field=dict(enum=list(FIELDS)), operator=dict(const='available'))), *comparisons])
    node = dict(oneOf=[obj(dict(kind=dict(const='command'), command=dict(oneOf=commands), next=ref)),
        obj(dict(kind=dict(const='branch'), condition=condition, if_true=ref, if_false=ref)),
        obj(dict(kind=dict(const='stop')))])
    return obj(dict(schema_version=dict(const='scientific-program-1'), entry=ref,
        max_steps=dict(type='integer', minimum=1, maximum=64),
        max_commands=dict(type='integer', minimum=1, maximum=20),
        nodes=dict(type='object', minProperties=1, maxProperties=32,
            patternProperties={'^[A-Za-z][A-Za-z0-9_]{0,63}$': node}, additionalProperties=False)))
