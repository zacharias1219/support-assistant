"""Runs a scoring command with the drafting and judging models on Cerebras when Groq's limit is used up. Same models,
other host. The small model that reads the message is only on Groq.

    python scripts/score_with_cerebras.py evals.run                 in the folder of the version to score
    python scripts/score_with_cerebras.py evals.accounts

The app itself never does this. The key is added outside, so CEREBRAS_API_KEY may be a dummy here.
"""

import os
import runpy
import sys
import time

import httpx

URL = "https://api.cerebras.ai/v1/chat/completions"
MODELS = {"openai/gpt-oss-120b": "gpt-oss-120b", "qwen/qwen3.8-27b": "qwen-3.8-27b"}
groq = httpx.post
used = {"cerebras": 0}


def post(url: str, **options) -> httpx.Response:
    response = groq(url, **options)
    model = MODELS.get(options["json"]["model"])
    if response.status_code != 429 or not model:
        return response
    options["json"] = {**options["json"], "model": model}
    options["headers"] = {"Authorization": f"Bearer {os.environ.get('CEREBRAS_API_KEY', 'dummy')}"}
    for _ in range(5):  # its own minute limit: 5 requests
        response = groq(URL, **options)
        if response.status_code != 429:
            break
        time.sleep(15)
    used["cerebras"] += response.is_success
    return response


if __name__ == "__main__":
    sys.path.insert(0, os.getcwd())
    sys.argv = sys.argv[1:]
    httpx.post = post
    try:
        runpy.run_module(sys.argv[0], run_name="__main__", alter_sys=True)
    finally:
        print(f"calls answered by Cerebras: {used['cerebras']}")
