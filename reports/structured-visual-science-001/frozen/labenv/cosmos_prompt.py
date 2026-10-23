"""NVIDIA Cosmos3 prompt-guide layout, without scientific action selection.

The vendored guide requires media before user text, a helpful-assistant system
role and an explicit user instruction for reasoning. This helper only formats
the same evidence; it never adds a measurement, diagnosis or recovery command.
"""


def messages_for_cosmos(text_blocks,media,thinking,*,choice_request=True):
    if any(item.get('type')not in ('image','video') for item in media):raise ValueError('Only native media blocks expected')
    content=[*media,*text_blocks]
    if thinking:
        content.append(dict(type='text',text=('Answer in this format: <think>reason about the supplied evidence</think> followed immediately by the final JSON choice. The JSON must contain only the key choice and an allowed integer.' if choice_request else
            'Answer in this format: <think>reason about the supplied evidence</think> followed immediately by the requested concise public description. Follow the user\'s requested text format.')))
    return [dict(role='system',content='You are a helpful assistant.'),dict(role='user',content=content)]
