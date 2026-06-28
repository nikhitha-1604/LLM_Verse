import os
import time

from dotenv import load_dotenv
from openai import OpenAI, APITimeoutError, APIStatusError, APIConnectionError

# 1. Load variables from .env into the process environment
load_dotenv()

# 2. Read the API key — fail fast if it's missing
api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key:
    raise ValueError("OPENROUTER_API_KEY not set in .env")

# 3. Create an OpenAI-compatible client pointed at OpenRouter
client = OpenAI(
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1",
    timeout=30.0,  # seconds before raising APITimeoutError
)

# 4. Models to query (OpenRouter IDs from spec)
MODELS = [
    "nvidia/nemotron-nano-9b-v2:free",
    "google/gemma-4-31b-it:free",
    "openai/gpt-oss-120b:free",
    "nvidia/nemotron-3-super-120b-a12b:free",
]

# 5. Price per million tokens (input, output) in USD — all free
PRICES = {
    "nvidia/nemotron-nano-9b-v2:free":            (0.00, 0.00),
    "google/gemma-4-31b-it:free":                (0.00, 0.00),
    "openai/gpt-oss-120b:free":                  (0.00, 0.00),
    "nvidia/nemotron-3-super-120b-a12b:free":     (0.00, 0.00),
}

# Max output tokens per model
MAX_TOKENS = {
    "nvidia/nemotron-nano-9b-v2:free":            800,
    "google/gemma-4-31b-it:free":                800,
    "openai/gpt-oss-120b:free":                  800,
    "nvidia/nemotron-3-super-120b-a12b:free":     800,
}


def ask(question: str, model: str) -> dict:
    """Send question to model; return answer, latency, token counts, and cost.

    On any API error the returned dict has 'error' set and all numeric fields
    set to zero so the caller can handle all models uniformly.
    """
    start = time.perf_counter()
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": question}],
            max_tokens=MAX_TOKENS.get(model, 600),
        )
    except APITimeoutError:
        return {"error": "Request timed out", "latency": time.perf_counter() - start,
                "input_tokens": 0, "output_tokens": 0, "cost_usd": 0}
    except APIStatusError as e:
        return {"error": f"API error {e.status_code}: {e.message}", "latency": time.perf_counter() - start,
                "input_tokens": 0, "output_tokens": 0, "cost_usd": 0}
    except APIConnectionError as e:
        return {"error": f"Connection error: {e}", "latency": time.perf_counter() - start,
                "input_tokens": 0, "output_tokens": 0, "cost_usd": 0}

    latency = time.perf_counter() - start

    # Safely extract usage and answer content (some providers may omit fields)
    usage = getattr(response, "usage", None)
    if usage is not None:
        input_tokens = getattr(usage, "prompt_tokens", 0)
        output_tokens = getattr(usage, "completion_tokens", 0)
    else:
        input_tokens = 0
        output_tokens = 0

    # Extract content if present
    content = None
    try:
        content = response.choices[0].message.content
    except Exception:
        content = None

    if not content:
        return {"error": "Empty response", "latency": latency,
                "input_tokens": input_tokens, "output_tokens": output_tokens, "cost_usd": 0}

    price_in, price_out = PRICES.get(model, (0, 0))
    cost = (input_tokens * price_in + output_tokens * price_out) / 1_000_000

    return {
        "answer":        content,
        "latency":       latency,
        "input_tokens":  input_tokens,
        "output_tokens": output_tokens,
        "cost_usd":      cost,
    }


if __name__ == "__main__":
    # 6. The question we want answered
    question = "What is the difference between supervised and unsupervised machine learning?"

    # 7. Query all models, show progress, collect results
    print(f"Question: {question}\n")
    results = []
    for model in MODELS:
        print(f"  Querying {model} ...", flush=True)
        result = ask(question, model)
        result["model"] = model
        results.append(result)

    # 8. Print comparison table
    W_MODEL   = 38
    W_PREVIEW = 55
    W_LATENCY =  8
    W_COST    = 10

    def preview(text: str) -> str:
        flat = " ".join(text.split())
        return (flat[:W_PREVIEW - 1] + "…") if len(flat) > W_PREVIEW else flat

    header  = (f"{'Model':<{W_MODEL}}  {'Preview':<{W_PREVIEW}}  "
               f"{'Latency':>{W_LATENCY}}  {'Cost':>{W_COST}}")
    divider = "─" * len(header)

    print(f"\n{divider}")
    print(header)
    print(divider)

    for r in results:
        model = r["model"]
        if "error" in r:
            prev    = ("ERROR: " + r["error"])[:W_PREVIEW]
            latency = f"{r['latency']:.2f}s"
            cost    = "—"
        else:
            prev    = preview(r["answer"])
            latency = f"{r['latency']:.2f}s"
            cost    = f"${r['cost_usd']:.4f}"

        print(f"{model:<{W_MODEL}}  {prev:<{W_PREVIEW}}  "
              f"{latency:>{W_LATENCY}}  {cost:>{W_COST}}")

    print(divider)
