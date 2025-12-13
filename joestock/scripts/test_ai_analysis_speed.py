#!/usr/bin/env python3
# Simple local tester for AIAnalysisHandler._run_analysis
# Usage: python3 scripts/test_ai_analysis_speed.py [code]

import sys
import os
import time
import json

# ensure package import works when running from project root
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

try:
    from joestock.web import aiAnalysisHandler as ai_mod
except Exception as e:
    print("Failed to import joestock.web.aiAnalysisHandler:", e)
    raise


def run_test(code='600519', research_depth=1, llm_provider='deepseek'):
    date = time.strftime('%Y-%m-%d')
    print(f"Running AI analysis speed test for code={code}, date={date}, depth={research_depth}, provider={llm_provider}")

    # Create an instance without calling BaseHandler.__init__ (we only need methods)
    dummy = object.__new__(ai_mod.AIAnalysisHandler)

    start = time.time()
    try:
        # Call the method (this will run in the current process and may perform network calls)
        result = ai_mod.AIAnalysisHandler._run_analysis(dummy, code, date, None, 'A股', llm_provider, None, research_depth, ['market','news','fundamentals'], api_keys={})
        elapsed = time.time() - start
        print(f"Total call elapsed: {elapsed:.3f}s")
        print("Result summary:")
        try:
            print(json.dumps(result if isinstance(result, dict) else {"result": str(result)}, ensure_ascii=False, indent=2))
        except Exception:
            print(result)
    except Exception as e:
        elapsed = time.time() - start
        print(f"Call failed after {elapsed:.3f}s with exception:\n", e, flush=True)


if __name__ == '__main__':
    code = sys.argv[1] if len(sys.argv) > 1 else '600519'
    # You can change depth/provider by editing the call below or pass via environment
    run_test(code=code, research_depth=1, llm_provider=os.environ.get('LLM_PROVIDER', 'deepseek'))
