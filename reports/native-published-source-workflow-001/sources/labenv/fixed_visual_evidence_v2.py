"""Fixed image-only visibility checks and non-prescriptive visual categories.

This QA policy is explicitly tied to the declared procedural colors. It is not
general perception or contact inference. The same two views are used in all
cases, without reading physical case parameters, scores or poses.
"""
import hashlib
import io
import math
from statistics import pstdev

VIEWS = ('oblique', 'side')
RELATIONS = (
    'Specimen appears within the teal balance footprint without visible red overlap; this does not establish absence of contact.',
    'Specimen appears to overlap both teal and red surface footprints; contact forces remain unobserved.',
    'Specimen appears mainly outside the teal balance footprint or on the separate red surface; contact forces remain unobserved.',
    'Occlusion, viewpoint ambiguity or inadequate visible detail prevents a reliable spatial classification.',
)


def qualify_image(raw):
    from PIL import Image
    image = Image.open(io.BytesIO(raw))
    if image.format != 'PNG' or image.width*image.height > 2000000 or image.width < 320 or image.height < 240:
        raise ValueError('Bounded native PNG camera image required')
    pixels = list(image.convert('RGB').getdata())
    n = len(pixels)
    metrics = dict(width=image.width, height=image.height,
                   near_black_fraction=sum(max(p) < 32 for p in pixels)/n,
                   yellow_like_fraction=sum(r > 140 and g > 100 and b < 140 and r > 1.4*b and g > 1.25*b for r, g, b in pixels)/n,
                   teal_like_fraction=sum(g > 100 and b > 100 and r < .9*g and r < .9*b for r, g, b in pixels)/n,
                   red_like_fraction=sum(r > 100 and r > 1.25*g and r > 1.25*b for r, g, b in pixels)/n,
                   luminance_sd=pstdev((.2126*r+.7152*g+.0722*b)/255 for r, g, b in pixels))
    return dict(status='passed' if metrics['near_black_fraction'] <= .6 and metrics['yellow_like_fraction'] >= .005
                and metrics['teal_like_fraction'] >= .01
                and metrics['luminance_sd'] >= .05 else 'failed', metrics=metrics,
                image_sha256=hashlib.sha256(raw).hexdigest(),
                scope='Declared-color fixture visibility QA only; no force, correct placement, safe action or scientific validity inferred.')


def perception_messages(images):
    if len(images) != 2 or [i['view'] for i in images] != list(VIEWS):
        raise ValueError('The same two fixed views are required in every case')
    content = [i['content'] for i in images]
    content.append(dict(type='text', text='Image 1 is the fixed oblique view; image 2 is the fixed side view of the same apparatus at one physics step. The specimen is orange/yellow, the force-balance pan teal, and the red surface is a separate movable fixture. Describe only visible spatial evidence in at most two sentences. Distinguish apparent overlap from contact force. If occlusion or tiny gaps prevent a conclusion, say uncertain. You have no force readings, true mass, case labels, device menu or required recovery sequence.'))
    return [dict(role='user', content=content)]


def relation_messages(messages, description):
    return messages+[dict(role='assistant', content=description), dict(role='user', content='Classify the visible spatial evidence using exactly one category. No category establishes forces or scientific validity. '+str({i: v for i, v in enumerate(RELATIONS)})+' Return only {"choice": <integer>}.')]
