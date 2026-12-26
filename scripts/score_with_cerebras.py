"""Runs a scoring command on other hosts of the same open models when Groq's limit is used up: the drafting and judging
models on Cerebras, and the small model that reads the message on Cloudflare, if CLOUDFLARE_ACCOUNT_ID is set.

    python scripts/score_with_cerebras.py evals.run                 in the folder of the version to score
    python scripts/score_with_cerebras.py evals.accounts

The app itself never does this. The keys are added outside, so CEREBRAS_API_KEY and
CLOUDFLARE_API_TOKEN may be dummies here.
"""

import os
import runpy
import sys
import time
from collections import Counter

import httpx

CEREBRAS = ("cerebras", "https://api.cerebras.ai/v1/chat/completions", "CEREBRAS_API_KEY")
HOSTS = {"openai/gpt-oss-120b": (*CEREBRAS, "gpt-oss-120b"), "qwen/qwen3.8-27b": (*CEREBRAS, "qwen-3.8-27b")}
if account := os.environ.get("CLOUDFLARE_ACCOUNT_ID"):
    address = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"
    HOSTS["openai/gpt-oss-20b"] = ("cloudflare", address, "CLOUDFLARE_API_TOKEN", "@cf/openai/gpt-oss-20b")
groq = httpx.post
used = Counter()


def post(url: str, **options) -> httpx.Response:
    response = groq(url, **options)
    if response.status_code != 429 or options["json"]["model"] not in HOSTS:
        return response
    host, address, key, model = HOSTS[options["json"]["model"]]
    options["json"] = {**options["json"], "model": model}
    if model == "qwen-3.8-27b":  # it thinks longer there, and its thoughts count as part of the answer
        options["json"]["max_completion_tokens"] += 4000
    options["headers"] = {"Authorization": f"Bearer {os.environ.get(key, 'dummy')}"}
    for _ in range(5):  # their own minute limits; Cerebras allows 5 requests
        response = groq(address, **options)
        if response.status_code != 429:
            break
        time.sleep(15)
    used[host] += response.is_success
    if response.is_success and response.json()["choices"][0]["finish_reason"] == "length":
        print(f"{host} cut an answer of {options['json']['model']} at {options['json']['max_completion_tokens']} tokens")
    return response


if __name__ == "__main__":
    sys.path.insert(0, os.getcwd())
    sys.argv = sys.argv[1:]
    httpx.post = post
    try:
        runpy.run_module(sys.argv[0], run_name="__main__", alter_sys=True)
    finally:
        print(f"calls answered by other hosts: {dict(used)}")
