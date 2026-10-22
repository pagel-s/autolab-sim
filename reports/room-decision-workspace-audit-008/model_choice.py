"""Parse explicit model choices without substituting or inventing an action."""
import json

def parse_model_choice(text,allowed):
    value=json.loads(text)
    if not isinstance(value,dict) or not set(value)<={'choice','action'} or type(value.get('choice')) is not int or value['choice'] not in allowed:
        raise ValueError('Model returned invalid choice')
    if 'action' in value and not isinstance(value['action'],str):raise ValueError('Auxiliary action must be a string')
    return value

def selected_command(value,choices):
    value=parse_model_choice(json.dumps(value),range(len(choices)))
    command=choices[value['choice']]
    if 'action' in value and value['action']!=command['action']:raise ValueError('Model choice and action name disagree')
    return command
