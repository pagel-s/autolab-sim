"""Explicit lineage when a revealed evaluation becomes developmental evidence.

Original split labels are never rewritten. New evaluation cases must be reserved
before inference and differ in parameters as well as names. This separation does
not establish causal rehearsal benefit or statistical generalization.
"""
from .native_scientific_plan import validate_physical_cases

ROLES=('development','revealed_evaluation')


def validate_origin(source,role):
    if role not in ROLES:raise ValueError('Explicit supported revision evidence role required')
    if not isinstance(source,dict):raise ValueError('Explicit revision physical case set required')
    validate_physical_cases(source,len(source.get('cases',[])))
    if not source['cases']:raise ValueError('Nonempty revision physical cases required')
    expected='evaluation'if role=='revealed_evaluation'else'development'
    if source['split']!=expected:raise ValueError('Revision evidence role differs from its preserved original split')


def validate_transfer(source,reserved,role):
    validate_origin(source,role)
    validate_physical_cases(reserved,len(source['cases']))
    if reserved['split']!='evaluation':raise ValueError('Separate reserved evaluation cases required')
    if {c['id']for c in source['cases']}&{c['id']for c in reserved['cases']}:
        raise ValueError('Revision and new evaluation case identities must be disjoint')
    def signatures(data):
        return {tuple(sorted((k,float(v))for k,v in case.items()if k!='id'))for case in data['cases']}
    if signatures(source)&signatures(reserved):
        raise ValueError('Renaming a revealed physical configuration does not make it a new evaluation case')
    return dict(schema_version='room-revision-case-lineage-1',evidence_role=role,
        preserved_source_split=source['split'],source_case_ids=[c['id']for c in source['cases']],
        reserved_case_ids=[c['id']for c in reserved['cases']],
        identities_and_parameters_disjoint=True,original_source_split_rewritten=False,
        previous_evaluation_reused_as_development=role=='revealed_evaluation',
        evaluation_cases_passed_to_model=False,comparative_rehearsal_benefit_established=False)
