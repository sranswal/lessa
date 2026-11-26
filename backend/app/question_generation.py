"""Gemini Live proposes bounded variants. FastAPI owns wording and grading."""
import asyncio
import hashlib
import logging
import os
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

log = logging.getLogger('lessa')


class TriangleVariant(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    concept_id: Literal['hypotenuse']
    difficulty: Literal[1, 2]
    vertices: str = Field(pattern=r'^[A-Z]{3}$')
    right_at: Literal[0, 1, 2]
    acute_angle: int | None = Field(default=None, ge=20, le=70)
    answer: str = Field(pattern=r'^[A-Z]{2}$')


class SlopeVariant(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    concept_id: Literal['slope']
    difficulty: Literal[1, 2, 3]
    x1: int = Field(ge=-12, le=12)
    y1: int = Field(ge=-12, le=12)
    x2: int = Field(ge=-12, le=12)
    y2: int = Field(ge=-12, le=12)
    answer: int = Field(ge=-8, le=8)


def validate_variant(payload, question, objective):
    concept = question['concept_id']
    difficulty = question['difficulty']
    if payload.get('concept_id') != concept or payload.get('difficulty') != difficulty:
        raise ValueError('The variant does not match the selected assessment.')
    if concept == 'hypotenuse':
        variant = TriangleVariant.model_validate(payload)
        vertices = variant.vertices
        if len(set(vertices)) != 3 or (variant.acute_angle is not None) != (difficulty == 2):
            raise ValueError('Use distinct vertices and angle clues for a level two question.')
        others = [i for i in range(3) if i != variant.right_at]
        expected = ''.join(vertices[i] for i in others)
        if variant.answer not in (expected, expected[::-1]):
            raise ValueError('The answer must be opposite the right angle.')
        if difficulty == 1:
            prompt = f'Triangle {vertices} has a right angle at {vertices[variant.right_at]}. Which side is the hypotenuse?'
        else:
            angle = variant.acute_angle
            prompt = (f'In triangle {vertices}, angle {vertices[others[0]]} is {angle}° and '
                      f'angle {vertices[others[1]]} is {90-angle}°. Which side is the hypotenuse?')
        explanation = f'{expected} is opposite the 90° angle at {vertices[variant.right_at]}.'
        valid_answers = [vertices[i] + vertices[j] for i,j in ((0,1),(0,2),(1,2))]
        expected = expected.lower()
    elif concept == 'slope':
        variant = SlopeVariant.model_validate(payload)
        run, rise = variant.x2 - variant.x1, variant.y2 - variant.y1
        if run <= 0 or rise % run or variant.answer != rise // run:
            raise ValueError('Require ordered distinct x positions and a verified integer slope.')
        if not ((difficulty == 1 and run == 1 and rise > 0)
                or (difficulty == 2 and run > 1 and rise > 0)
                or (difficulty == 3 and run > 1 and rise < 0)):
            raise ValueError('The coordinates do not match the difficulty rubric.')
        prompt = f'What is the slope through ({variant.x1}, {variant.y1}) and ({variant.x2}, {variant.y2})?'
        expected = variant.answer
        explanation = f'Divide the signed rise, {rise}, by the run, {run}. The slope is {expected}.'
        valid_answers = []
    else:
        raise ValueError('This concept uses the question bank.')
    digest = hashlib.sha256(re.sub(r'\s+',' ',prompt.casefold()).encode()).hexdigest()[:24]
    return {'id':'generated-'+digest,'concept_id':concept,'difficulty':difficulty,'prompt':prompt,
            'expected':expected,'explanation':explanation,'valid_answers':[s.lower() for s in valid_answers],
            'objective':objective,'source':'gemini'}


QUESTION_TOOL = {
    'name': 'publish_question',
    'description': 'Return one proposed variant and the exact expected answer as tool fields.',
    'parameters': {
        'type':'OBJECT',
        'required':['concept_id','difficulty','answer'],
        'properties': {
            'concept_id': {'type':'STRING'},
            'difficulty': {'type':'INTEGER'},
            'vertices': {'type':'STRING'},
            'right_at': {'type':'INTEGER'},
            'acute_angle': {'type':'INTEGER'},
            'x1': {'type':'INTEGER'}, 'y1': {'type':'INTEGER'},
            'x2': {'type':'INTEGER'}, 'y2': {'type':'INTEGER'},
            # Gemini's tool schema keeps answer a string; the bridge parses an integer strictly for slope.
            'answer': {'type':'STRING'},
        },
    },
}


async def request_variant(key, model, concept, difficulty):
    from google import genai

    instruction = (
        'Call publish_question immediately exactly once with a new mathematics variant. Do not speak. '
        'For hypotenuse, use three distinct capital letters. right_at is the zero-based right-angle '
        'index. answer is the two letters opposite that vertex. At level 2 also send one acute angle '
        'from 20 through 70 degrees; at level 1 omit it. '
        'For slope, send only x1, y1, x2, y2 and an integer answer encoded as text. Use coordinates '
        'between -12 and 12 with positive run and integer slope between -8 and 8. Use run one and '
        'positive rise at level 1, run greater than one and positive rise at level 2, and '
        'run greater than one and negative rise at level 3. Omit unused fields.'
    )
    client = genai.Client(api_key=key, http_options={'api_version':'v1beta'})
    try:
        async with client.aio.live.connect(model=model,config={
            'response_modalities':['AUDIO'],'system_instruction':instruction,
            'tools':[{'function_declarations':[QUESTION_TOOL]}],
        }) as session:
            await session.send_realtime_input(text=f'Create for concept {concept}, difficulty {difficulty}.')
            async for response in session.receive():
                if response.tool_call:
                    for call in response.tool_call.function_calls or []:
                        if call.name == QUESTION_TOOL['name']:
                            payload = dict(call.args or {})
                            if concept == 'slope':
                                answer = payload.get('answer')
                                if isinstance(answer,str) and re.fullmatch(r'-?\d{1,2}',answer):
                                    payload['answer'] = int(answer)
                            return payload
    finally:
        await client.aio.aclose()
    return {}


async def generate_or_fallback(question, objective):
    fallback = {**question,'objective':objective,'source':'bank'}
    key = os.getenv('GEMINI_API_KEY')
    if (os.getenv('DEMO_MODE','true').lower() == 'true' or not key
            or question['concept_id'] not in ('hypotenuse','slope')):
        return fallback
    try:
        async with asyncio.timeout(8):
            payload = await request_variant(key,os.getenv('GEMINI_MODEL','gemini-3.8-live'),
                                            question['concept_id'],question['difficulty'])
            return validate_variant(payload,question,objective)
    except (ValidationError, ValueError, TimeoutError) as exc:
        log.info('Question variant fallback (%s)',type(exc).__name__)
    except Exception as exc:
        log.info('Question provider unavailable (%s)',type(exc).__name__)
    return fallback
