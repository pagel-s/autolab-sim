"""Strict composition of native scientific execution and tokenizer consistency.

Actual admission sources and CLI reconstruct the decision/rehearsal/proposal
budgets. Every qualification flag is gated by all components. No comparative
agent benefit or correct mechanistic diagnosis is inferred.
"""
import ast
from copy import deepcopy


def admitted_budgets(campaign_source, agent_source, command):
    """Read literal trusted admission settings; do not execute captured code."""
    main = ast.parse(campaign_source)
    defaults = []
    calls = []
    for node in ast.walk(main):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute) and node.func.attr == 'add_argument' and node.args:
            if isinstance(node.args[0], ast.Constant) and node.args[0].value == '--max-decisions':
                defaults.extend(ast.literal_eval(k.value) for k in node.keywords if k.arg == 'default')
        if isinstance(node.func, ast.Name) and node.func.id == 'ProgramRehearsalAgent':
            calls.append(node)
    if len(defaults) != 1 or len(calls) != 1:
        raise ValueError('Unique captured agent admission/default required')
    keywords = {k.arg: k.value for k in calls[0].keywords}
    if (set(keywords) != {'max_decisions'} or not isinstance(keywords['max_decisions'], ast.Attribute)
        or keywords['max_decisions'].attr != 'max_decisions' or not isinstance(keywords['max_decisions'].value, ast.Name)
        or keywords['max_decisions'].value.id != 'a'):
        raise ValueError('Captured admission must pass only the CLI decision limit; other budgets must use the constructor defaults')
    selected = [command[i+1] if v == '--max-decisions' else v.split('=', 1)[1]
                for i, v in enumerate(command) if v == '--max-decisions' or v.startswith('--max-decisions=')]
    if len(selected) > 1:
        raise ValueError('Duplicate CLI decision budgets')
    decisions = int(selected[0]) if selected else defaults[0]
    constructors = [f for cls in ast.parse(agent_source).body if isinstance(cls, ast.ClassDef) and cls.name == 'ProgramRehearsalAgent'
                    for f in cls.body if isinstance(f, ast.FunctionDef) and f.name == '__init__']
    if len(constructors) != 1:
        raise ValueError('Unique captured actual agent constructor required')
    constructor = constructors[0]
    defaults = {arg.arg: ast.literal_eval(value) for arg, value in zip(constructor.args.kwonlyargs, constructor.args.kw_defaults) if value is not None}
    result = dict(max_decisions=decisions, max_rehearsals=defaults['max_rehearsals'], max_proposals=defaults['max_proposals'])
    if any(type(v) is not int or not 1 <= v <= 16 for v in result.values()):
        raise ValueError('Captured admitted budgets must be bounded integers')
    return result


def budget_checks(expected, campaign, agent):
    return [dict(name='admitted_decision_limit_matches_campaign_and_agent',
                 passed=type(campaign.get('max_decisions')) is int and type(agent.get('max_decisions')) is int
                 and campaign['max_decisions'] == agent['max_decisions'] == expected['max_decisions']),
            dict(name='admitted_rehearsal_and_proposal_limits_match_agent',
                 passed=all(type(agent.get(k)) is int and agent[k] == expected[k] for k in ('max_rehearsals', 'max_proposals'))),
            dict(name='actual_usage_within_original_admitted_budgets',
                 passed=len(agent.get('decisions', [])) <= expected['max_decisions']
                 and len(agent.get('rehearsals', [])) <= expected['max_rehearsals']
                 and sum(d.get('selected', {}).get('tool') == 'revise_program' and len(d.get('calls', [])) > 2
                         for d in agent.get('decisions', [])) <= expected['max_proposals'])]


def compose(base, token, checks):
    all_checks = [dict(name='independent_native_campaign_assessment_passed', passed=base.get('execution_integrity_passed') is True),
                  dict(name='all_completed_call_token_text_assessment_passed', passed=token.get('token_text_integrity_passed') is True), *deepcopy(checks)]
    passed = all(c.get('passed') is True for c in all_checks)
    scientific = passed and base.get('scientific_success_qualified') is True
    return dict(status='completed_scientifically_valid' if scientific else 'completed_invalid_or_unscored' if passed else 'not_qualified',
                execution_integrity_passed=passed, fresh_rehearsals_qualified=passed and base.get('fresh_rehearsals_qualified') is True,
                final_transfer_qualified=passed and base.get('final_transfer_qualified') is True,
                scientific_success_qualified=scientific, token_text_integrity_passed=passed,
                admitted_budgets_verified=passed, comparative_rehearsal_benefit_established=False,
                mechanistic_diagnosis_qualified=False, empirically_validated=False,
                checks=all_checks, component_statuses=dict(campaign=base.get('status'), tokens=token.get('status')))
