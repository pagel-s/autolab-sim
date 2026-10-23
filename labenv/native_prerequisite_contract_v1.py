"""Bind a prior native workflow qualification to actual immutable input bytes.

This admission guard does not replace independently scoring either execution.
It prevents an unrelated passed report from qualifying a new native controller.
"""
import hashlib
import json
from pathlib import Path


CONTROL_SOURCES = (
    'integrations/arena/furnished_workflow_core_v2.py',
    'integrations/arena/furnished_workflow_scene_v4.py',
    'integrations/arena/native_reward_terms_v1.py',
    'labenv/native_reward_contract_v1.py',
    'labenv/native_spatial_profile_v1.py',
    'labenv/spatial_process_refined_v2.py',
)
SDK_MODULES = (
    'isaaclab_arena.environments.isaaclab_arena_manager_based_env',
    'isaaclab_arena.environments.arena_env_builder',
    'isaaclab_arena.evaluation.policy_runner',
    'isaaclab.envs.manager_based_rl_env',
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze_prerequisites(root, output, paths, *, flag, configuration, profile):
    root, output = Path(root).resolve(), Path(output).resolve()
    if not paths:
        raise ValueError('An actual completed native prerequisite is mandatory')
    records = []
    for index, value in enumerate(paths):
        path = Path(value).resolve()
        path.relative_to(root / 'reports')
        if path.name != 'qualification.json':
            raise ValueError('An owned terminal qualification receipt is required')
        folder = path.parent
        result = json.loads(path.read_bytes())
        admission = json.loads((folder / 'admission.json').read_bytes())
        execution = json.loads((folder / 'execution.json').read_bytes())
        if (result.get('status') != 'passed' or result.get(flag) is not True
                or result.get('native_complete_bounded_workflow_qualified') is not True
                or result.get('actual_native_training_reward_returns_qualified') is not True
                or not result.get('checks')
                or not all(row.get('passed') is True for row in result['checks'])):
            raise ValueError('The specific native workflow/interface/reward prerequisite did not pass')
        if (admission.get('configuration_entrypoint') != configuration
                or admission.get('numerical_profile') != profile
                or execution.get('qualified_numerical_profile') != profile
                or execution.get('status') != 'completed'):
            raise ValueError('Prerequisite configuration, execution or numerical profile differs')
        external = {str(path.relative_to(root)): sha(path)}
        sources = admission.get('source_sha256', {})
        required = (*CONTROL_SOURCES, configuration)
        if any(name not in sources for name in required):
            raise ValueError('Prerequisite omits the current native controller sources')
        for name, digest in sources.items():
            if Path(name).is_absolute() or '..' in Path(name).parts:
                raise ValueError('Canonical relative source paths are mandatory')
            source = (root / name).resolve()
            source.relative_to(root)
            copy = (folder / 'sources' / name).resolve()
            copy.relative_to(folder / 'sources')
            if sha(source) != digest or sha(copy) != digest:
                raise ValueError('Prerequisite controller or copied source changed')
            external[str(source.relative_to(root))] = digest
            external[str(copy.relative_to(root))] = digest
        sdk = admission.get('sdk_sha256', {})
        actual = execution.get('actual_sdk_sources', {})
        if (len(sdk) != 4 or set(actual) != set(SDK_MODULES)
                or {v['path']: v['sha256'] for v in actual.values()} != sdk):
            raise ValueError('Prerequisite actual SDK imports differ from frozen SDK sources')
        for name, digest in sdk.items():
            if Path(name).is_absolute() or '..' in Path(name).parts:
                raise ValueError('Canonical relative SDK paths are mandatory')
            source = (root / name).resolve()
            source.relative_to(root)
            copy = (folder / 'sdk' / name).resolve()
            copy.relative_to(folder / 'sdk')
            if sha(source) != digest or sha(copy) != digest:
                raise ValueError('Prerequisite actual SDK or copied source changed')
            external[str(source.relative_to(root))] = digest
            external[str(copy.relative_to(root))] = digest
        inputs = result.get('input_sha256', {})
        mandatory = {'admission.json', 'execution.json', 'worker/owner.json',
            'network.json', 'trajectories.json', 'numerical-profile.json'}
        if not mandatory <= set(inputs):
            raise ValueError('Prerequisite qualification omits mandatory raw evidence bindings')
        for name, digest in inputs.items():
            source = (folder / name).resolve()
            source.relative_to(folder)
            if sha(source) != digest:
                raise ValueError('Prerequisite raw evidence changed after assessment')
            external[str(source.relative_to(root))] = digest
        frozen = admission.get('frozen_input_sha256', {})
        if 'numerical-profile.json' not in frozen:
            raise ValueError('Prerequisite numerical profile was not frozen before execution')
        for name, digest in frozen.items():
            source = (folder / name).resolve()
            source.relative_to(folder)
            if sha(source) != digest:
                raise ValueError('Prerequisite frozen input changed')
            external[str(source.relative_to(root))] = digest
        for name, digest in admission.get('external_input_sha256', {}).items():
            source = (root / name).resolve()
            source.relative_to(root)
            if sha(source) != digest:
                raise ValueError('Transitive qualified prerequisite evidence changed')
            external[str(source.relative_to(root))] = digest
        copies = {}
        for name in ('qualification.json', 'admission.json', 'execution.json', 'numerical-profile.json'):
            target = output / 'prerequisites' / f'{index:02d}' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write((folder / name).read_bytes())
            copies[str(target.relative_to(output))] = sha(target)
        records.append(dict(qualification=str(path.relative_to(root)), required_flag=flag,
            configuration_entrypoint=configuration, frozen_copy_sha256=copies,
            external_input_sha256=external))
    return records
